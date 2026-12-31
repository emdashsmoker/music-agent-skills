# Visual review: checking sound with pictures

An agent reviews a song through figures, the way an engineer reads meters and a spectrum analyser. The figures make audible properties visible, and each one answers specific questions. Look at every figure `produce` or `check` writes before telling the user a song is finished. Opening the images is part of the job. The numbers in `report.txt` say that something is off, and the figures show where and why.

## Contents

- The review pass
- Figure 1: overview
- Figure 2: band balance
- Figure 3: arrangement
- Figure 4: stem spectra
- Close-ups on demand
- Reading spectrograms
- Direct listening
- When pictures and numbers disagree
- Showing figures to the user

## The review pass

After `produce`, in this order:

1. Read `report.txt` top to bottom. Note every `ERROR` and `WARN`, and read the tables under `master_summary`, `section_energy` and `part_levels`.
2. Open `fig_overview.png`. Does the energy curve match the plan? Is anything missing or constant where it should change?
3. Open `fig_balance.png`. Which bands sit outside their bars?
4. Open `fig_arrangement.png`. Does every part enter and leave where the script intended?
5. Open `fig_stems.png` when a band is off or two parts fight: who owns each region?
6. For each remaining suspicion, make a close-up (below) of the exact bars or the exact vocal line. For a vocal song, also make close-ups of the key words, the risky words and any other suspicious word (Vocal word close-ups, below).
7. When audio input is supported, do the direct listening (below).
8. Decide: fix and run again, or accept and explain. Write down what was seen and what was changed.

State in the report to the user which figures were examined and what they showed. "The overview shows the kick stripe disappearing in both breakdowns as planned and the full spectrum returning at bar 177" is a review. "Looks good" is not.

## Figure 1: overview

`fig_overview.png`: on top the loudness curve over time (short-term LUFS) with section names, below it a spectrogram of the whole song (time left to right, pitch from low to high, darker means more energy).

What a healthy electronic track shows:

- The loudness curve steps with the sections: lower in intros and breakdowns, highest in drops, chorus and climax. A flat line from start to end means the limiter is flattening everything, or the arrangement has no contrast.
- A dark stripe at the bottom (about 40 to 100 Hz) wherever kick and bass play, and a gap in that stripe where the plan takes out both kick and bass.
- Fine vertical lines through the whole height: drum hits. They are absent where the plan takes out the drums.
- Rising diagonal smears before drops: risers and filter sweeps opening.
- Horizontal lines in the middle: held notes of pads, leads and vocals. They should change with the chords.
- Energy up to 10 kHz and beyond in full sections. A song that goes pale above 5 kHz everywhere is dull. A solid dark block from 2 to 8 kHz is harsh.

What to catch:

- A section that looks the same as its neighbours although the plan says it differs: a part is probably missing (wrong position, silent patch).
- The stripe of a part the plan takes out continuing through that stretch: the part was not removed. Stripes of drums and bass the plan keeps are normal.
- White columns (silence) in the middle of the song that the plan does not intend.
- The end cut off while lines are still dark: raise `tail_bars`.
- A loudness dip of several dB in a section meant to be the peak.

## Figure 2: band balance

`fig_balance.png`: six bands from sub to air. A bar marks the usual range for the genre, a dot marks the measured level, and the dot turns orange outside the bar.

- Dot right of the bar: too much energy in that band. Dot left: too little.
- Read the pattern across all six dots. Sub and bass high with mid low means the track is all kick and bass and the music is too quiet. Low-mid high means mud. High-mid and air both high means harsh and hissy.
- The fixes are in `mixing.md`. Prefer changing part levels and arrangement over EQ.

## Figure 3: arrangement

`fig_arrangement.png`: one row per part, a block for every bar in which it plays, section lines on top.

- Check it against the plan: entries, exits and breakdowns should be where the script put them. An empty row is a part that never plays.
- Look for the staircase in intros and outros (parts entering and leaving one by one), the hole where the plan takes parts out, and the full wall in the climax.
- Long unbroken rows for every part from start to end mean the arrangement never changes.

## Figure 4: stem spectra

`fig_stems.png`: the average spectrum of every part on one plot, kick and vocal highlighted, each curve labelled at its peak.

- Each part should have a region where it is the highest curve. Two curves at the same height over the same region mask each other. Choose the owner and lower, filter or move the other.
- The kick should be the top curve around 50 to 80 Hz. A sub or bass curve lying on top of it there explains a weak kick.
- The lead vocal should clear the other curves between about 1 and 5 kHz.
- A curve with strong content far outside its role (a pad with energy at 60 Hz, a bass reaching 8 kHz) needs a high-pass or low-pass.

