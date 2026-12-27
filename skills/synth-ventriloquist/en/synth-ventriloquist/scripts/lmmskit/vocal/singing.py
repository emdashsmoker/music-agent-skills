# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Em Dash Smoker
"""Turn a spoken line into a sung one: place syllables on notes, hold the vowels, replace the pitch.

Method (WORLD analysis-synthesis):
  1. consonants keep their spoken length and sit before the beat; the vowel starts on the beat; a consonant before a
     rest lasts as long as it is heard in the speech and the vowel fills the rest of the note;
  2. the vowel is lengthened only in its steady middle, its transitions stay as spoken;
  3. pitch follows the notes through a second-order glide (slight overshoot, like a voice),
     with delayed vibrato on long notes and a small seeded drift;
  4. vowels and sonorants are sung voiced, voiced obstruents only where the speech was voiced, voiceless sounds never;
     unvoiced consonants are copied from the recording instead of resynthesized, which keeps them crisp;
  5. syllable loudness is evened out, because speech swallows unstressed syllables and singing does not.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np
from scipy import signal

from ..audio import bandpass, shelf
from . import world
from .phones import (AFFRICATES, DIPHTHONGS, LENGTH_MARK, SINGLE_SYMBOL_DIPHTHONGS, VOICELESS, Phone, Syllable, fit_syllables, fold_weak_syllables, syllabify,
                     voicing)
from .tts import Unit

FRAME_S = world.FRAME_S
OUTPUT_SR = 44100
LEGATO_GAP_S = 0.09                     # notes closer than this are sung without a break
MIN_VOWEL_S = 0.045
MIN_VOWEL_SHARE = 0.4                   # of the syllable's time slot
MIN_CONSONANT_SCALE = 0.5
LEAD_MARGIN_S = 0.02
VOICE_BREAK_S = 0.015                   # an unvoiced stretch this long inside a vowel is a break: the voice after it starts anew
HISS_VOICED_SHARE = 0.5                 # a sonorant (m, n, l, r, w, j ...) voiced in less than this share of its speech is sung as noise
# The length an engine reports for a consonant before a pause runs on into the silence after it. The consonant ends where
# the speech last stands PAUSE_MARGIN_DB above the level of that take's own pauses; voices differ by 15 dB and more there,
# so the level is measured on every take. A pause too short to fall silent would set that bar above a soft consonant, so
# anything within CONSONANT_RANGE_DB of the consonant's own peak counts as heard as well. Both
# numbers were chosen by the consonant's length in the take spoken for the line-end repair, where no pause follows it:
# over 202 line ends of af_heart (female), am_michael, am_onyx and the Piper voice bryce (male) the mean difference fell
# from 232 ms (as reported) to 45 ms, and this margin gave the smallest one.
PAUSE_MARGIN_DB = 22.0
CONSONANT_RANGE_DB = 12.0
PAUSE_SMOOTH_S = 0.025                  # the level is averaged over this long, so one crackle in a pause does not count as sound
DIGITAL_SILENCE_DB = -100.0             # quieter frames are padding around the take, not the voice's silence
# The first frames of a vowel after a voiced consonant (l, m, n, v, b ...) still carry that consonant: stretched along with
# the note, the vowel opens long after the beat. The vowel has settled once its timbre (levels in mel bands, loudness left
# out) is within SETTLED_DB of its steady part, the distance that 19 in 20 frames of the steady parts themselves keep
# (measured on 90 lines of four songs, three voices); up to there it is sung at the speed it was spoken.
SETTLED_DB = 5.0
STEADY_SPAN = (0.4, 0.8)                # the steady part of a vowel's first sound, as shares of its length
TIMBRE_BANDS, TIMBRE_RANGE_HZ = 20, (200.0, 5500.0)
VOWEL_HEAD_S, VOWEL_TAIL_S = 0.03, 0.04
GLIDE_TARGET_SHARE, GLIDE_MAX_S, GLIDE_MIN_S = 0.25, 0.14, 0.06
PITCH_ANTICIPATION_S = 0.03
GLIDE_OMEGA, GLIDE_DAMPING = 52.0, 0.72          # about 50 ms rise with a few percent overshoot
VIBRATO_MIN_NOTE_S, VIBRATO_DELAY_S, VIBRATO_RAMP_S = 0.45, 0.28, 0.25
VIBRATO_RATE_HZ, VIBRATO_BASE_CENTS, VIBRATO_EXTRA_CENTS = 5.6, 18.0, 16.0
DRIFT_CENTS, DRIFT_CUTOFF_HZ = 4.0, 6.0
SCOOP_SEMITONES = 0.9
RELEASE_DROP_CENTS, RELEASE_DROP_S = 25.0, 0.08
LEVEL_BOOST_LIMIT_DB, LEVEL_CUT_LIMIT_DB, LEVEL_STRENGTH = 9.0, -6.0, 0.7
SUSTAIN_EDGE_S, SUSTAIN_LIFT_LIMIT_DB = 0.03, 8.0
SPLICE_FADE_S = 0.005
PHRASE_FADE_IN_S, PHRASE_FADE_OUT_S = 0.008, 0.06
# Bright consonants that stand out of the line: sibilants (s, z, sh) and the bursts of voiceless plosives and affricates
# (t, k, p, ch), which the speech voices render as spitty clicks. Measured on five songs (589 bright events, each
# judged by its loudest 10 ms against the median vowel body of its line): the median event sits 6 dB under the vowels,
# but 13% rise more than 3 dB above them and 4% more than 6 dB, up to +13 dB, and most of the loudest are 't' and 'k'
# bursts spilling into the vowel that follows. Only those are touched: a shelf cut above 5 kHz by the excess, at most
# the cap, on the consonant's own span plus a little of the vowel onset. Off by default (Style.sibilance = 0): on the
# loudest lines the cap of 4 dB took 2-3 dB off the bursts, left the breathy vowel onsets that own the rest of the loud
# frames untouched, and moved one line's recognition score, so it is a tool for a voice that sounds spitty, not a default.
SIBILANTS = set("szʃʒʧʤɕʑʂʐ")
BRIGHT_CONSONANTS = SIBILANTS | VOICELESS | AFFRICATES
SIBILANCE_BAND, VOWEL_BODY_BAND = (5000.0, 9000.0), (300.0, 1300.0)
SIBILANCE_OVER_DB = 3.0                  # an 's' this far above the vowels' body level stands out
SIBILANCE_CUT_DB = 4.0                   # the cap a script usually asks for (Style(sibilance=4.0))
SIBILANCE_SHELF_HZ = 5000.0
SIBILANCE_MARGIN_S = 0.01                # taken before the phone span, so the cut covers its onset
SIBILANCE_TAIL_S = 0.02                  # taken after it: a burst spills into the first frames of the vowel
SIBILANCE_FRAME_S = 0.01                 # an 's' is judged by its loudest 10 ms, which is what the ear picks out
HIGHPASS_HZ = 70.0
# Held "ee" vowels (he, she, we, see) come out thin. Measured on the dry lead stems of seven finished songs (1,655
# syllables): an ee syllable's 300-1300 Hz body sat 9 dB under the median body of its line while its energy above
# 1.3 kHz matched the body, so the word is quiet and sharp at once. The vowel has little body to begin with (first
# formant near 300 Hz, second above 2 kHz) and the stretch keeps it so; a singer opens the vowel toward "ih" on a held
# note to fill it. The fill does the equivalent on the spectral envelope: it raises the 400-1200 Hz region of ee
# frames toward the body level of the line's other vowels, and thins the breath noise above 2 kHz that makes the hiss.
# Off by default (Style.vowel_body = 0) until the listening tests settle the strength.
VOWEL_FILL_SYMBOLS = {"i"}                # the ee vowel; the length mark is stripped before the test
VOWEL_FILL_MIN_S = 0.2                    # shorter vowels are mostly transition and are left alone
VOWEL_FILL_BODY_HZ = (300.0, 1300.0)      # the body band: the deficit is measured here and the fill covers it
VOWEL_FILL_FLAT_HZ = (400.0, 1100.0)      # the fill is flat here and ramps to nothing at the body band's edges
VOWEL_FILL_UNDER_DB = 3.0                 # the fill aims this far under the other vowels: ee is a lighter vowel by nature
VOWEL_FILL_LIMIT_DB = 10.0                # the deficit of a sung ee is about 10 dB on the envelope; more would remake the vowel
VOWEL_FILL_EDGE_S = 0.03                  # ramps at the vowel's ends so transitions keep their shape
VOWEL_FILL_BREATH_HZ = 2000.0             # breath noise above this is thinned on filled frames
VOWEL_FILL_BREATH_SHARE = 0.5             # share of that noise removed at strength 1
FORMANT_SHIFT_THRESHOLD_ST, FORMANT_SHIFT_SHARE = 5.0, 0.0   # measured: moving formants with the pitch did not help
TARGET_PEAK = 0.7
# The engine's phone times are off by a few tens of milliseconds now and then, most often on the first word of a line:
# the span reported as the vowel then covers the consonant before it, and the stretch holds noise ("share" came out
# as a long "sh"). Before planning, each vowel whose reported span is mostly unvoiced is moved onto the nearest run
# of voiced frames (world.truly_voiced) inside its own syllable and the halves of the consonants that touch it.
SETTLE_GOOD_SHARE = 0.6                 # a vowel whose middle is this voiced is left where the engine put it
SETTLE_REACH_S = 0.08                   # how far past a reported edge the search may go
SETTLE_MIN_RUN_S = 0.03                 # shorter voiced runs are transitions, not a vowel
SETTLE_SKIP_VOWELS = set("əɐᵻɚ")        # reduced vowels are breathy by nature: a quiet schwa is the sound, not a misplacement


@dataclass
class SungNote:
    start: float                        # seconds from the first note of the line
    duration: float
    pitch: float                        # MIDI note number


@dataclass
class Style:
    """Performance settings; the defaults suit pop and electronic vocals."""
    vibrato: float = 1.0                # 0 = straight tone, 2 = wide
    scoop: float = 0.6                  # how far phrase starts slide up into the note (0-1)
    drift: float = 1.0                  # random pitch wander
    evenness: float = LEVEL_STRENGTH    # 0 keeps speech dynamics, 1 makes every syllable equally loud
    sibilance: float = 0.0              # largest cut (dB above 5 kHz) of an 's', 't' or 'k' that stands out of the line; 0 (default) leaves them alone
    vowel_body: float = 0.0             # 1 gives held ee vowels the body of the line's other vowels (at most 6 dB); 0 (default) leaves them thin
    seed: int = 0


@dataclass
class SungLine:
    audio: np.ndarray                   # mono, OUTPUT_SR
    lead_in: float                      # seconds of audio before the first note's beat
    layout: list[dict] = field(default_factory=list)       # per syllable: text, vowel span, pitches (for figures and checks)
    f0_target: np.ndarray | None = None
    notes: list[SungNote] = field(default_factory=list)


@dataclass
class _Segment:
    out_start: float
    out_end: float
    src_start: float
    src_end: float
    kind: str                           # 'consonant', 'lead' (unvoiced start of a vowel), 'vowel', 'glide', 'silence'
    syllable: int
    phone: Phone | None = None


def _duration(phones: list[Phone]) -> float:
    return sum(p.duration for p in phones)


def assign(unit: Unit, groups: list[list[SungNote]], lang: str | None = None) -> list[Syllable]:
    """Syllables of the spoken line, folded to one per note group. Raises with a per-word table if counts differ."""
    syllables = fold_weak_syllables(fit_syllables(syllabify(unit.phones, lang), len(groups), lang), len(groups))
    if len(syllables) != len(groups):
        spoken = " | ".join(s.text for s in syllabify(unit.phones, lang))
        raise ValueError(f"'{unit.text}' is spoken as {len(syllabify(unit.phones, lang))} syllables ({spoken}) but the melody has "
                         f"{len(groups)} sung syllables. Add or remove notes, tie notes with '~', or reword the line.")
    return syllables


def _reading_level(audio: np.ndarray, sr: int) -> np.ndarray:
    """Level of a take in dB per frame, averaged over PAUSE_SMOOTH_S."""
    edges = np.round(np.arange(int(len(audio) / (sr * FRAME_S)) + 1) * FRAME_S * sr).astype(int)
    total = np.concatenate([[0.0], np.cumsum(audio.astype(np.float64) ** 2)])
    power = np.diff(total[np.minimum(edges, len(audio))]) / np.maximum(np.diff(edges), 1)
    side = int(PAUSE_SMOOTH_S / FRAME_S) // 2
    window = np.ones(2 * side + 1) / (2 * side + 1)
    return 10 * np.log10(np.maximum(np.convolve(np.pad(power, side, mode="edge"), window, mode="valid"), 0.0) + 1e-12)


def _pause_level(phones: list[Phone], level: np.ndarray) -> float:
    """How loud this take's own pauses are (dB): the median over the frames no sound claims. A take without a recorded
    pause has no silence to take off, so everything in it counts as sound."""
    pause = np.ones(len(level), dtype=bool)
    for phone in phones:
        if phone.symbol != " ":
            pause[int(phone.start / FRAME_S):int(phone.end / FRAME_S)] = False
    quiet = level[pause & (level > DIGITAL_SILENCE_DB)]
    return float(np.median(quiet)) if len(quiet) else -np.inf


def _heard(coda: list[Phone], level: np.ndarray, audible: float) -> list[Phone]:
    """The closing consonants of a syllable before a rest, cut to the part that is heard in the speech. A t or k is silent
    and then bursts, so the last loud frame counts and the closure before it stays inside the consonant."""
    first = int(coda[0].start / FRAME_S)
    inside = level[first:int(round(coda[-1].end / FRAME_S))]
    if not len(inside):
        return coda
    loud = np.nonzero(inside > min(audible, float(inside.max()) - CONSONANT_RANGE_DB))[0]
    return _cut(coda, (first + int(loud[-1]) + 1) * FRAME_S)


def _cut(phones: list[Phone], until: float) -> list[Phone]:
    """The sounds up to a moment of the speech; the ones after it are dropped."""
    return [replace(p, end=min(p.end, until)) for p in phones if p.start < until]


def _vowel_settled(syllable: Syllable, envelope: np.ndarray, sr: int, start: float) -> float:
    """When the vowel has left the consonant before it, searched from `start`: the first frame of its first sound whose
    timbre is within SETTLED_DB of the steady part of the same sound."""
    first = syllable.nucleus[0]
    a, b = int(start / FRAME_S), int(first.end / FRAME_S)
    timbre = _timbre(envelope[a:b], sr)
    steady = timbre[int(STEADY_SPAN[0] * (b - a)):int(np.ceil(STEADY_SPAN[1] * (b - a)))]
    if not len(steady):
        return start
    distance = np.sqrt(np.mean((timbre - np.median(steady, axis=0)) ** 2, axis=1))
    near = np.nonzero(distance <= SETTLED_DB)[0]
    return start if len(near) == 0 or near[0] == 0 else (a + int(near[0])) * FRAME_S


def _timbre(envelope: np.ndarray, sr: int) -> np.ndarray:
    """Spectral envelope frames as TIMBRE_BANDS mel-spaced levels (dB) around their own mean."""
    mel = 2595.0 * np.log10(1.0 + np.array(TIMBRE_RANGE_HZ) / 700.0)
    edges = 700.0 * (10.0 ** (np.linspace(mel[0], mel[1], TIMBRE_BANDS + 1) / 2595.0) - 1.0)
    bins = np.round(edges / (0.5 * sr) * (envelope.shape[1] - 1)).astype(int)
    level = np.stack([10 * np.log10(envelope[:, low:max(high, low + 1)].mean(axis=1) + 1e-20) for low, high in zip(bins, bins[1:])], axis=1)
    return level - level.mean(axis=1, keepdims=True)


def _plan(syllables: list[Syllable], groups: list[list[SungNote]], voiced: np.ndarray, unit: Unit,
          envelope: np.ndarray) -> tuple[list[_Segment], float, list[dict]]:
    """Lay every sound of the line onto the output timeline. `voiced` are the speech's truly voiced frames and `envelope`
    its spectral envelope.

    The beat falls where each vowel's voice really starts: an unvoiced start of the vowel (aspiration after p, t, k
    or h, a breathy or glottal opening) is sung before the beat together with the consonants, and so is the tail of the
    word before when a break parts it from the vowel's own voice.
    The lead segment keeps the speech's own voicing instead of being sung voiced, so the voice does not start ahead
    of the beat.
    """
    voiced_from = [_voicing_onset(s, voiced) for s in syllables]
    leads = [start - s.nucleus[0].start if s.nucleus else 0.0 for s, start in zip(syllables, voiced_from)]
    onsets = [_duration(s.onset) + lead for s, lead in zip(syllables, leads)]
    starts = [g[0].start for g in groups]
    ends = [g[-1].start + g[-1].duration for g in groups]
    count = len(syllables)
    # A rest shorter than the next syllable's opening consonants cannot be heard as a rest: sing through it.
    legato = [i + 1 < count and starts[i + 1] - ends[i] < max(LEGATO_GAP_S, onsets[i + 1]) for i in range(count)]
    hissing = _hissing(syllables, legato, voiced, unit.phones)
    level = _reading_level(unit.audio, unit.sr)
    audible = _pause_level(unit.phones, level) + PAUSE_MARGIN_DB
    codas = [s.coda if legato[i] or not s.coda else _heard(s.coda, level, audible) for i, s in enumerate(syllables)]
    scale_on, scale_co = [1.0] * count, [1.0] * count
    vowel_end = [0.0] * count
    crowded = [False] * count                                      # squeezed as far as they may be, the consonants still crowd the vowel
    for i in range(count):
        slot_end = starts[i + 1] if legato[i] else ends[i]
        following = onsets[i + 1] if legato[i] else 0.0
        room = slot_end - starts[i]
        need = max(MIN_VOWEL_S, MIN_VOWEL_SHARE * room)
        consonants = _duration(codas[i]) + following
        if consonants > 0 and room - consonants < need:          # squeeze the consonants, never below half length
            factor = max(MIN_CONSONANT_SCALE, (room - need) / consonants)
            scale_co[i] = factor
            if legato[i]:
                scale_on[i + 1] = factor
            crowded[i] = consonants * factor > room - need + 1e-9
            if crowded[i] and not legato[i]:                     # nothing follows, so the end of the consonant can go
                codas[i] = _cut(codas[i], codas[i][0].start + max(0.0, room - need) / factor)
                consonants = _duration(codas[i])
            consonants *= factor
        vowel_end[i] = max(starts[i] + min(MIN_VOWEL_S, room * 0.5), slot_end - consonants)
    lead_in = onsets[0] * scale_on[0] + LEAD_MARGIN_S
    segments: list[_Segment] = []
    layout: list[dict] = []
    cursor = 0.0                                                   # output time already filled

    def place(phones, out_start, scale, index):
        position = out_start
        for phone in phones:
            length = phone.duration * scale
            segments.append(_Segment(position, position + length, phone.start, phone.end, "consonant", index, phone))
            position += length
        return position

    for i, syllable in enumerate(syllables):
        onset_start = lead_in + starts[i] - onsets[i] * scale_on[i]
        if onset_start > cursor + 1e-6:
            segments.append(_Segment(cursor, onset_start, 0.0, 0.0, "silence", i))
        lead_start = place(syllable.onset, onset_start, scale_on[i], i)
        v0, v1 = lead_in + starts[i], lead_in + vowel_end[i]
        if leads[i] > 1e-4:
            segments.append(_Segment(lead_start, v0, syllable.nucleus[0].start, voiced_from[i], "lead", i, syllable.nucleus[0]))
        settled = _vowel_settled(syllable, envelope, unit.sr, voiced_from[i]) if _after_voiced_consonant(syllables, i) else voiced_from[i]
        segments += _vowel_segments(syllable, v0, v1, i, voiced_from[i], settled)
        cursor = place(codas[i], v1, scale_co[i], i)
        layout.append({"text": syllable.text, "vowel_start": v0, "vowel_end": v1, "end": cursor, "legato": legato[i],
                       "pitches": [n.pitch for n in groups[i]], "squeezed": min(scale_on[i], scale_co[i]) < 0.999, "crowded": crowded[i], "hiss": hissing[i]})
    return segments, lead_in, layout


def _hissing(syllables: list[Syllable], legato: list[bool], voiced: np.ndarray, phones: list[Phone]) -> list[bool]:
    """Per syllable, whether a sonorant in it is sung as noise: less than HISS_VOICED_SHARE of the speech it was given is
    voiced, though the sound right before it is a vowel or a sonorant. After an obstruent a sonorant loses its voice in
    natural speech. The closing consonants before a rest or a pause of the speech are left out: the length an engine reports
    for them runs on into the silence."""
    timed = [phone for phone in phones if phone.duration > 1e-6]                # zero-length word breaks are no sound
    before = {id(phone): previous for previous, phone in zip(timed, timed[1:])}
    after = {id(phone): following for phone, following in zip(timed, timed[1:])}

    def noisy(phone: Phone) -> bool:
        if voicing(phone.symbol) != "sonorant" or id(phone) not in before or voicing(before[id(phone)].symbol) not in ("vowel", "sonorant"):
            return False
        first = int(phone.start / FRAME_S)
        speech = voiced[first:max(first + 1, int(phone.end / FRAME_S))]
        return bool(len(speech) and speech.mean() < HISS_VOICED_SHARE)
    result = []
    for index, syllable in enumerate(syllables):
        last = next((phone for phone in reversed(syllable.phones) if phone.duration > 1e-6), None)
        following = after.get(id(last))
        closes = not legato[index] or following is None or voicing(following.symbol) == "pause"
        result.append(any(noisy(phone) for phone in syllable.onset + ([] if closes else syllable.coda)))
    return result


def _after_voiced_consonant(syllables: list[Syllable], index: int) -> bool:
    """Whether the vowel is spoken straight out of a voiced consonant: its own onset, or the coda it is tied to."""
    syllable = syllables[index]
    if not syllable.nucleus:
        return False
    before = syllable.onset[-1:] or (syllables[index - 1].coda[-1:] if index else [])
    return bool(before) and voicing(before[0].symbol) in ("sonorant", "voiced") and syllable.nucleus[0].start - before[0].end < FRAME_S


def _voicing_onset(syllable: Syllable, voiced: np.ndarray) -> float:
    """When the voice really starts inside the syllable's vowel, searched over the first half of its first sound: after the
    last break of VOICE_BREAK_S or more there. Breath, aspiration, a glottal gap and the tail of the word before it belong
    ahead of the beat, with the consonants."""
    if not syllable.nucleus:
        return 0.0
    first = syllable.nucleus[0]
    a, b = int(first.start / FRAME_S), min(int((first.start + 0.5 * first.duration) / FRAME_S), len(voiced))
    found = np.nonzero(voiced[a:b])[0]
    if len(found) == 0:
        return first.start
    restarts = np.nonzero(np.diff(found) > int(round(VOICE_BREAK_S / FRAME_S)))[0]
    return max(first.start, (a + float(found[restarts[-1] + 1 if len(restarts) else 0])) * FRAME_S)


def _vowel_segments(syllable: Syllable, out_start: float, out_end: float, index: int, src_start: float, settled: float) -> list[_Segment]:
    """Map the vowel onto its note: transitions at spoken speed, steady part stretched, diphthong glide at the end.
    `src_start` is where the vowel's voice starts in the speech (the beat falls there) and `settled` where its timbre
    has cleared the voiced consonant before it (`src_start` when there is none)."""
    if not syllable.nucleus:
        return [_Segment(out_start, out_end, 0.0, 0.0, "silence", index)]
    src_end = syllable.nucleus[-1].end
    src_length, out_length = src_end - src_start, out_end - out_start
    first = syllable.nucleus[0].symbol.replace(LENGTH_MARK, "")
    has_glide = len(syllable.nucleus) > 1 or first in SINGLE_SYMBOL_DIPHTHONGS or first in DIPHTHONGS
    if has_glide:
        # Hold the first vowel target, then move to the second sound only at the end of the note.
        split = syllable.nucleus[0].end if len(syllable.nucleus) > 1 else src_start + 0.6 * src_length
        glide_out = float(np.clip(GLIDE_TARGET_SHARE * out_length, GLIDE_MIN_S, GLIDE_MAX_S))
        glide_out = min(glide_out, 0.5 * out_length)
        held = [_Segment(out_start, out_end - glide_out, src_start, split, "vowel", index, syllable.nucleus[0])]
        if src_start < settled < split and out_length - glide_out > split - src_start:      # lengthened: only from where it has settled
            held = [_Segment(out_start, out_start + settled - src_start, src_start, settled, "vowel", index, syllable.nucleus[0]),
                    _Segment(out_start + settled - src_start, out_end - glide_out, settled, split, "vowel", index, syllable.nucleus[0])]
        return held + [_Segment(out_end - glide_out, out_end, split, src_end, "glide", index, syllable.nucleus[-1])]
    head, tail = min(VOWEL_HEAD_S, 0.2 * src_length), min(VOWEL_TAIL_S, 0.25 * src_length)
    if out_length > src_length and settled < src_end - tail:
        head = max(head, settled - src_start)
    if out_length <= head + tail + FRAME_S:
        return [_Segment(out_start, out_end, src_start, src_end, "vowel", index, syllable.nucleus[0])]
    return [_Segment(out_start, out_start + head, src_start, src_start + head, "vowel", index, syllable.nucleus[0]),
            _Segment(out_start + head, out_end - tail, src_start + head, src_end - tail, "vowel", index, syllable.nucleus[0]),
            _Segment(out_end - tail, out_end, src_end - tail, src_end, "vowel", index, syllable.nucleus[0])]


def _glide(target: np.ndarray, resets: list[tuple[int, float]]) -> np.ndarray:
    """Second-order response to a stepwise pitch target (semitones). resets: (frame, starting value) at phrase starts."""
    steps_per_frame = 5
    dt = FRAME_S / steps_per_frame
    reset_at = dict(resets)
    value, velocity = target[0], 0.0
    result = np.empty_like(target)
    for frame, goal in enumerate(target):
        if frame in reset_at:
            value, velocity = reset_at[frame], 0.0
        for _ in range(steps_per_frame):
            acceleration = GLIDE_OMEGA ** 2 * (goal - value) - 2 * GLIDE_DAMPING * GLIDE_OMEGA * velocity
            velocity += acceleration * dt
            value += velocity * dt
        result[frame] = value
    return result


def pitch_curve(groups: list[list[SungNote]], lead_in: float, total_frames: int, style: Style) -> np.ndarray:
    """Target f0 in Hz for every output frame (never 0: voicing is decided elsewhere)."""
    rng = np.random.default_rng(style.seed)
    notes = [n for g in groups for n in g]
    target = np.full(total_frames, notes[0].pitch, dtype=float)
    resets = []
    previous_end = None
    for note in notes:
        start = int(max(0.0, lead_in + note.start - PITCH_ANTICIPATION_S) / FRAME_S)
        target[start:] = note.pitch
        if previous_end is None or note.start - previous_end > LEGATO_GAP_S:       # phrase start: slide up into the note
            resets.append((max(0, start - 2), note.pitch - SCOOP_SEMITONES * style.scoop))
        previous_end = note.start + note.duration
    curve = _glide(target, resets)
    for index, note in enumerate(notes):
        first, last = int((lead_in + note.start) / FRAME_S), min(total_frames, int((lead_in + note.start + note.duration) / FRAME_S))
        if last <= first:
            continue
        times = np.arange(last - first) * FRAME_S
        if note.duration >= VIBRATO_MIN_NOTE_S and style.vibrato > 0:
            delay = min(VIBRATO_DELAY_S, 0.4 * note.duration)
            depth = (VIBRATO_BASE_CENTS + VIBRATO_EXTRA_CENTS * min(1.0, (note.duration - VIBRATO_MIN_NOTE_S))) * style.vibrato
            rate = VIBRATO_RATE_HZ * (1.0 + rng.uniform(-0.05, 0.05))
            envelope = np.clip((times - delay) / VIBRATO_RAMP_S, 0.0, 1.0)
            curve[first:last] += depth / 100.0 * envelope * np.sin(2 * np.pi * rate * (times - delay))
        following = notes[index + 1].start if index + 1 < len(notes) else None
        if following is None or following - (note.start + note.duration) > LEGATO_GAP_S:   # phrase end: let the pitch sag
            tail = min(last - first, int(RELEASE_DROP_S / FRAME_S))
            curve[last - tail:last] -= RELEASE_DROP_CENTS / 100.0 * np.linspace(0.0, 1.0, tail)
    if style.drift > 0:
        noise = rng.standard_normal(total_frames + 200)
        b, a = signal.butter(2, DRIFT_CUTOFF_HZ, fs=1.0 / FRAME_S)
        wander = signal.lfilter(b, a, noise)[200:]
        curve += DRIFT_CENTS / 100.0 * style.drift * wander / (np.std(wander) + 1e-9)
    return 440.0 * 2.0 ** ((curve - 69.0) / 12.0)


def _warp_envelope(envelope: np.ndarray, ratio: float) -> np.ndarray:
    """Shift formants by `ratio` (>1 = up) by resampling each envelope frame along frequency."""
    bins = envelope.shape[1]
    positions = np.arange(bins) / ratio
    low = np.clip(np.floor(positions).astype(int), 0, bins - 1)
    high = np.clip(low + 1, 0, bins - 1)
    weight = np.clip(positions - low, 0.0, 1.0)
    return envelope[:, low] * (1 - weight) + envelope[:, high] * weight


def _settle_nuclei(syllables: list[Syllable], voiced: np.ndarray) -> int:
    """Move each badly placed vowel onto the voiced frames near it, in place on the phones. Returns how many moved.

    Reduced vowels are left alone (see SETTLE_SKIP_VOWELS).
    The search runs from half-way into the consonant before the vowel to SETTLE_REACH_S past its reported end, but
    never into a neighbouring syllable's vowel: a breathy schwa next to a full vowel is breathy, not misplaced, and
    taking the neighbour's frames would sing that vowel twice. Of the voiced runs found, the one nearest the reported
    span is taken, trimmed to the reported length; the consonants that touch the vowel follow its new edges.
    """
    frames = len(voiced)
    moved = 0
    for position, syllable in enumerate(syllables):
        if not syllable.nucleus:
            continue
        first, last = syllable.nucleus[0], syllable.nucleus[-1]
        if first.symbol.replace(LENGTH_MARK, "") in SETTLE_SKIP_VOWELS:
            continue
        a, b = int(first.start / FRAME_S), max(int(last.end / FRAME_S), int(first.start / FRAME_S) + 1)
        edge = max(1, (b - a) // 5)
        middle = voiced[min(a + edge, frames):min(max(b - edge, a + edge + 1), frames)]
        if len(middle) and middle.mean() >= SETTLE_GOOD_SHARE:
            continue
        before = syllable.onset[-1] if syllable.onset else None
        start = first.start - (min(SETTLE_REACH_S, 0.5 * before.duration) if before else SETTLE_REACH_S)
        end = last.end + SETTLE_REACH_S
        previous = next((s for s in reversed(syllables[:position]) if s.nucleus), None)
        following = next((s for s in syllables[position + 1:] if s.nucleus), None)
        if previous is not None:
            start = max(start, previous.nucleus[-1].end)
        if following is not None:
            end = min(end, following.nucleus[0].start)
        lo, hi = max(0, int(start / FRAME_S)), min(frames, int(end / FRAME_S))
        runs, run_start = [], None
        for index in range(lo, hi + 1):
            if index < hi and voiced[index]:
                run_start = index if run_start is None else run_start
            elif run_start is not None:
                runs.append((run_start, index))
                run_start = None
        runs = [r for r in runs if (r[1] - r[0]) * FRAME_S >= SETTLE_MIN_RUN_S]
        if not runs:
            continue
        nearest = min(runs, key=lambda r: max(0, r[0] - b, a - r[1]))
        length = max(b - a, int(SETTLE_MIN_RUN_S / FRAME_S))
        new_start = nearest[0] * FRAME_S if nearest[0] > a else max(nearest[0], min(a, nearest[1] - length)) * FRAME_S
        new_end = min(nearest[1] * FRAME_S, new_start + length * FRAME_S)
        if len(syllable.nucleus) > 1:                       # a diphthong keeps its inner split in proportion
            scale = (new_end - new_start) / max(last.end - first.start, 1e-6)
            for phone in syllable.nucleus:
                phone.start, phone.end = new_start + (phone.start - first.start) * scale, new_start + (phone.end - first.start) * scale
        first.start, last.end = new_start, new_end
        if before is not None:
            before.end = max(before.start, new_start)
        shift = new_end
        for phone in syllable.coda:                          # the coda follows the vowel, keeping its lengths
            duration = phone.duration
            phone.start, phone.end = shift, shift + duration
            shift += duration
        moved += 1
    return moved


def sing(unit: Unit, groups: list[list[SungNote]], style: Style | None = None, analysis=None, lang: str | None = None) -> SungLine:
    """Sing a spoken line in `lang`. groups holds one list of notes per sung syllable (several notes = a slur)."""
    style = style or Style()
    syllables = assign(unit, groups, lang)
    f0, envelope, aperiodicity = analysis if analysis is not None else world.analyze(unit.audio, unit.sr)
    source_truly_voiced = world.truly_voiced(f0, envelope, aperiodicity, unit.sr)
    _settle_nuclei(syllables, source_truly_voiced)
    segments, lead_in, layout = _plan(syllables, groups, source_truly_voiced, unit, envelope)
    total = segments[-1].out_end + PHRASE_FADE_OUT_S
    frames = int(np.ceil(total / FRAME_S))
    source_frames = len(f0)
    source_index = np.zeros(frames)
    region = np.zeros(frames, dtype=int)                 # 0 silence, 1 consonant, 2 vowel (held or glide)
    sound = np.full(frames, "pause", dtype="<U8")       # voicing class of what each frame sings (phones.voicing)
    owner = np.full(frames, -1)
    for segment in segments:
        first, last = int(round(segment.out_start / FRAME_S)), min(frames, int(round(segment.out_end / FRAME_S)))
        if last <= first or segment.kind == "silence":
            continue
        ramp = (np.arange(first, last) - first + 0.5) / (last - first)
        source_index[first:last] = (segment.src_start + ramp * (segment.src_end - segment.src_start)) / FRAME_S
        region[first:last] = 1 if segment.kind in ("consonant", "lead") else 2
        # A lead (the unvoiced start of a vowel, sung before the beat) keeps the speech's voicing, like a voiced obstruent.
        sound[first:last] = {"consonant": voicing(segment.phone.symbol), "lead": "voiced"}.get(segment.kind, "vowel")
        owner[first:last] = segment.syllable
    low = np.clip(np.floor(source_index).astype(int), 0, source_frames - 1)
    high = np.clip(low + 1, 0, source_frames - 1)
    weight = (source_index - low)[:, None]
    sung_envelope = np.exp(np.log(envelope[low]) * (1 - weight) + np.log(envelope[high]) * weight)
    sung_aperiodicity = aperiodicity[low] * (1 - weight) + aperiodicity[high] * weight
    source_voiced = source_truly_voiced[np.clip(np.round(source_index).astype(int), 0, source_frames - 1)]
    voiced = _voicing(sound, source_voiced, sung_aperiodicity)

    # Loudness: bring each syllable's vowel toward the level of the line's stronger vowels.
    energy = envelope.sum(axis=1)
    vowel_levels = []
    for syllable in syllables:
        a, b = int(syllable.nucleus[0].start / FRAME_S), max(int(syllable.nucleus[-1].end / FRAME_S), int(syllable.nucleus[0].start / FRAME_S) + 1)
        vowel_levels.append(10 * np.log10(np.mean(energy[a:b]) + 1e-20))
    reference = np.percentile(vowel_levels, 75)
    gains_db = [float(np.clip((reference - level) * style.evenness, LEVEL_CUT_LIMIT_DB, LEVEL_BOOST_LIMIT_DB)) for level in vowel_levels]
    centres = [(item["vowel_start"] + item["vowel_end"]) / 2 / FRAME_S for item in layout]
    gain_curve = np.interp(np.arange(frames), centres, gains_db) if len(centres) > 1 else np.full(frames, gains_db[0])
    sung_envelope *= (10 ** (gain_curve / 10))[:, None]
    sung_envelope *= (10 ** (_sustain_gain_db(sung_envelope, layout, style.evenness) / 10))[:, None]
    _fill_vowel_body(sung_envelope, sung_aperiodicity, syllables, layout, unit.sr, style.vowel_body)

    target = pitch_curve(groups, lead_in, frames, style)
    voiced_source = f0[f0 > 0]
    if len(voiced_source):
        shift = 12 * np.log2(np.median(target[region == 2]) / np.median(voiced_source)) if (region == 2).any() else 0.0
        if abs(shift) > FORMANT_SHIFT_THRESHOLD_ST:      # far from the speaking pitch: move the formants a little the same way
            sung_envelope = _warp_envelope(sung_envelope, 2 ** (shift * FORMANT_SHIFT_SHARE / 12))
    sung_f0 = np.where(voiced, target, 0.0)
    silent = region == 0
    sung_envelope[silent] = 1e-12
    audio = world.synthesize(sung_f0, sung_envelope, sung_aperiodicity, unit.sr)[:int(total * unit.sr)]
    audio = _restore_consonants(audio, unit, segments, gain_curve)
    audio = _tame_sibilants(audio, unit.sr, segments, layout, style.sibilance)
    audio = _shape_phrases(audio, unit.sr, layout)
    audio = _finish(audio, unit.sr)
    return SungLine(audio, lead_in, layout, np.where(voiced, target, 0.0), [n for g in groups for n in g])


def _voicing(sound: np.ndarray, source_voiced: np.ndarray, sung_aperiodicity: np.ndarray) -> np.ndarray:
    """Which output frames are sung voiced. Vowels and sonorants always are; a voiced obstruent (b, d, z, v) only where
    the speech was really voiced there; voiceless sounds never. A pitch put under a hiss the tracker happened to
    voice is heard as a pitched noise, so the source's voicing is the truly voiced one (world.truly_voiced).
    A vowel or sonorant sung over a devoiced stretch of the speech borrows, in place, the periodicity of the line's
    voiced ones: its own aperiodicity is pure noise."""
    must_voice = np.isin(sound, ("vowel", "sonorant"))
    voiced = must_voice | ((sound == "voiced") & source_voiced)
    forced = must_voice & ~source_voiced
    clean = must_voice & source_voiced
    if forced.any() and clean.any():
        reference = np.median(sung_aperiodicity[clean], axis=0)
        sung_aperiodicity[forced] = np.minimum(sung_aperiodicity[forced], reference)
    return voiced


def _sustain_gain_db(sung_envelope: np.ndarray, layout: list[dict], strength: float) -> np.ndarray:
    """Gain per frame that keeps a held vowel from fading the way a spoken vowel does.

    Inside each vowel the quieter frames are raised toward the vowel's own strong level; the first and
    last moments are left alone so attacks and releases keep their shape.
    """
    gain = np.zeros(len(sung_envelope))
    level = 10 * np.log10(sung_envelope.sum(axis=1) + 1e-30)
    edge = int(SUSTAIN_EDGE_S / FRAME_S)
    for item in layout:
        first, last = int(item["vowel_start"] / FRAME_S), min(len(gain), int(item["vowel_end"] / FRAME_S))
        if last - first < 4 * edge:
            continue
        reference = np.percentile(level[first:last], 80)
        lift = np.clip((reference - level[first:last]) * strength, 0.0, SUSTAIN_LIFT_LIMIT_DB)
        taper = np.ones(last - first)
        taper[:edge] = np.linspace(0.0, 1.0, edge)
        taper[-edge:] = np.linspace(1.0, 0.0, edge)
        gain[first:last] = lift * taper
    return gain


def _flat_top_window(frequencies: np.ndarray, band: tuple[float, float], flat: tuple[float, float]) -> np.ndarray:
    """1 inside `flat`, 0 outside `band`, half-cosine ramps between them on a log-frequency axis."""
    window = np.zeros(len(frequencies))
    ramp_in = (frequencies > band[0]) & (frequencies < flat[0])
    ramp_out = (frequencies > flat[1]) & (frequencies < band[1])
    window[(frequencies >= flat[0]) & (frequencies <= flat[1])] = 1.0
    window[ramp_in] = 0.5 - 0.5 * np.cos(np.pi * (np.log(frequencies[ramp_in]) - np.log(band[0])) / (np.log(flat[0]) - np.log(band[0])))
    window[ramp_out] = 0.5 + 0.5 * np.cos(np.pi * (np.log(frequencies[ramp_out]) - np.log(flat[1])) / (np.log(band[1]) - np.log(flat[1])))
    return window


def _fill_vowel_body(sung_envelope: np.ndarray, sung_aperiodicity: np.ndarray, syllables: list[Syllable], layout: list[dict],
                     sr: int, strength: float) -> None:
    """Give held ee vowels the 400-1200 Hz body of the line's other vowels, in place (see VOWEL_FILL_* above).

    The deficit is each ee vowel's median body level against the median body level of the line's other vowels less
    VOWEL_FILL_UNDER_DB; the
    lift is that deficit times `strength`, capped, flat over the middle of the body band with cosine ramps to its
    edges, and ramped in time at the vowel's ends. Breath noise above 2 kHz is thinned on the same frames.
    """
    if strength <= 0:
        return
    bins = sung_envelope.shape[1]
    frequencies = np.arange(bins) * sr / (2 * (bins - 1))
    body = (frequencies >= VOWEL_FILL_BODY_HZ[0]) & (frequencies < VOWEL_FILL_BODY_HZ[1])
    level = 10 * np.log10(sung_envelope[:, body].sum(axis=1) + 1e-30)
    window = _flat_top_window(frequencies, VOWEL_FILL_BODY_HZ, VOWEL_FILL_FLAT_HZ)
    breath = frequencies >= VOWEL_FILL_BREATH_HZ
    spans = [(int(item["vowel_start"] / FRAME_S), min(len(level), int(item["vowel_end"] / FRAME_S))) for item in layout]
    is_ee = [bool(s.nucleus) and not s.diphthong and s.nucleus[0].symbol.replace(LENGTH_MARK, "") in VOWEL_FILL_SYMBOLS for s in syllables]
    others = np.concatenate([level[a:b] for (a, b), ee in zip(spans, is_ee) if not ee and b > a] or [np.array([])])
    if not len(others):
        return
    reference = float(np.median(others))
    edge = int(VOWEL_FILL_EDGE_S / FRAME_S)
    for (first, last), ee in zip(spans, is_ee):
        if not ee or (last - first) * FRAME_S < VOWEL_FILL_MIN_S:
            continue
        lift = float(np.clip((reference - VOWEL_FILL_UNDER_DB - np.median(level[first:last])) * strength, 0.0, VOWEL_FILL_LIMIT_DB))
        if lift <= 0:
            continue
        taper = np.ones(last - first)
        taper[:edge] = np.linspace(0.0, 1.0, edge)
        taper[-edge:] = np.linspace(1.0, 0.0, edge)
        sung_envelope[first:last] *= 10 ** (lift * taper[:, None] * window[None, :] / 10)
        sung_aperiodicity[first:last, breath] *= 1 - VOWEL_FILL_BREATH_SHARE * strength * taper[:, None]


def _restore_consonants(audio: np.ndarray, unit: Unit, segments: list[_Segment], gain_curve: np.ndarray) -> np.ndarray:
    """Copy unvoiced consonants straight from the recording where they kept their spoken length."""
    sr = unit.sr
    fade = int(SPLICE_FADE_S * sr)
    result = audio.copy()
    for segment in segments:
        if segment.kind != "consonant" or segment.phone is None or segment.phone.symbol[0] not in VOICELESS:
            continue
        out_length, src_length = segment.out_end - segment.out_start, segment.src_end - segment.src_start
        if abs(out_length - src_length) > 0.002 or src_length < 2 * SPLICE_FADE_S:
            continue
        a, b = int(segment.out_start * sr), int(segment.out_start * sr) + int(src_length * sr)
        s0 = int(segment.src_start * sr)
        if b > len(result) or s0 + (b - a) > len(unit.audio):
            continue
        piece = unit.audio[s0:s0 + (b - a)] * 10 ** (gain_curve[min(len(gain_curve) - 1, int(segment.out_start / FRAME_S))] / 20)
        window = np.ones(b - a)
        window[:fade] = np.linspace(0.0, 1.0, fade)
        window[-fade:] = np.linspace(1.0, 0.0, fade)
        result[a:b] = result[a:b] * (1 - window) + piece * window
    return result


def _band_db(piece: np.ndarray, sr: int, band: tuple[float, float], peak: bool = False) -> float:
    """Level of a band over a piece: its mean, or with peak=True the loudest SIBILANCE_FRAME_S frame."""
    power = bandpass(piece, sr, *band) ** 2
    if peak:
        frame = max(1, int(SIBILANCE_FRAME_S * sr))
        count = len(power) // frame
        power = power[:count * frame].reshape(count, frame).mean(axis=1) if count else power
        return 10 * np.log10(float(power.max()) + 1e-12)
    return 10 * np.log10(float(np.mean(power)) + 1e-12)


def _tame_sibilants(audio: np.ndarray, sr: int, segments: list[_Segment], layout: list[dict], max_cut_db: float) -> np.ndarray:
    """Shelve down, above SIBILANCE_SHELF_HZ, every bright consonant whose 5-9 kHz level rises more than SIBILANCE_OVER_DB above
    the line's vowel body level (its loudest 10 ms against the median vowel), by the excess and at most max_cut_db. Works on the sibilant's own span with short
    fades, so vowels and the other consonants are untouched. A de-esser in the mixer cannot do this: the bundled one
    cuts the whole band all the time, and no mixer effect knows where the 's' sounds are."""
    if max_cut_db <= 0:
        return audio
    vowels = [_band_db(audio[int(item["vowel_start"] * sr):int(item["vowel_end"] * sr)], sr, VOWEL_BODY_BAND)
              for item in layout if int(item["vowel_end"] * sr) - int(item["vowel_start"] * sr) >= sr // 50]
    if not vowels:
        return audio
    reference = float(np.median(vowels))
    fade = int(SPLICE_FADE_S * sr)
    result = audio.copy()
    for segment in segments:
        if segment.kind != "consonant" or segment.phone is None or segment.phone.symbol[0] not in BRIGHT_CONSONANTS:
            continue
        a = max(0, int((segment.out_start - SIBILANCE_MARGIN_S) * sr))
        b = min(len(audio), int((segment.out_end + SIBILANCE_TAIL_S) * sr))
        if b - a < 2 * fade:
            continue
        excess = _band_db(audio[a:b], sr, SIBILANCE_BAND, peak=True) - reference - SIBILANCE_OVER_DB
        if excess <= 0:
            continue
        shelved = shelf(audio[a:b], sr, SIBILANCE_SHELF_HZ, -min(excess, max_cut_db), True)
        window = np.ones(b - a)
        window[:fade] = np.linspace(0.0, 1.0, fade)
        window[-fade:] = np.linspace(1.0, 0.0, fade)
        result[a:b] = audio[a:b] * (1 - window) + shelved * window
    return result


def _shape_phrases(audio: np.ndarray, sr: int, layout: list[dict]) -> np.ndarray:
    """Soft start for the line and a short fade wherever a held vowel ends into a rest without a closing consonant."""
    result = audio.copy()
    fade_in = int(PHRASE_FADE_IN_S * sr)
    result[:fade_in] *= np.linspace(0.0, 1.0, fade_in)
    for item in layout:
        open_ending = not item["legato"] and abs(item["end"] - item["vowel_end"]) < 1e-6
        if open_ending:
            end = min(len(result), int(item["end"] * sr))
            start = max(0, end - int(PHRASE_FADE_OUT_S * sr))
            result[start:end] *= np.linspace(1.0, 0.0, end - start) ** 1.5
            result[end:min(len(result), end + int(PHRASE_FADE_OUT_S * sr))] = 0.0
    return result


def _finish(audio: np.ndarray, sr: int) -> np.ndarray:
    """Remove rumble, convert to the project rate and set a consistent peak."""
    sos = signal.butter(2, HIGHPASS_HZ, btype="high", fs=sr, output="sos")
    cleaned = signal.sosfiltfilt(sos, audio)
    if sr != OUTPUT_SR:
        divisor = np.gcd(OUTPUT_SR, sr)
        cleaned = signal.resample_poly(cleaned, OUTPUT_SR // divisor, sr // divisor)
    peak = np.max(np.abs(cleaned))
    return cleaned * (TARGET_PEAK / peak) if peak > 0 else cleaned


def natural_pitch(unit: Unit, analysis=None) -> float:
    """Median speaking pitch of the voice as a MIDI note number: melodies near it sound most natural."""
    f0 = (analysis[0] if analysis is not None else world.quick_f0(unit.audio, unit.sr))
    voiced = f0[f0 > 0]
    return float(69 + 12 * np.log2(np.median(voiced) / 440.0)) if len(voiced) else 60.0
