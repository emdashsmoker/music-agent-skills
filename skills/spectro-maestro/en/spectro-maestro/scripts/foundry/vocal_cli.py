# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Em Dash Smoker
# Part of Spectro Maestro. See LICENSE and THIRD-PARTY-NOTICES.md at the root of the skill.
"""Vocal commands: list voices, check sung lines by recognition and pictures, compare lyric candidates."""
from __future__ import annotations

import copy
import json
import os
import unicodedata

WEAK_SCORE = 0.85
LINE_TAIL_S = 0.35
ROUGH_PERIODICITY = 0.6         # a sung vowel less periodic than this is mostly breath or hiss
QUIET_DB = 8.0                  # a sung vowel this far under the line's typical vowel is swallowed
MIN_VOWEL_S = 0.06              # shorter vowels cannot be judged
MARK_ADVICE = {
    "ROUGH": "the vowel came out as noise or nearly silent: look at the line's picture and clip; if the vowel shows a smudge "
             "instead of stripes, lengthen its note, choose a word with fewer consonants around it, or try another voice",
    "CRAMPED": "the consonants around the vowel need more than their share of the note even at their shortest, so the vowel "
               "is cut short: give the syllable a longer note, put a short rest before the next word, or choose a word with "
               "fewer consonants there",
}
PITCH_SEARCH = 0.08             # the vowel's pitch is looked for this far around the written note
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
    forgives. Returns (found, unmeasured): found is [{'index', 'syllable', 'problem', 'periodicity', 'level_db'}] and
    unmeasured lists the syllables (by index) whose vowel is too short to judge."""
    import numpy as np
    from .dsp import SR
    measured, unmeasured = [], []
    for index, (span, label) in enumerate(zip(spans, labels)):
        if not span or span[1] - span[0] < MIN_VOWEL_S:
            unmeasured.append(index)
            continue
        a, b = int((line_start_s + span[0] + 0.01) * SR), int((line_start_s + span[1] - 0.01) * SR)
        piece = audio[max(a, 0):b].astype(np.float64)
        middle = 0.5 * (span[0] + span[1])
        midi = next((m for s, d, m, _ in notes if s <= middle < s + d), notes[-1][2])
        level = 10 * np.log10(float(np.mean(piece ** 2)) + 1e-12) if len(piece) else -120.0
        measured.append((index, label, _vowel_periodicity(piece, midi), level))
    typical = float(np.median([m[3] for m in measured])) if measured else 0.0
    found = []
    for index, label, periodic, level in measured:
        problem = "noise" if periodic < ROUGH_PERIODICITY else "quiet" if level < typical - QUIET_DB else None
        if problem:
            found.append({"index": index, "syllable": label, "problem": problem, "periodicity": round(periodic, 2),
                          "level_db": round(level - typical, 1)})
    return found, unmeasured


def syllable_marks(audio, line_start_s: float, notes: list, info: dict) -> dict:
    """What the check says about every syllable of one sung line, from its report entry: the rough ones, the cramped
    ones (singing.layout), the ones it could not measure, and a tally in which every syllable counts once.
    A line of an engine that reports no syllable times is unmeasured as a whole."""
    labels = info.get("syllables", [])
    marks = {"syllables": len(labels)}
    if info.get("vowel_spans"):
        marks["rough"], skipped = rough_syllables(audio, line_start_s, notes, info["vowel_spans"], labels)
        marks["cramped"] = [{"index": k, "syllable": labels[k]} for k in info.get("cramped", [])]
        suspect = {item["index"] for item in marks["rough"] + marks["cramped"]}
        marks["unmeasured"] = [{"index": k, "syllable": labels[k]} for k in skipped if k not in suspect]
    else:
        suspect, marks["unmeasured"] = set(), [{"index": k, "syllable": label} for k, label in enumerate(labels)]
    marks["tally"] = {"ok": len(labels) - len(suspect) - len(marks["unmeasured"]), "suspect": len(suspect),
                      "unmeasured": len(marks["unmeasured"])}
    return marks


def _mark_text(row: dict) -> str:
    """The marks of one line as they follow its score: ROUGH and CRAMPED syllables."""
    rough = "  ROUGH: " + ", ".join(f"/{x['syllable']}/ {x['problem']}" for x in row["rough"]) if row.get("rough") else ""
    cramped = "  CRAMPED: " + ", ".join(f"/{x['syllable']}/" for x in row["cramped"]) if row.get("cramped") else ""
    return rough + cramped


def _print_syllable_summary(rows: list) -> None:
    """One tally and one table for a track: every syllable is ok, suspect or not measured; suspect syllables that carry
    more than one mark come first, and each mark's advice is printed once."""
    tally = {key: sum(r["tally"][key] for r in rows) for key in ("ok", "suspect", "unmeasured")}
    print(f"  syllables: {sum(r['syllables'] for r in rows)} = {tally['ok']} ok + {tally['suspect']} suspect + "
          f"{tally['unmeasured']} not measured")
    table = {}
    for r in rows:
        for x in r.get("cramped", []):
            table.setdefault((r["line"], x["index"], x["syllable"]), []).append("CRAMPED")
        for x in r.get("rough", []):
            table.setdefault((r["line"], x["index"], x["syllable"]), []).append(
                f"ROUGH {x['problem']} (periodicity {x['periodicity']}, {x['level_db']:+g} dB)")
    if table:
        print("  suspect syllables, those with more than one mark first:")
        for (line, _index, syllable), found in sorted(table.items(), key=lambda item: (-len(item[1]), item[0])):
            print(f"    line {line:2d} /{syllable}/  {', '.join(found)}")
        for mark, advice in MARK_ADVICE.items():
            if any(text.startswith(mark) for found in table.values() for text in found):
                print(f"  {mark}: {advice}")
    skipped = [f"line {r['line']} /{x['syllable']}/" for r in rows for x in r.get("unmeasured", [])]
    if skipped:
        print("  not measured (a vowel too short to judge, or an engine without syllable times): " + ", ".join(skipped))


