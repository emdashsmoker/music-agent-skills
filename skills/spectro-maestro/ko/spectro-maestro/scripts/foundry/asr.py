# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Em Dash Smoker
# Part of Spectro Maestro. See LICENSE and THIRD-PARTY-NOTICES.md at the root of the skill.
"""Speech recognition as a lyric-intelligibility probe.

A recogniser that cannot make out a sung line is evidence (not proof) that a listener will struggle
too. Scores find the weak lines; whether a line is acceptable is decided by listening."""
from __future__ import annotations

import difflib
import os
import re
import unicodedata

import numpy as np
from scipy import signal

from . import settings, speech

ASR_RATE = 16000
WHISPER_LANGUAGES = {"cmn": "zh", "nb": "no"}   # espeak's language names -> the recogniser's, where the two differ
_models = {}


def language_code(language: str | None) -> str | None:
    """The recogniser's code for a language given as a song code (zh) or an espeak name (cmn, en-gb)."""
    if not language:
        return None
    base = language.lower().split("-")[0]
    return WHISPER_LANGUAGES.get(base, base)


def model_for(model: str, language: str | None) -> str:
    """An English-only model (base.en) hears other languages as English: for them, its multilingual twin of the same size."""
    code = language_code(language)
    return model.removesuffix(".en") if model.endswith(".en") and code and code != "en" else model


def _model(name: str):
    if name not in _models:
        from faster_whisper import WhisperModel
        from .singing import VocalError
        root = os.path.join(speech.models_dir(), "whisper")
        try:
            _models[name] = WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=max(1, (os.cpu_count() or 2)),
                                         download_root=root, local_files_only=bool(settings.get("offline")))
        except Exception as error:                       # the model is fetched on first use; that needs the network
            raise VocalError(f"recognition model {name!r} could not be loaded ({type(error).__name__}: {error}). It is downloaded on "
                             f"first use into {root}; without network access, copy a faster-whisper model folder there or pass "
                             "its path as --asr-model") from error
    return _models[name]


STUCK_LETTER = re.compile(r"(.)\1{3,}")


def transcribe(audio: np.ndarray, sr: int, model: str | None = None, language: str | None = None) -> str:
    """Greedy-free, temperature-zero decoding of a mono array: the same audio always gives the same text."""
    mono = audio if audio.ndim == 1 else audio.mean(axis=1)
    divisor = np.gcd(ASR_RATE, sr)
    mono = signal.resample_poly(mono, ASR_RATE // divisor, sr // divisor).astype(np.float32)
    peak = float(np.max(np.abs(mono))) if len(mono) else 0.0
    if peak < 1e-4:
        return ""
    segments, _ = _model(model or settings.get("asr_model")).transcribe(mono / peak * 0.9, beam_size=5, temperature=0.0, language=language,
                                           condition_on_previous_text=False, without_timestamps=True)
    heard = " ".join(segment.text.strip() for segment in segments)
    return STUCK_LETTER.sub(r"\1\1\1", heard)          # keep reports readable when a held note makes it stutter


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFC", text)           # a decomposed lyric (NFD Hangul) has two or three times the characters
    text = STUCK_LETTER.sub(r"\1", text.lower())     # a recogniser stuck on a held note repeats one letter
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s']", " ", text, flags=re.UNICODE)).strip()


def misheard(reference: str, heard: str, pronounce) -> list:
    """The lyric words the recogniser wrote down as other sounds: [{'at': place in the line, 'word', 'heard'}].

    The two texts are compared word by word, and words are the same when `pronounce(text)` gives the same sounds, so that
    another spelling (grey, gray) is no difference. Where one word was heard as several (alone, a zone) or several as one,
    they stay together as one entry; a word nothing was heard for has an empty 'heard'. Words heard beyond the lyric are
    left to the score, and so is a hearing whose sounds are unknown (`pronounce` gives ''): kanji for a lyric in kana."""
    lyric, found, sounds = normalise(reference).split(), normalise(heard).split(), {}

    def sound(words: list) -> str:
        text = " ".join(words)
        if text not in sounds:
            sounds[text] = pronounce(text) if text else ""
        return sounds[text]
    different = []
    matcher = difflib.SequenceMatcher(None, [sound([word]) for word in lyric], [sound([word]) for word in found], autojunk=False)
    for kind, a, b, c, d in matcher.get_opcodes():
        if kind in ("equal", "insert") or sound(lyric[a:b]) == sound(found[c:d]):
            continue
        pairs = [([lyric[a + k]], [found[c + k]], a + k) for k in range(b - a)] if b - a == d - c else [(lyric[a:b], found[c:d], a)]
        different += [{"at": place, "word": " ".join(words), "heard": " ".join(other)} for words, other, place in pairs
                      if not other or sound(other) not in ("", sound(words))]
    return different


def similarity(reference: str, heard: str) -> float:
    """Character-level match between the lyric and what was recognised, 0..1."""
    a, b = normalise(reference), normalise(heard)
    if not a.isascii():                 # outside Latin script, word spacing is a spelling convention the ear cannot hear
        a, b = a.replace(" ", ""), b.replace(" ", "")
    if not a:
        return 1.0 if not b else 0.0
    return round(difflib.SequenceMatcher(None, a, b, autojunk=False).ratio(), 3)
