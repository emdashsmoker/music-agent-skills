# User sounds

Place the user's samples, SoundFonts and plug-ins in a song by the procedure below. Placement uses the toolkit's song script API and patch dictionaries.

## Confirm the purpose

Always work out the surrounding context before interpreting a user's sound or plug-in, then decide its purpose, position and edits.

- Conversation: check the wording of the request, earlier messages, the user's intent and so on.
- Song: check the genre and plan, the passages before and after the target section, the parts playing alongside and so on.
- Files: check the other files and the folder they came in, file names, accompanying documents and so on.

The same sound serves different purposes in different contexts. For example, a short low hit can be a kick, a tom, a transition effect and so on. When features of the file such as key, tempo or mood conflict with the context, include the difference in the question.

When the request names the purpose and the part, proceed at once. When it does not, look at the file first and ask about the assumed purpose in one go.

- Samples: check length, number of hits, pitch, tempo, channels, key and BPM written in the file name, and so on. When audio input is supported, also check the timbre by direct listening.
- SoundFonts: check the list of banks and presets, and so on.
- Plug-ins: check name, instrument or effect, parameters, default sound, and so on.

Put the findings, the assumed purpose and the summary of the usage terms into the question. Example: "The file you sent is a short hit centred on low frequencies. I take it as the main kick of the drop. Is that right, or did you have something else in mind?" For SoundFonts and plug-ins, ask for the preset file or preset name in the same question. When nobody can answer, proceed with the assumed purpose and write it in the delivery notes.

## Storage

Keep the original as it is and use a copy in the `samples/` folder beside the project. Edits such as trimming, pitch correction and tempo changes are applied to the copy as well. Read large files directly from the user's location by giving the absolute path.

`pack` puts only the files under `samples/` into the archive. Tell the user that files given by absolute path have to be handed over separately when the project moves.

## Placement

```python
from lmmskit import sounds, theory

def lmms_key(note_name):                        # basenote takes the LMMS number, 12 below MIDI
    return theory.note(note_name) - sounds.MIDI_MINUS_LMMS_KEY

def sampler(path, role, root="C4", **extra):    # path: relative to samples/ or absolute; root: original pitch of the file
    return {"plugin": "audiofileprocessor", "attrs": sounds.sample(path), "role": role, "basenote": lmms_key(root), **extra}

kick = song.add("kick", sampler("user/kick.wav", "kick", gate_s=0.45))                             # one-shot
kick.hits("drop", "x---x---x---x---", bars=8)

piano = song.add("piano", sampler("user/piano_A3.wav", "keys", root="A3", env={"release": 0.2}))   # pitched instrument
piano.seq("drop", "A3 _ C4 _ E4 _ _ _", bars=8)

loop = song.add("loop", sampler("user/loop.wav", "perc"), highpass=28)                             # two-bar loop
for bar in range(0, 8, 2):
    song.place_audio(loop, ("drop", bar), seconds=song.seconds(2))

lead = song.add_audio("lead_drop", "user/lead_drop.wav", role="lead")                              # recording
song.place_audio(lead, "drop", seconds=song.seconds(8))

flute = song.add("flute", {"plugin": "sf2player", "role": "lead",                                  # SoundFont
                           "attrs": {"src": "user/bank.sf2", "bank": 0, "patch": 73}})
flute.seq("drop", "A4 _ _ _ C5 _ _ _", bars=8)
```

LMMS stops a sample when its note ends. Give a sound that must be heard to its end a note at least as long as the file. One part plays one file.

- One-shots: write the file length in seconds as `gate_s`, and `hits` holds each note that long.
- Pitched instruments: settle the original pitch by measuring the frequency (C4 is 261.6 Hz, A4 is 440 Hz). Octave numbers in file names differ between makers. Give `basenote` the value converted by `lmms_key()`. A MIDI number put there as it is plays an octave low, and `lint` does not check for this difference. Split samples of several pitches into one part per register.
- Loops: repeat `place_audio` once per loop length. The `perc` role removes low end, so give a loop that contains a kick `highpass=28`. When the loop and the song differ in tempo, suggest options such as changing the song tempo, time-stretching the copy or rearranging it beat by beat, and take the user's choice.
- Recordings: make one file and one part per section. `add_audio` defaults to the `vocal` role, so set `role` as well. Align the start of the file with the first beat of the section and remove recording latency in the copy.
- SoundFonts: `bank` and `patch` are the bank and preset numbers counted from 0. Take the numbers from the file's preset list. Under heavy load on the computer, a SoundFont part can render silent. After every render, check this part in the stem and in the finished mix, and when it is silent, lower the load and render again. When steady repeatability is needed, record the part with an outside player (FluidSynth or similar) and place it as a recording.

Convert a format that does not play in LMMS to WAV or FLAC.

## Plug-ins

Say this before starting: "Plug-in support is not stable. Depending on the plug-in, the operating system and the environment, it may fail or sound different from the original."

1. Check whether the plug-in can run. Plug-in files are built separately for each operating system, so check that the file is for the current one. Choose the tool that loads the plug-in to suit the harness and the environment, and check its usage at run time.
2. Record a short note to test sound, pitch and the number of output channels.
3. When it makes sound, record the performance of the song. Write the part with a library patch first, export the MIDI with `export song.mmp --midi song.mid`, and play it through the plug-in. Recording the performance section by section is the default; record single notes only when the user wants that method. Include the tail of the last note in the recording and keep the highest peak below 0 dBFS.
4. Place the recording to replace the library patch part. Keep the MIDI exported earlier for delivery. A plug-in can sound different on every run, so keep the final recording as material of the song: the render stays repeatable.

Apply an effect plug-in to the stem of its part and replace the original part with the resulting file.

When recording is difficult, explain the reason (another operating system, required activation, silence and so on) and hand over the MIDI of the part. State the tempo and the section start positions, then place the file the user recorded in the DAW.

## Usage terms

1. Before first use, read the documents that came with the sound (license, readme, EULA and so on) and any terms page they point to.
2. Summarise in plain sentences the conditions on commercial use, credit, redistribution of the original and prohibited uses (building sample-based instruments and so on), and have the summary confirmed together with the question about the purpose, in one go. Skip this procedure for sounds the user made.
3. When no terms can be found, say so and ask how to proceed. Whether to proceed is the user's decision.
4. Put required credit into the delivery notes.

Add this notice to the summary: "The samples and plug-ins you provided are subject to their makers' terms of use. This summary is for reference and is not legal advice. The final check and the responsibility for use rest with you."

Tell the user before making a deliverable that contains the original sound (a `pack` archive, stems, a DAWproject with stems and so on). When the terms restrict separate distribution of the original, suggest the finished audio and MIDI first.

## Checks after rendering

Check with the stems per part in `out/stems/`, written by `produce`, and with `out/report.txt`.

- Pitch: compare the frequency in the stem with the note in the song.
- Silence: look at the waveform and peak of the stem.
- Start position: compare the time of the first sound with the placement.
- Part level: compare `part_levels` in the report with the other parts.

When something is off, check in turn `basenote`, the note length, silence at the start of the copy, and the role of the part.
