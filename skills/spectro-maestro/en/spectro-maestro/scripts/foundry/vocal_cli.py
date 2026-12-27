# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Em Dash Smoker
# Part of Spectro Maestro. See LICENSE and THIRD-PARTY-NOTICES.md at the root of the skill.
"""Vocal commands: list voices, check sung lines by recognition and pictures, compare lyric candidates."""
from __future__ import annotations

import copy
import functools
import json
import os
import unicodedata

WEAK_SCORE = 0.85
LINE_TAIL_S = 0.35
ROUGH_PERIODICITY = 0.6         # a sung vowel less periodic than this is mostly breath or hiss
QUIET_DB = 8.0                  # a sung vowel this far under the line's typical vowel is swallowed
MIN_VOWEL_S = 0.06              # shorter vowels cannot be judged
PITCH_SEARCH = 0.08             # the vowel's pitch is looked for this far around the written note
OK, SUSPECT, UNMEASURED = "ok", "suspect", "unmeasured"    # every syllable of a checked line is exactly one of these
MEASURED = "noise and level of the vowel, crowding consonants, noise on m, n, l, r, w, j"    # what a syllable without a mark was tested for
ADVICE = {                      # printed once per track, for the marks that occur
    "ROUGH": "the vowel came out as noise or nearly silent. A smudge instead of stripes in the line's picture is a real fault: "
             "lengthen the note, choose a word with fewer consonants around the vowel, or change the voice",
    "CROWDED": "the consonants fill the note even at their shortest, so the vowel is short or the end of the word is cut. "
               "Lengthen that note within the line, or choose a word with fewer consonants there",
    "HISS": "noise sounds where an m, n, l, r, w or j should ring, so the word can turn into another one. The words can stay: compare "
            "readings of the line first (vocal-try --reading with another speed, say or phonemes) and take one that clears the mark "
            "and leaves the other syllables as they were",
    "ENDING": "the last vowel dies away in the reading and could not be repaired. Shorten the last note or change the voice",
}
SPEECH_VOICES = [
    ("kokoro", "af_heart", "female, clear diction; the default"),
    ("kokoro", "am_michael", "male, clear diction"),
    ("piper", "en_US-ljspeech-medium", "female, natural, soft consonants; dataset: public domain"),
    ("piper", "en_US-bryce-medium", "male, steady; dataset: public domain"),
    ("piper", "en_US-kristin-medium", "female, crisp, syllables tend to detach; dataset: public domain"),
    ("piper", "en_US-lessac-medium", "female, mature tone; dataset licensed for research purposes only, "
                                     "tell the user before choosing it"),
    ("piper", "en_US-libritts_r-medium", "multi-speaker set, darker and lo-fi; dataset: CC BY 4.0, credit required"),
]


def _vocal_tracks(project: dict, wanted: str | None) -> list:
    tracks = [t for t in project["tracks"] if t.get("kind") == "vocal" and (not wanted or t["name"] == wanted)]
    if not tracks:
        raise SystemExit("ERROR: no vocal track" + (f" named {wanted!r}" if wanted else "") + " in this song")
    return tracks


def _sung_language(track: dict) -> str:
    """The language the track was sung in, which the recogniser listens for: its lang, else the speech voice's own
    (a Kokoro or Piper voice without lang sings in its language), else a voicebank's default."""
    from . import diffsinger, speech, vocal
    config = vocal._config(track)
    if config.get("lang"):
        return config["lang"]
    if config["engine"] == "diffsinger":
        return diffsinger.DEFAULTS["lang"]
    return speech.backend_for(config["engine"], config["voice"]).lang     # the render loaded it unless the stem came from the cache


def _pronunciation(track: dict):
    """text -> the sounds the track's engine reads in it, without stress and word breaks. '' for a script a speech voice cannot
    read, whose sounds are unknown; a word a voicebank's dictionary lacks stands for itself."""
    from . import diffsinger, phonetics, speech, vocal
    config = vocal._config(track)

    def engine_reads(text: str) -> str:
        if config["engine"] == "diffsinger":
            return vocal._bank_ipa(diffsinger.voicebank(diffsinger._settings(track)["voice"]), {"text": text}, _sung_language(track))
        return speech.backend_for(config["engine"], config["voice"], config.get("lang")).phonemize(text)

    @functools.lru_cache(maxsize=None)
    def sounds(text: str) -> str:
        try:
            return "".join(c for c in engine_reads(text) if c not in phonetics.STRESS_MARKS and c not in phonetics.PAUSE) or text
        except vocal.VocalError:
            return text if config["engine"] == "diffsinger" else ""
    return sounds


