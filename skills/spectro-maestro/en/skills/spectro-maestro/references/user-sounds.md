# User sounds

## Confirm the purpose
- Always work out the surrounding context before interpreting a user's sound or plug-in, then decide its purpose, position and edits
    + Conversation : the wording of the request, earlier messages, the user's intent and so on
    + Song : genre and plan, the passages before and after the target section, the parts playing alongside and so on
    + Files : the other files and the folder they came in, file names, accompanying documents and so on
- The same sound serves different purposes in different contexts (example : a short low hit can be a kick, a tom, a transition effect and so on)
- When features of the file such as key, tempo or mood conflict with the context, include the difference in the question
- When the request names the purpose and the part, proceed at once
- When the purpose or the part is missing from the request, look at the file first and ask about the assumed purpose in one go
    + Samples : length, number of hits, pitch, tempo, channels, key and BPM written in the file name, and so on (when audio input is supported, also check the timbre by direct listening)
    + SoundFonts : the list of banks and presets, and so on
    + Plug-ins : name, instrument or effect, parameters, default sound, and so on
- Put the findings, the assumed purpose and the summary of the usage terms into one question
    + Example : "The file you sent is a short hit centred on low frequencies. I take it as the main kick of the drop. Is that right, or did you have something else in mind?"
    + For SoundFonts and plug-ins, ask for the preset file or preset name in the same question
- When nobody can answer, proceed with the assumed purpose and record it in the report

## Storage
- Keep the original as it is and use a copy in the `samples/` folder beside the song file
    + Edits such as trimming, pitch correction and tempo changes are applied to the copy as well
- Read large files directly from the user's location by writing the absolute path in the patch
    + Tell the user that these files have to be handed over separately when the project moves to another computer
- Relative paths count from the folder of the song file
    + The project JSON records where that folder is in `sample_base`
    + The JSON renders again after a move when the song file, `samples/` and the output folder move together
    + When only the JSON moved, change `sample_base` to match the new location

## Sample patches
```yaml
patches:
  user_kick: {engine: sample, samples: {C4: samples/kick.wav}}
  user_piano: {engine: sample, samples: {A2: samples/piano_A2.wav, A3: samples/piano_A3.wav}, play: note, release: 0.3}
  user_loop: {engine: sample, samples: {C4: samples/loop.wav}}
  user_lead: {engine: sample, samples: {C1: samples/lead_verse.wav, C2: samples/lead_chorus.wav}}
```

| Key | Content |
|---|---|
| `samples` | A map of note names to files; the name is the original pitch of the file (C4 is MIDI 60) |
| `play` | `full` plays the file to its end (default), `note` plays it for the length of the note |
| `release` | Fade after the end of the note with `play: note` (seconds), default 0.2 |
| `fx` | Effect chain belonging to the patch |

- The file with the name nearest to the played note is chosen, and its playback speed is adjusted by the difference in pitch
- Formats supported by libsndfile play directly (WAV, FLAC, OGG, MP3, AIFF and others); convert any other format to WAV or FLAC
- When the content of a file changes, its track is computed again

## Placement
- One-shots
    + Make one patch and one track per sound and give it the fitting role among kick, snare, hat and perc
    + Map the file to C4 (the default note of `hits` is C4, so it plays at its original pitch)
    + A patch name that contains a drum name such as kick, snare or hat_closed is written to MIDI as that percussion key
    + To hold a whole kit on one track, give each file its own note name and select it with the part's `note`
- Pitched instruments
    + Map the file to its original pitch, set `play: note` and play it with `line` or `grid`
    + Settle the original pitch by measuring the frequency (C4 is 261.6 Hz, A4 is 440 Hz; octave numbers in file names differ between makers)
    + Correct a file whose pitch lies between semitones in the copy