## Close-ups on demand

Call these from Python when the standard figures raise a question. All are in `lmmskit.visual`.

| Question | Call |
|---|---|
| What happens in these bars? | `spectrogram(wav, out, start=seconds, end=seconds, marks=[(seconds, "label")])` |
| Did my change do what I wanted? | `compare_spectrograms([("before", a.wav), ("after", b.wav)], out, start, end)` |
| Is this vocal line voiced to the end? | `compare_spectrograms` on the dry vocal lines, `fmax=5000` |
| Is this vocal line really sung (harmonics in every vowel, pitch on the notes, syllables in place)? | `vocal_line(piece, rate, out, origin=seconds of the first sample, notes=lines.melody_in_seconds(melody, bpm, first_note_s), labels=[(seconds, "syllable")])`. `produce` draws it for weak lines and lines with a suspect syllable as `out/vocals/<part>_lineNN.png` |
| Is this word sung clearly (level against the neighbouring syllables, length of consonants and vowels, breaks in the sound and so on)? | `spectrogram(stem, out, start=seconds, end=seconds, marks=[(seconds, "syllable")])` on the dry vocal stem. Vocal word close-ups, below, covers which words to pick and how to read them |
| Which notes are outside the key? | `piano_roll(project, out, start_bar, bars, tracks=[...], scale_pitch_classes=set(theory.scale_pitch_classes(key)))` |
| How do these sounds differ? | `lmms_tool.py sounds a b c --out folder` writes `sounds.png`, one small spectrogram per sound |
| What does this automation or ducking curve look like? | `curves({"name": (times, values)}, out, ylabel)` |

Seconds from bars: `song.seconds(bar)`, or bars × 4 × 60 ÷ BPM in 4/4.

Render only the part in question when the mix hides it: the stems from the last `produce` are in `out/stems/`, one WAV per part.

`vocal_line` has two panels. The top is a spectrogram to 6 kHz with an orange mark at every syllable. The bottom lays the sung pitch (dark line) over the written notes (pale bars).

- The marks should line up with where the sound starts, and horizontal stripes should run through every vowel to its end. A smudge in place of stripes is a whispered or noisy vowel.
- The pitch line should sit on the bars. A line running parallel to a bar nearly a semitone away is a pitch error.
- Short spikes at the note edges are consonants and the move between notes. Ignore them.
- A line that breaks in the middle of a vowel shows a voice that went unvoiced there.

### Vocal word close-ups

The line figure shows the harmonics and the pitch of a whole line. Check the level of a word, the length of its consonants and vowels, breaks in the sound and similar details in a close-up of the waveform and spectrogram of that word.

- Key words: pick the title phrase, the hook and the first line of the chorus, repeated lines, the last line of the song, the long note at the climax and the words whose loss changes the meaning of the line (imperative verbs, negations, quantities, possessives and the like), whatever their recognition score or marks. Check repeated lines first, because one fault there is heard at every repeat.
- Risky words: pick words on the evidence of recognised text that differs from the lyric, `ROUGH`, `crowded` and `HISS` marks, lyric warnings from `lint`, words that are easily lost (a short ɪ with a nasal anywhere in the line, oo or a weak -ing at the end of a line and the like) and similar signs.
- Words to check for stress: pick syllables with an intended emphasis, stressed syllables that are far too loud, stressed syllables quieter than their neighbours (ee vowels and the like), function words louder than the stressed syllable and similar cases. Compare the level of the syllables within a line and start from the largest differences. The `quiet` of `ROUGH` marks only syllables that are barely audible, and no mark shows a syllable that is too loud.
- Other suspicious words: pick any word that seems wrong in the line figure, the numbers, its place in the melody, a listening comment from the user or anywhere else, whether or not the criteria above name it.
- Audio: use the dry vocal stem in `samples/<project>/`. In the mix the backing can mask the consonants.
- Times: read `start_s` and `end_s` under `syllables` for each line in `out/vocals.json`. Before `produce`, `<name>.vocals.json` next to the project holds the same values.
- After changing the song, run the check again and draw the close-up from the audio and the syllable times of that same run.
- Backing: for a key word, set the backing stems of the same range from `out/stems/` beside it and check whether its first sound coincides with a drum hit.
- Range: include the syllables before and after the word as the reference for level and length. `start_s` is where the vowel starts, so start the range before the first consonant of the word.
- Reading the waveform: check the level against the neighbouring syllables, the order of level between stressed and weak syllables, the duration of the vowel, sudden breaks and similar signs. The amplitude axis has a fixed range, so compare small level differences by the RMS of each syllable. Use the same numbers in an environment that cannot show pictures.
- Reading the spectrogram: check the length and strength of the consonants, the closure and burst of plosives, the boundary between consonant and vowel and similar signs.
- Reading a key word: it is normal when the vowel reaches the level of the neighbouring syllables at the start of its note, voiced consonants show harmonic stripes, and the short sounds at the syllable boundaries are quieter than the vowels. When one of these does not hold, treat the word as a suspected fault.
- Follow-up: compare each word with a suspected fault against candidates through the word-choice procedure in `vocals.md`, and record it in the delivery note as a line to check by ear. The user's ear gives the final verdict.