def _pitch_error_cents(audio, notes: list, origin: float) -> float | None:
    """Median distance between the sung pitch and the written notes, away from note edges."""
    import numpy as np
    import pyworld
    from .dsp import SR
    f0, times = pyworld.harvest(audio.astype(np.float64), SR, f0_floor=60.0, f0_ceil=900.0, frame_period=5.0)
    times = times + origin
    errors = []
    for start, dur, midi, _tie in notes:
        inside = (times > start + 0.09) & (times < start + dur - 0.04) & (f0 > 0)
        if inside.any():
            errors += list(np.abs(1200 * np.log2(f0[inside] / (440.0 * 2 ** ((midi - 69) / 12)))))
    return round(float(np.median(errors)), 1) if errors else None


def _vowel_periodicity(piece, midi: float) -> float:
    """Median normalised autocorrelation at the note's pitch period (0 = noise, 1 = clean voice)."""
    import numpy as np
    from .dsp import SR
    period = SR / (440.0 * 2 ** ((midi - 69) / 12))
    frame, hop, values = int(0.03 * SR), int(0.01 * SR), []
    lags = range(int(period * (1 - PITCH_SEARCH)), int(period * (1 + PITCH_SEARCH)) + 2)
    for start in range(0, len(piece) - frame - lags[-1], hop):
        x = piece[start:start + frame]
        energy = float(np.sum(x * x))
        values.append(max(float(np.sum(x * piece[start + lag:start + lag + frame])) /
                          (np.sqrt(energy * float(np.sum(piece[start + lag:start + lag + frame] ** 2))) + 1e-12) for lag in lags))
    return float(np.median(values)) if values else 1.0


def rough_syllables(audio, line_start_s: float, notes: list, spans: list, labels: list) -> tuple:
    """Sung vowels that came out as noise or nearly silent: the faults a listener hears at once and a recogniser
    forgives. Returns ([{'index', 'syllable', 'problem', 'periodicity', 'level_db'}], indices of the vowels too short to judge)."""
    import numpy as np
    from .dsp import SR
    measured = []
    for index, (span, label) in enumerate(zip(spans, labels)):
        if not span or span[1] - span[0] < MIN_VOWEL_S:
            measured.append(None)
            continue
        a, b = int((line_start_s + span[0] + 0.01) * SR), int((line_start_s + span[1] - 0.01) * SR)
        piece = audio[max(a, 0):b].astype(np.float64)
        middle = 0.5 * (span[0] + span[1])
        midi = next((m for s, d, m, _ in notes if s <= middle < s + d), notes[-1][2])
        level = 10 * np.log10(float(np.mean(piece ** 2)) + 1e-12) if len(piece) else -120.0
        measured.append((index, label, _vowel_periodicity(piece, midi), level))
    levels = [m[3] for m in measured if m]
    typical = float(np.median(levels)) if levels else 0.0
    found = []
    for item in measured:
        if not item:
            continue
        index, label, periodic, level = item
        problem = "noise" if periodic < ROUGH_PERIODICITY else "quiet" if level < typical - QUIET_DB else None
        if problem:
            found.append({"index": index, "syllable": label, "problem": problem, "periodicity": round(periodic, 2),
                          "level_db": round(level - typical, 1)})
    return found, [index for index, item in enumerate(measured) if not item]


def judge_syllables(audio, start: float, notes: list, info: dict) -> dict:
    """What the check says about every syllable of a line: the rough ones, the ones its consonants crowd, the ones with
    noise on a sonorant, the ones it cannot measure, and how many syllables carry no mark, are suspect and are unmeasured.
    An engine that reports no syllable times leaves its whole line unmeasured."""
    from . import singing
    labels, spans = info.get("syllables", []), info.get("vowel_spans")
    if not spans:
        count = len(singing.note_groups(notes))
        return {"crowded": [], "hiss": [], "unmeasured": [], "counts": {OK: 0, SUSPECT: 0, UNMEASURED: count}}
    rough, short = rough_syllables(audio, start, notes, spans, labels)
    ending = info.get("ending") or {}
    evidence = {item["index"]: [f"ROUGH {item['problem']}"] for item in rough}
    for mark, marked in (("CROWDED", "crowded_syllables"), ("HISS", "hiss_syllables")):
        for index in info.get(marked, []):
            evidence.setdefault(index, []).append(mark)
    if ending.get("dies") and not ending.get("fixed"):
        evidence.setdefault(len(labels) - 1, []).append("ENDING")
    unmeasured = [index for index in short if index not in evidence]
    return {"rough": rough, "crowded": [labels[index] for index in info.get("crowded_syllables", [])],
            "hiss": [labels[index] for index in info.get("hiss_syllables", [])],
            "suspects": [{"index": index, "syllable": labels[index], "evidence": marks} for index, marks in sorted(evidence.items())],
            "unmeasured": [labels[index] for index in unmeasured],
            "counts": {OK: len(labels) - len(evidence) - len(unmeasured), SUSPECT: len(evidence), UNMEASURED: len(unmeasured)}}