def check_track(project: dict, track: dict, build: str, out_dir: str, plots_for: str, model: str, tag: str = "") -> list:
    """`tag` (songfile.section_tag) names the files of a check limited to some sections, so the whole song's stay."""
    from . import asr, export, mixer, plots, singing, vocal
    from .dsp import SR
    n = mixer.total_samples(project, 2.0)
    spb = 60.0 / project["meta"]["bpm"]
    # doubles and harmonies are sung at render time; the check needs the lead
    lead_only = {**track, "layers": [], "report_suffix": tag}
    name, audio, _settings = vocal.render_vocal_track(project, lead_only, n, build)[0]
    vocal_dir = os.path.join(out_dir, "vocals")
    export.write_audio(os.path.join(vocal_dir, f"{name}_dry{tag}.wav"), audio)
    with open(os.path.join(build, f"vocal_{name}{tag}.json"), encoding="utf-8") as handle:
        report = json.load(handle)
    language = (track.get("vocal") or {}).get("lang")
    model = asr.model_for(model, language)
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
               "score": asr.similarity(line["text"], heard),
               "pitch_error_cents": _pitch_error_cents(piece, notes, a / SR - start),
               "lag_ms": info.get("lag_ms"), "ending": info.get("ending"), "speed": info.get("speed"),
               "forced_voiced_frames": info.get("forced_voiced_frames"),
               "source_median_midi": info.get("source_median_midi"), "range": f"{info.get('lowest')}..{info.get('highest')}"}
        if info.get("cut_s"):
            row["cut_s"] = info["cut_s"]
        row.update(syllable_marks(audio, start, notes, info))
        rows.append(row)
        if plots_for == "all" or (plots_for == "weak" and (row["score"] < WEAK_SCORE or row.get("rough") or row.get("cramped"))) \
                or plots_for == str(index + 1):
            labels = [(group[0], text) for group, text in zip(singing.note_groups(notes), info.get("syllables", []))]
            row["picture"] = plots.vocal_line(piece, SR, os.path.join(vocal_dir, f"{name}{tag}_line{index + 1:02d}.png"),
                                              a / SR - start, notes, labels)
            export.write_audio(os.path.join(vocal_dir, f"{name}{tag}_line{index + 1:02d}.wav"), piece)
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
    tag = songfile.section_tag(args.sections)
    out_dir = args.output or os.path.splitext(args.song)[0].removesuffix(".project") + "_out"
    build = os.path.join(out_dir, "build")
    os.makedirs(build, exist_ok=True)
    everything = {}
    try:
        for track in _vocal_tracks(project, args.track):
            rows = check_track(project, track, build, out_dir, args.plots, args.asr_model, tag)
            everything[track["name"]] = rows
            scores = [r["score"] for r in rows]
            role = "" if track.get("role", "vocal") == "vocal" else f" ({track['role']} part)"
            print(f"== {track['name']}{role}: {len(rows)} lines, mean match {sum(scores) / len(scores):.2f}, "
                  f"{sum(s < WEAK_SCORE for s in scores)} below {WEAK_SCORE}, "
                  f"{sum(bool(r.get('rough')) for r in rows)} with rough syllables, "
                  f"{sum(bool(r.get('cramped')) for r in rows)} with cramped syllables ==")
            for r in rows:
                ending = r.get("ending") or {}
                mark = "weak" if r["score"] < WEAK_SCORE else "ok  "
                fixed = "ending resung" if ending.get("fixed") else ("ending dies" if ending.get("dies") else "")
                cut = "  CUT: " + vocal.CUT_ADVICE.format(cut=r["cut_s"]) if r.get("cut_s") else ""
                print(f"  {r['line']:2d} {mark} {r['score']:.2f}  pitch±{r['pitch_error_cents']}c  {r['text']!r} -> {r['heard']!r}  {fixed}{_mark_text(r)}{cut}")
            _print_syllable_summary(rows)
            voices = [r["source_median_midi"] for r in rows if r["source_median_midi"]]
            if voices:
                from . import theory
                centre = sorted(voices)[len(voices) // 2]
                print(f"  voice speaks around {theory.midi_to_name(round(centre))}; lines span {rows[0]['range']} ...")
    except vocal.VocalError as error:
        print(f"ERROR: {error}")
        return 2
    with open(os.path.join(out_dir, f"vocal_check{tag}.json"), "w", encoding="utf-8") as handle:
        json.dump(everything, handle, ensure_ascii=False, indent=1)
    print(f"dry vocal stems, line clips and pictures: {os.path.join(out_dir, 'vocals')}")
    if tag:
        print(f"this check covers only some sections: its files carry {tag!r} in their names and the whole song's are untouched")
    print("scores, ROUGH and CRAMPED marks point at lines to look at and listen to; they do not decide on their own")
    return 0


def cmd_vocal_try(args) -> int:
    """Sing alternative wordings on the notes of one line and compare how well each is recognised."""
    from . import asr, export, mixer, songfile, vocal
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
    spb = 60.0 / project["meta"]["bpm"]
    trial_start = 2.0
    print(f"line {args.line}: {line['text']!r} on {len(line['notes'])} notes")
    # Typed wordings arrive as the terminal sends them; a decomposed one (NFD) lost its accents (schön sung as schon).
    wordings = [unicodedata.normalize("NFC", text) for text in args.text or []]
    for number, text in enumerate([line["text"]] + wordings):
        trial = copy.deepcopy(project)
        trial["meta"]["beats"] = length + 8
        trial_track = copy.deepcopy(track)
        trial_track["lines"] = [{**line, "text": text, "start": trial_start}]
        if number:                                       # another wording: the line's own phonemes and `say` do not fit it
            trial_track["lines"][0].pop("phonemes", None)
            trial_track["lines"][0].pop("say", None)
        trial_track["layers"] = []
        trial_track["calibration_lines"] = track["lines"]
        trial_track["report_suffix"] = f"_try_line{args.line}_{number}"    # the song's own report stays as the last check left it
        n = mixer.total_samples(trial, 1.0)
        try:
            _name, audio, _ = vocal.render_vocal_track(trial, trial_track, n, build)[0]
        except vocal.VocalError as error:
            print(f"  {number}: {text!r}: {error}")
            continue
        heard = asr.transcribe(audio, SR, model, asr.language_code(_sung_language(track)) if not model.endswith(".en") else None)
        path = export.write_audio(os.path.join(out_dir, "vocals", f"try_line{args.line}_{number}.wav"), audio)
        with open(os.path.join(build, f"vocal_{trial_track['name']}{trial_track['report_suffix']}.json"), encoding="utf-8") as handle:
            info = json.load(handle)[0]
        notes = [(o * spb, d * spb, m, t) for o, d, m, t in line["notes"]]
        marks = syllable_marks(audio, trial_start * spb, notes, info)
        label = "current" if number == 0 else f"option {number}"
        print(f"  {label}: {asr.similarity(text, heard):.2f}  {text!r} -> {heard!r}{_mark_text(marks) or '  no marked syllable'}  [{path}]")
    print("prefer a wording that clears the word in question and leaves the marks of the other syllables as they were; "
          "between close ones the user chooses by ear")
    print("play the clips to the user before replacing a line they wrote or approved")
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

    p = sub.add_parser("vocal-try", help="compare alternative wordings on the notes of one lyric line")
    p.add_argument("song")
    p.add_argument("--line", type=int, required=True, help="1-based line number within the vocal track")
    p.add_argument("--text", action="append", help="a candidate wording; repeat for several")
    p.add_argument("--track")
    p.add_argument("-o", "--output")
    p.add_argument("--asr-model", help="faster-whisper model (setting asr_model)")
    p.add_argument("--models", help="directory holding voice models")
    p.set_defaults(run=cmd_vocal_try)

    p = sub.add_parser("diffsinger-inspect", help="describe a DiffSinger voicebank folder the user supplied")
    p.add_argument("path")
    p.set_defaults(run=cmd_diffsinger_inspect)