- Loops
    + Map the file to C4 and put an `X` on the first step of a `hits` pattern as long as the loop
    + Example for a two-bar loop : `{hits: "X...............|................"}`
    + To stop the loop at the end of a bar, use `play: note` with `{line: "C4:8", gate: 1}`
    + Drum roles are mono by default and the ones other than kick also lose their low end, so give a stereo loop that contains a kick `mix: {width: 1, hpf: 25}`
    + When the loop and the song differ in tempo, suggest options such as changing the song tempo, time-stretching the copy or rearranging it beat by beat, and take the user's choice
- Recordings
    + Split the recording into one file per section and map each to its own note name (the sound then also plays when only that section is rendered)
    + Example of a part for one section : `{hits: "X...............", note: C2, loop: false}`
    + Align the start of the file with the first beat of the section and remove recording latency in the copy
- Points to note on loop and recording tracks
    + A section's `transpose` shifts every part except `hits` in drum roles and also changes the playback speed of files, so set the opposite value in the part's `transpose` and use a recording of the transposed performance
    + `ending: hit` adds notes to tracks in the roles kick, bass, sub and pad, so when a loop or a recording has one of these roles, use `ending: fade` or a separate ending section
    + The range and harmony checks of `lint` look at the notes that trigger the files, so record the reason for those warnings in `notes`

## SoundFonts
- Record with an outside player (FluidSynth or similar), then place the file in the same way as a recording
    + Set the bank and preset number and play the part from the song's MIDI
    + Turn off the player's own reverb and chorus and shape the space with the track's `reverb` and `delay`

## Plug-ins
- Notice before starting : "Plug-in support is not stable. Depending on the plug-in, the operating system and the environment, it may fail or sound different from the original."
- Check whether the plug-in can run
    + Plug-in files are built separately for each operating system, so check that the file is for the current one
    + Choose the tool that loads the plug-in to suit the harness and the environment, and check its usage at run time
    + Record a short note to test sound, pitch and the number of output channels
- When it makes sound, record the performance of the song
    + Write the part with a built-in instrument first, export the MIDI and play it through the plug-in
    + Recording the performance section by section is the default; record single notes only when the user wants that method
    + Include the tail of the last note in the recording and keep the highest peak below 0 dBFS
    + Place the recording to replace the built-in instrument part, and keep the MIDI exported earlier for delivery
    + A plug-in can sound different on every run, so keep the final recording as material of the song (the render stays repeatable)
    + Apply an effect plug-in to the stem of its track and replace the original track with the resulting file
- When recording is difficult, switch to a recording from the user's DAW
    + Explain the reason (another operating system, required activation, silence and so on) and hand over the MIDI of the part
    + State the tempo and the section start positions, then place the file the user recorded in the DAW

## Usage terms
- Before first use, read the documents that came with the sound (license, readme, EULA and so on) and any terms page they point to
    + Summarise in plain sentences the conditions on commercial use, credit, redistribution of the original and prohibited uses (building sample-based instruments and so on)
    + Have the summary confirmed together with the question about the purpose, in one go
    + When no terms can be found, say so and ask how to proceed
    + Skip this procedure for sounds the user made
- Whether to proceed is the user's decision
- Notice to add to the summary : "The samples and plug-ins you provided are subject to their makers' terms of use. This summary is for reference and is not legal advice. The final check and the responsibility for use rest with you."
- Tell the user before making a deliverable that contains the original sound
    + This covers a project archive, the LMMS export, DAWproject, stems and so on
    + When the terms restrict separate distribution of the original, suggest the finished audio and MIDI first
- Put required credit into the report

## Checks after rendering
- Check with the track stems saved by `render --stems` and the render log
    + Pitch : compare the frequency in the stem with the note in the song
    + Silence : look for `silent, skipped` in the log and at the waveform of the stem
    + Start position : compare the time of the first sound with the placement
    + Part level : compare the LUFS of each track in the log and the review numbers with the other parts
- When something is off, check in turn the note names in the patch, silence at the start of the copy, and the track's role and `mix` settings
