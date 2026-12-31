# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Em Dash Smoker
# Part of Spectro Maestro. See LICENSE and THIRD-PARTY-NOTICES.md at the root of the skill.
"""Sample playback engine: audio files the user brings, played by the notes of a track.

A patch maps note names to files: {engine: sample, samples: {C2: samples/kick.wav, D2: samples/snare.wav}}.
The name is the pitch at which the file sounds as recorded. A note plays the file with the nearest name and is
repitched by the distance, so one track can hold a drum kit, a multi-sampled instrument or one recording per section.

  play      full  the whole file sounds, however short the note is (hits, loops, recorded performances; default)
            note  the file stops with the note (pitched instruments)
  release   fade in seconds after the note ends, for `play: note`

Relative paths count from the song file. A project JSON keeps that folder in `sample_base`, relative to itself."""
from __future__ import annotations

import hashlib
import os
from fractions import Fraction

import numpy as np
import soundfile as sf
from scipy import signal

from . import theory
from .dsp import SR

ENGINE = "sample"
PLAY_MODES = ("full", "note")
DEFAULT_RELEASE = 0.2
MIN_RELEASE = 0.003             # shorter fades click
MAX_RATIO_TERM = 1000           # resampling ratio as a fraction of integers up to this: pitch error below half a cent
BASE_KEY = "sample_base"


def is_sampled(patch) -> bool:
    return isinstance(patch, dict) and patch.get("engine") == ENGINE


def anchor(project: dict, folder: str) -> dict:
    """Record the folder relative sample paths count from. `folder` holds the song file or the project JSON."""
    patches = list((project.get("patches") or {}).values()) + [track.get("inst") for track in project["tracks"]]
    if any(is_sampled(patch) for patch in patches):
        project[BASE_KEY] = os.path.normpath(os.path.join(folder, project.get(BASE_KEY, "")))
    return project


def portable(project: dict, folder: str) -> dict:
    """The project as it is written into `folder`: the sample folder relative to it, so both can move together."""
    if BASE_KEY not in project:
        return project
    try:
        base = os.path.relpath(project[BASE_KEY], folder).replace(os.sep, "/")
    except ValueError:                                   # another drive on Windows has no relative path
        base = project[BASE_KEY]
    return {**project, BASE_KEY: base}


def prepare(patch: dict, base: str | None) -> dict:
    """Check a sample patch, fill in its defaults and turn its map into [[midi, path, content hash], ...], lowest
    note first. The hash is part of the stem's cache key, so an edited file is rendered again. Raises KeyError, as every
    instrument lookup does."""
    if not isinstance(patch.get("samples"), dict) or not patch["samples"]:
        raise KeyError("a sample patch needs `samples`, a map of note names to files, e.g. {C4: samples/kick.wav}")
    patch = {"play": PLAY_MODES[0], "release": DEFAULT_RELEASE, **patch}
    if patch["play"] not in PLAY_MODES:
        raise KeyError(f"sample patch: play is {patch['play']!r}; use one of {PLAY_MODES}")
    files = []
    for name, source in patch["samples"].items():
        path = os.path.normpath(os.path.join(base or "", os.path.expanduser(str(source))))
        if not os.path.isfile(path):
            raise KeyError(f"sample file not found: {path}")
        try:
            midi = theory.note_to_midi(str(name))
            sf.info(path)
        except theory.TheoryError as error:
            raise KeyError(f"sample patch: {error}")
        except sf.LibsndfileError as error:
            raise KeyError(f"cannot read the sample ({error}); convert it to WAV or FLAC first")
        with open(path, "rb") as handle:
            files.append([midi, path, hashlib.sha1(handle.read()).hexdigest()])
    return {**patch, "samples": sorted(files)}


def nearest(patch: dict, midi: float) -> list:
    """The [midi, path, hash] entry that plays this note; the lower one when two are equally near."""
    return min(patch["samples"], key=lambda entry: abs(entry[0] - midi))


def load(path: str, semitones: float = 0.0, seconds: float | None = None) -> np.ndarray:
    """Stereo audio at the engine's sample rate, repitched by resampling. `seconds` limits the length of the result."""
    step = sf.info(path).samplerate / SR * 2.0 ** (semitones / 12.0)      # source frames per output frame
    frames = -1 if seconds is None else int(np.ceil(seconds * SR * step)) + 1
    audio, _ = sf.read(path, frames=frames, dtype="float32", always_2d=True)
    audio = audio[:, :2] if audio.shape[1] > 1 else np.repeat(audio, 2, axis=1)
    if step != 1.0 and len(audio):
        ratio = Fraction(1.0 / step).limit_denominator(MAX_RATIO_TERM)
        audio = signal.resample_poly(audio, ratio.numerator, ratio.denominator, axis=0).astype(np.float32)
    return audio


def render_voice(patch: dict, midi: float, seconds: float) -> np.ndarray:
    """One note: the nearest file at the pitch of the note, whole or cut and faded where the note ends."""
    root, path, _ = nearest(patch, midi)
    if patch["play"] == "full":
        return load(path, midi - root)
    release = max(float(patch["release"]), MIN_RELEASE)
    gate_n, release_n = max(1, int(seconds * SR)), int(release * SR)
    audio = load(path, midi - root, (gate_n + release_n) / SR)[:gate_n + release_n]
    tail = len(audio) - gate_n
    if tail > 0:
        audio[gate_n:] *= np.linspace(1.0, 0.0, release_n, dtype=np.float32)[:tail, None]
    return audio