def candidate_marks(judged: dict) -> str:
    """The marked syllables of one candidate, for the comparison line."""
    rough = ", ".join(f"/{item['syllable']}/ {item['problem']}" for item in judged.get("rough", []))
    crowded, hiss = (", ".join(f"/{name}/" for name in judged[mark]) for mark in ("crowded", "hiss"))
    return (f"  ROUGH: {rough}" if rough else "") + (f"  CROWDED: {crowded}" if crowded else "") + (f"  HISS: {hiss}" if hiss else "")


def misheard_words(rows: list) -> list:
    """The lyric words heard as other sounds, counted over every time their line is sung: [{'word', 'heard' (each different
    hearing), 'times', 'of', 'text', 'lines'}], the most frequent first. Neighbouring words that were always heard as one
    stay one entry. A hearing that comes back at every repeat is a fault of the line; a single one can be the recogniser's."""
    sung = {}
    for row in rows:
        sung.setdefault(row["text"].casefold(), []).append(row)
    found = []
    for repeats in sung.values():
        places = {}                                      # place in the line -> [word, {line number: (where the misheard stretch starts, what was heard)}]
        for row in repeats:
            for item in row["misheard"]:
                for offset, word in enumerate(item["word"].split()):
                    places.setdefault(item["at"] + offset, [word, {}])[1][row["line"]] = (item["at"], item["heard"])
        last = None
        for place, (word, hearings) in sorted(places.items()):
            if last and last["place"] == place - 1 and last["hearings"] == hearings:
                last.update(place=place, word=f"{last['word']} {word}")
                continue
            last = {"place": place, "word": word, "hearings": hearings, "of": len(repeats), "text": repeats[0]["text"]}
            found.append(last)
    found.sort(key=lambda item: (-len(item["hearings"]), min(item["hearings"])))
    return [{"word": item["word"], "heard": list(dict.fromkeys(heard for _at, heard in item["hearings"].values())), "times": len(item["hearings"]),
             "of": item["of"], "text": item["text"], "lines": sorted(item["hearings"])} for item in found]


def print_misheard(rows: list) -> None:
    words = misheard_words(rows)
    if not words:
        return
    print("  words heard as other sounds, whatever the match of their line (times heard so, of the times the line is sung):")
    for item in words:
        heard = " or ".join(repr(text) if text else "nothing" for text in item["heard"])
        print(f"    {item['times']} of {item['of']}  {item['word']!r} -> {heard}  in {item['text']!r} (line {', '.join(map(str, item['lines']))})")


def print_syllables(rows: list) -> None:
    """One table of the syllables to look at, those with several kinds of evidence first, then each remedy once and the
    syllables the check could not judge."""
    counts = {state: sum(row["counts"][state] for row in rows) for state in (OK, SUSPECT, UNMEASURED)}
    print(f"  syllables: {sum(counts.values())} in all, {counts[OK]} without a mark, {counts[SUSPECT]} to look at, {counts[UNMEASURED]} not measured "
          f"(measured: {MEASURED})")
    suspects = [(row, item) for row in rows for item in row.get("suspects", [])]
    suspects.sort(key=lambda pair: -len(pair[1]["evidence"]) - (pair[0]["score"] < WEAK_SCORE))      # a misheard line is evidence too
    for row, item in suspects:
        details = next((x for x in row["rough"] if x["index"] == item["index"]), None)
        numbers = f" (periodicity {details['periodicity']}, {details['level_db']:+.1f} dB)" if details else ""
        weak = f", line match {row['score']:.2f}" if row["score"] < WEAK_SCORE else ""
        print(f"    line {row['line']:2d}  /{item['syllable']}/  {', '.join(item['evidence'])}{numbers}{weak}  in {row['text']!r}")
    for mark, advice in ADVICE.items():
        if any(evidence.startswith(mark) for _row, item in suspects for evidence in item["evidence"]):
            print(f"  {mark}: {advice}")
    if counts[UNMEASURED]:
        named = ", ".join(f"line {row['line']} " + (" ".join(f"/{name}/" for name in row["unmeasured"]) or "(whole line: no syllable times)")
                          for row in rows if row["counts"][UNMEASURED])
        print(f"  not measured, vowels under {MIN_VOWEL_S:g} s or lines without syllable times (judge them by ear): {named}")