## Reading spectrograms

- Horizontal stripes stacked at even spacing are a pitched, voiced sound: a sung vowel, a synth note. The lowest stripe is the pitch. Wavy stripes are vibrato.
- A grey cloud without stripes is noise: a whisper, a hi-hat, a riser, hiss. A sung line whose last note turns from stripes into cloud has lost its voice there.
- Sharp vertical lines are transients: drum hits, consonants like t and k.
- Stripes that bend upward or downward are pitch slides: a 303 slide, a vocal scoop, a pitch-dropping kick (a short downward hook at the bottom).
- A regular dimming of everything except the kick, once per beat, is sidechain pumping.
- Repeating fading copies to the right of a sound are delay echoes. A slowly fading haze is reverb.

## Direct listening

Direct listening is a check through the audio input of the model doing the work, and its result is supporting evidence. Whether it is supported follows from the listening test in `SKILL.md`; when there is no result yet, do the test first. When audio input is supported, do the listening below after the numbers and figures without skipping it. When it is unsupported or the audio cannot be passed, complete the review from the numbers and figures alone.

Order of listening:

1. Full listen: hear the first finished render and the final render once each from start to finish, and sort what was heard by the viewpoints below.
2. Close listen: hear, as short clips, the suspicious stretches found in the numbers, the figures and the full listen, the key words of the vocal, the stretches that were fixed and the like. Short clips make quiet sounds and exact times easier to read.

Viewpoints of the full listen:

- Plan: check whether it fits the agreed mood and the conventions of the genre. Compare drums, bass, timbre, development and the like as described under Checking the genre's conventions in `genres.md`.
- Arrangement: check how well the hook sticks, tedium of repetition, contrast and changes between sections, effect of the peak and the like.
- Sound: check balance, masking, noise, sense of space, unexpected sounds and the like.
- Singing (vocal songs): check clarity of the words, pronunciation, places to breathe, whether the expression matches the lyrics and the like.

For each viewpoint judge the time in the song, what was heard and the action, and judge it free of faults when none was found.

Method:

- Fit the format, length, size and the like of the audio to the limits of the environment. Where audio passed earlier also counts, go by the running total. When a limit is exceeded, split the whole song into consecutive stretches and listen to them in order.
- Listen to the vocal both as the dry stem and in the mix.
- When comparing candidates, or before and after a fix, use clips of the same stretch matched in loudness.
- Judge what was heard and its time in the song first, then compare it with the script, the numbers, the figures and the like. A judgement made before the comparison separates what was heard from what was already known.

Using the results:

- For pitch, level, timing, left-right position and the like, the numbers and figures take precedence. A model's listening can be less accurate on these, and some models merge stereo to mono.
- Confirm faults in sound and singing with the numbers and figures of the same stretch before fixing them. Put unconfirmed ones on the user's listening list.
- Compare opinions on plan and arrangement with the genre's conventions and the script, and apply them within the agreed plan. Propose changes beyond the plan to the user.
- State in the delivery note the files and stretches listened to, what was heard and how it compared.

## When pictures and numbers disagree

Trust neither blindly. A band can measure in range while the overview shows it comes entirely from one harsh section. A recognition score can be high while the spectrogram shows a whispered ending. Look closer with a close-up, and when it stays unclear, describe both observations to the user and let them listen.

## Showing figures to the user

Send the overview figure with the finished song. It lets a non-engineer see the shape of the track at a glance. Add a close-up only when it explains a decision or a question for the user (a before and after, a line that needs their ear).