def check_track(project: dict, track: dict, build: str, out_dir: str, plots_for: str, model: str) -> list:
    from . import asr, export, mixer, plots, singing, vocal
    from .dsp import SR
    n = mixer.total_samples(project, 2.0)
    spb = 60.0 / project["meta"]["bpm"]
    lead_only = {**track, "layers": []}              # doubles and harmonies are sung at render time; the check needs the lead
    name, audio, _settings = vocal.render_vocal_track(project, lead_only, n, build)[0]
    name += track.get("report_suffix", "")           # a check of some sections keeps the whole song's files
    vocal_dir = os.path.join(out_dir, "vocals")
    export.write_audio(os.path.join(vocal_dir, f"{name}_dry.wav"), audio)
    with open(os.path.join(build, f"vocal_{name}.json"), encoding="utf-8") as handle:
        report = json.load(handle)
    language = (track.get("vocal") or {}).get("lang")
    model = asr.model_for(model, language)
    pronounce = _pronunciation(track)
    rows = []
    for index, (line, info) in enumerate(zip(track["lines"], report)):
        notes = [(o * spb, d * spb, m, t) for o, d, m, t in line["notes"]]
        start = line["start"] * spb
        pre = float(info.get("pre_roll_s", 0.1))
        a = max(0, int((start - pre - 0.03) * SR))
        b = min(len(audio), int((start + notes[-1][0] + notes[-1][1] + LINE_TAIL_S) * SR))
        if index + 1 < len(track["lines"]):             # stop before the next line's pick-up consonants
            following = track["lines"][index + 1]["start"] * spb - float(report[index + 1].get("pre_roll_s", 0.1)) - 0.03
            b = max(a + SR // 10, min(b, int(following * SR)))
        piece = audio[a:b]
        heard = asr.transcribe(piece, SR, model, asr.language_code(_sung_language(track)) if not model.endswith(".en") else None)
        row = {"line": index + 1, "section": line["section"], "text": line["text"], "heard": heard,
               "score": asr.similarity(line["text"], heard), "misheard": asr.misheard(line["text"], heard, pronounce),
               "pitch_error_cents": _pitch_error_cents(piece, notes, a / SR - start),
               "lag_ms": info.get("lag_ms"), "ending": info.get("ending"), "speed": info.get("speed"),
               "forced_voiced_frames": info.get("forced_voiced_frames"),
               "source_median_midi": info.get("source_median_midi"), "range": f"{info.get('lowest')}..{info.get('highest')}"}
        if info.get("cut_s"):
            row["cut_s"] = info["cut_s"]
        row.update(judge_syllables(audio, start, notes, info))
        rows.append(row)
        if plots_for == "all" or (plots_for == "weak" and (row["score"] < WEAK_SCORE or row.get("rough") or row["crowded"] or row["hiss"])) \
                or plots_for == str(index + 1):
            labels = [(group[0], text) for group, text in zip(singing.note_groups(notes), info.get("syllables", []))]
            row["picture"] = plots.vocal_line(piece, SR, os.path.join(vocal_dir, f"{name}_line{index + 1:02d}.png"),
                                              a / SR - start, notes, labels)
            export.write_audio(os.path.join(vocal_dir, f"{name}_line{index + 1:02d}.wav"), piece)
    return rows


def cmd_voices(args) -> int:
    from . import speech
    print("speech engines sung through the built-in converter (models download on first use):")
    for engine, voice, note in SPEECH_VOICES:
        print(f"  engine: {engine:7s} voice: {voice:26s} {note}")
    print("  any other Kokoro voice id or Piper voice id (or a path to a Piper .onnx file) also works;")
    print("  usage terms differ per voice: read the voice's model card and tell the user before the first render")
    print("singing voicebanks: engine: diffsinger, voice: <folder of a voicebank the user supplied>")
    print(f"models directory: {speech.models_dir()}")
    return 0


def cmd_vocal_check(args) -> int:
    from . import songfile, vocal
    project = songfile.load(args.song, args.sections)
    out_dir = args.output or os.path.splitext(args.song)[0].removesuffix(".project") + "_out"
    build = os.path.join(out_dir, "build")
    os.makedirs(build, exist_ok=True)
    everything = {}
    try:
        for track in _vocal_tracks(project, args.track):
            rows = check_track(project, track, build, out_dir, args.plots, args.asr_model)
            everything[track["name"]] = rows
            scores = [r["score"] for r in rows]
            print(f"== {track['name']}: {len(rows)} lines, mean match {sum(scores) / len(scores):.2f}, "
                  f"{sum(s < WEAK_SCORE for s in scores)} below {WEAK_SCORE}, "
                  f"{sum(bool(r.get('rough')) for r in rows)} with rough syllables, {sum(bool(r['crowded']) for r in rows)} with crowded ones, "
                  f"{sum(bool(r['hiss']) for r in rows)} with hiss ==")
            for r in rows:
                ending = r.get("ending") or {}
                mark = "weak" if r["score"] < WEAK_SCORE else "ok  "
                fixed = "ending resung" if ending.get("fixed") else ("ending dies" if ending.get("dies") else "")
                marks = ("  ROUGH" if r.get("rough") else "") + ("  CROWDED" if r["crowded"] else "") + ("  HISS" if r["hiss"] else "")
                cut = f"  CUT {r['cut_s']:g} s" if r.get("cut_s") else ""
                print(f"  {r['line']:2d} {mark} {r['score']:.2f}  pitch±{r['pitch_error_cents']}c  {r['text']!r} -> {r['heard']!r}  {fixed}{marks}{cut}")
            print_syllables(rows)
            print_misheard(rows)
            if any(r.get("cut_s") for r in rows):
                print(f"  CUT: the opening consonants fall before the song starts and are cut by that much; {vocal.CUT_REMEDY}")
            voices = [r["source_median_midi"] for r in rows if r["source_median_midi"]]
            if voices:
                from . import theory
                centre = sorted(voices)[len(voices) // 2]
                print(f"  voice speaks around {theory.midi_to_name(round(centre))}; lines span {rows[0]['range']} ...")
    except vocal.VocalError as error:
        print(f"ERROR: {error}")
        return 2
    with open(os.path.join(out_dir, f"vocal_check{songfile.sections_suffix(args.sections)}.json"), "w", encoding="utf-8") as handle:
        json.dump(everything, handle, ensure_ascii=False, indent=1)
    print(f"dry vocal stems, line clips and pictures: {os.path.join(out_dir, 'vocals')}")
    print("scores and marks point at lines to look at and listen to; they do not decide on their own")
    return 0


def _typed_reading(text: str) -> dict:
    """A --reading value, written and checked like the reading fields of a line in the song file: {speed: 1.0, say: "..."}."""
    import yaml
    from . import spec
    where = f"--reading {text}"
    try:
        entry = yaml.safe_load(text)
    except yaml.YAMLError as error:
        raise spec.SpecError(f"{where}: cannot be read ({error})") from error
    if not isinstance(entry, dict) or not entry:
        raise spec.SpecError(f"{where}: write it as in the song file, e.g. {{speed: 1.0, say: \"...\"}}")
    spec._check_keys(entry, set(spec.READING_KEYS), where)
    return spec.line_reading(entry, where)


def cmd_vocal_try(args) -> int:
    """Sing alternative wordings, or other readings of the same words, on the notes of one line and compare how well each comes through."""
    from . import asr, export, mixer, songfile, spec, vocal
    from .dsp import SR
    project = songfile.load(args.song)
    track = _vocal_tracks(project, args.track)[0]
    line = track["lines"][args.line - 1]
    language = (track.get("vocal") or {}).get("lang")
    model = asr.model_for(args.asr_model, language)
    out_dir = args.output or os.path.splitext(args.song)[0].removesuffix(".project") + "_out"
    build = os.path.join(out_dir, "build")
    os.makedirs(os.path.join(out_dir, "vocals"), exist_ok=True)
    length = line["notes"][-1][0] + line["notes"][-1][1]
    print(f"line {args.line}: {line['text']!r} on {len(line['notes'])} notes")
    # Typed wordings arrive as the terminal sends them; a decomposed one (NFD) lost its accents (schön sung as schon).
    wordings = [unicodedata.normalize("NFC", text) for text in args.text or []]
    try:
        readings = [_typed_reading(text) for text in args.reading or []]
    except spec.SpecError as error:
        print(f"ERROR: {error}")
        return 2
    without_reading = {key: value for key, value in line.items() if key not in spec.READING_KEYS}
    # The song's own line; a new wording, read as written at the line's own speed; the song's words in a new reading, which
    # holds the fields written in it and no others, as the line would in the song file.
    candidates = [(line, "")] + [({**without_reading, **({"speed": line["speed"]} if "speed" in line else {}), "text": text}, "") for text in wordings] \
        + [({**without_reading, **reading}, f" {reading}") for reading in readings]
    for number, (candidate, reading) in enumerate(candidates):
        text = candidate["text"]
        trial = copy.deepcopy(project)
        trial["meta"]["beats"] = length + 8
        trial_track = copy.deepcopy(track)
        trial_track["lines"] = [{**candidate, "start": 2.0}]
        trial_track["layers"] = []
        trial_track["calibration_lines"] = track["lines"]
        trial_track["report_suffix"] = f"_try_line{args.line}_{number}"    # the song's own report stays as the last check left it
        n = mixer.total_samples(trial, 1.0)
        try:
            name, audio, _ = vocal.render_vocal_track(trial, trial_track, n, build)[0]
        except vocal.VocalError as error:
            print(f"  {number}: {text!r}{reading}: {error}")
            continue
        heard = asr.transcribe(audio, SR, model, asr.language_code(_sung_language(track)) if not model.endswith(".en") else None)
        path = export.write_audio(os.path.join(out_dir, "vocals", f"try_line{args.line}_{number}.wav"), audio)
        with open(os.path.join(build, f"vocal_{name}{trial_track['report_suffix']}.json"), encoding="utf-8") as handle:
            info = json.load(handle)[0]
        spb = 60.0 / trial["meta"]["bpm"]
        judged = judge_syllables(audio, trial_track["lines"][0]["start"] * spb, vocal._line_seconds(line, spb), info)
        label = "current" if number == 0 else f"option {number}"
        print(f"  {label}: {asr.similarity(text, heard):.2f}  {text!r}{reading} -> {heard!r}{candidate_marks(judged)}  [{path}]")
    print("prefer the candidate that brings out the word you are after and leaves the other syllables as they were. Play the clips "
          "to the user and let them choose where candidates are close, and before replacing a line they wrote or approved")
    return 0


def cmd_diffsinger_inspect(args) -> int:
    from . import diffsinger
    print(json.dumps(diffsinger.inspect(args.path), ensure_ascii=False, indent=1))
    return 0


def register(sub) -> None:
    p = sub.add_parser("voices", help="list vocal engines and voices")
    p.set_defaults(run=cmd_voices)

    p = sub.add_parser("vocal-check", help="sing the vocal tracks dry and test every line by speech recognition")
    p.add_argument("song")
    p.add_argument("-o", "--output")
    p.add_argument("--track")
    p.add_argument("--sections", help="only these sections")
    p.add_argument("--plots", default="weak", help="weak (default), all, none, or a line number")
    p.add_argument("--asr-model", help="faster-whisper model (setting asr_model, default base.en); an English-only model switches to its multilingual twin when the track's lang is not English")
    p.add_argument("--models", help="directory holding voice models")
    p.set_defaults(run=cmd_vocal_check)

    p = sub.add_parser("vocal-try", help="compare alternative wordings, or readings of the same words, on the notes of one lyric line")
    p.add_argument("song")
    p.add_argument("--line", type=int, required=True, help="1-based line number within the vocal track")
    p.add_argument("--text", action="append", help="a candidate wording; repeat for several")
    p.add_argument("--reading", action="append", help="another reading of the line's own words, written as in the song file: "
                                                      "'{speed: 1.0, say: \"...\", phonemes: \"...\"}' with any of the three; repeat for several")
    p.add_argument("--track")
    p.add_argument("-o", "--output")
    p.add_argument("--asr-model", help="faster-whisper model (setting asr_model)")
    p.add_argument("--models", help="directory holding voice models")
    p.set_defaults(run=cmd_vocal_try)

    p = sub.add_parser("diffsinger-inspect", help="describe a DiffSinger voicebank folder the user supplied")
    p.add_argument("path")
    p.set_defaults(run=cmd_diffsinger_inspect)
