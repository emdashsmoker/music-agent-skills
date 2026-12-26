# Making vocals

## Principles of judgement
- The lyric rules in this file and the `lint` warnings are starting points for choosing candidates
    + The final judgement is made on the sung result
    + Some rules may rest on thin evidence, so when a result looks wrong, observation comes before the rule
- The speech recognition match score is a detector
    + Its job is to pick out the lines to check first
    + Whether a line finally passes is decided by a person listening
- Lyrics and melodies the user wrote or approved are not changed because of a warning alone
    + When a weak line is found, present solo vocal clips of the original and of the candidates together
    + Leave the choice to the user
- The figures in this file are reference values measured in one particular environment
    + When the engine version, the voice or the tempo changes, measure again with `vocal-check`

## Choosing an engine

| Engine | Method | Strengths | Weaknesses |
|---|---|---|---|
| `kokoro` | A speech voice converted to singing | Light to install, clear diction, the same result every time | Timbre stays close to reading aloud, 24 kHz sample rate |
| `piper` | A speech voice converted to singing | Wide choice of voices and languages | Quality varies a lot between voices, 22 kHz sample rate for most voices |
| `diffsinger` | A dedicated singing voicebank | The most natural singing, 44.1 kHz sample rate | The user has to supply the voicebank, rendering is slow |

- See the list of voices with the `voices` command
    + Default female voice : `kokoro` / `af_heart`
    + Default male voice : `kokoro` / `am_michael`
    + Piper voices have different usage terms per dataset, so check the model card of a voice before choosing it and tell the user
- For other languages, name a Kokoro or Piper voice of that language; it sings through the same conversion path
    + Set `lang` in the track's `vocal` settings to the lyrics' language code (ko, ja, zh, ru ...)
    + The voice reads the text with that pronunciation, and `vocal-check` listens for that language
    + A Kokoro voice of that language keeps its own variant (for example, `pt` with the Brazilian voice pf_dora reads Brazilian Portuguese)
    + `lint` reports a line with characters the voice cannot read as `lyrics.unreadable`, naming the words, so write them in a script the voice reads or choose another voice that reads them
    + A Piper Japanese voice needs the `pyopenjtalk` package
- Recognition model for other languages
    + When the track's `lang` is not English, `vocal-check` and `vocal-try` switch the English-only recognition model to the multilingual one of the same size (base.en becomes base)
    + Pass `--asr-model small` for a larger one, or set `asr_model` so every check uses it
    + Measured on a 4-core CPU checking one 5-second line: base 402 MB of memory and 5.7 s, small 869 MB and 8.7 s, medium 2.1 GB and 23 s
    + The first use downloads 142 MB, 464 MB and 1.5 GB
- Outside English, syllables are counted by the melody's notes
    + Give one note per syllable as the language counts them
    + When the pronunciation has more vowels than notes, vowels that meet inside a word are joined into one syllable, and `lint` reports the join as `lyrics.folded_syllable`
    + If a join is wrong, or `lyrics.syllables` reports missing syllables, give the line its `phonemes`
    + In those `phonemes`, a syllable carried by a consonant with no vowel (Serbo-Croatian srce) takes a short vowel ə before that consonant
- Some `lint` rules judge by English
    + The weak function-word warnings (codes starting with `lyrics.weak_`) and `lyrics.unstable_word` use English word lists and English diphthongs, so in another language judge them by the role the flagged word has in that language
    + The other rules read the pronunciation (short notes, clusters, reduced vowels, bright consonants and others) and apply to every language, though their numbers were measured on English voices
- Ask the user about engine and voice in the planning step
    + If the user owns a singing voicebank, suggest `diffsinger` first

## Track settings
```yaml
vox:
  role: vocal
  vocal:
    engine: kokoro
    voice: af_heart
    style: {vibrato_depth: 20, scoop: 0.4}   # optional
    ending_fix: true                         # line-end repair, on by default
  layers:
    - {type: double, sections: [chorus1, chorus2]}
    - {type: harmony, steps: 2, sections: [chorus2]}
  mix: {gain_db: 0, reverb: 0.2}
```

| `style` key | Default | Meaning |
|---|---|---|
| `vibrato_depth` | 28 | Vibrato depth on long notes (cents), 0 switches it off |
| `vibrato_rate`, `vibrato_delay` | 5.6, 0.28 | Vibrato speed (Hz), delay before it starts (seconds) |
| `glide` | 0.07 | Time to move between notes (seconds) |
| `scoop` | 0.6 | How far below the first note of a phrase the pitch starts (semitones) |
| `preparation` | 0.12 | Share of an interval the pitch first moves the other way just before a note change |
| `drift` | 6 | Slow pitch wander (cents) |
| `fall` | 0.35 | How far the pitch sags at the end of a phrase (semitones) |
| `level` | 0.6 | How strongly syllable loudness is evened out (0 to 1) |
| `ring` | 3 | Lift around 3 kHz on vowels (dB); not applied to consonants |
| `consonant_ceiling` | -3 | Largest level of an unvoiced consonant (dB, against the vowel level of its line); only t, s, k above it are turned down, by at most 6 dB |
| `formant` | 0 | Formant shift (semitones); positive gives a thinner, brighter timbre |
| `breath` | 0 | Share of breath noise (0 to 1) |
| `vowel_body` | 0 | Fills held ee vowels (he, she, we, see) with the 300-1300 Hz body of the line's other vowels (at most 10 dB) and thins their hiss; 1 is the full fill (it applies to every ee vowel of the track and moves the vowel colour a little toward ih, so compare every line with an ee word before and after switching it on) |

- Layers
    + `double` : the same melody sung once more on each side (separate takes with slight pitch and timing differences)
    + `harmony` : a harmony `steps` scale steps above or below; notes that clash with the chord are moved to chord tones
    + Limit where they apply with `sections`; the default practice is harmonies in the chorus only
    + Options : `gain_db` (level against the lead; a given value replaces the default of the layer type), `pan`, `detune` (cents), `delay_ms`

## Lyric writing rules
- Before writing, check the strengths and weaknesses of the chosen engine and voice
    + The kind of engine (speech voice or singing voicebank) and the language decide which rules in the table below apply
    + Choose the words and the sentence structure to fit those rules from the start (changing words after the lyrics are finished means fitting meaning and rhyme again)
- Where the rules are silent, review the lines from several seats as well
    + Lyricist : meaning, imagery, rhyme and the like
    + Singer : where to breathe, notes that follow the natural rhythm of the words and the like
    + Listener : whether the words come through and stick on first hearing
    + Sound engineer : bands shared with the backing, places where the lead collides and the like
    + Agent operator : whether the limits of the tools the skill relies on, such as speech voices, singing voicebanks, speech recognition and the mixer, were taken into account
    + Note the reason in `notes` for any choice that departs from the rules
- Sentence structure
    + Pick a word order that keeps weak function words (to, the, a) off beats and long notes
    + Recast a sentence that opens with function words or stacks them in a row so that a content word leads
    + A speech voice reads to with a weak vowel, so it sinks on a beat or a long note (see 'Reduced vowels and weak function words' below)
- Words a pronunciation dictionary is unlikely to hold (proper nouns, invented words, abbreviations, foreign words)
    + A speech voice guesses their pronunciation from the spelling, so it may read them differently than intended
    + A singing voicebank sings a word missing from its dictionary with a guessed pronunciation in English, German, French, Spanish, Italian, Portuguese and Russian, and stops at such a word in other languages
    + Write numbers and symbols out as the words to be sung
    + Sing a word the song needs in a test sentence before the lyrics are approved ('Lyric approval' below); if it is misread, give its line a `say` spelling for the voice or a `phonemes` entry
    + A `phonemes` entry is written in the symbols of the engine used at the time
    + After a change of engine, a voicebank ignores an entry that is not in its own symbols, leaves a note and sings the words, so listen again with the new engine and, if needed, write the entry in its symbols
- Lyrics from the user
    + Review them by the measures above before they are sung, and present the problem lines with suggested changes
    + Apply only approved changes
    + Make clips that compare the original with a suggested change when the user asks for them
    + If the user keeps the original, follow 'Handling unworkable plans' in `planning.md` (state the expected loss of quality once, then go on with the original)
- Lyric approval
    + Sing lyric lines and alternative lines after the user has approved the full lyrics
    + Before approval, test only the words that need a test, such as proper nouns, in a test sentence unrelated to the lyrics (written as one line of a test song file in the work folder and run through `vocal-check`)
    + With the request for approval, offer alternative wordings for the lines that keep a `lint` warning and for the lines holding a word that failed its test

| Rules | For | What they cover |
|---|---|---|
| Singing craft | Any voice, a human singer included | Stress on the strong beats, note lengths that follow the spoken stress, 110 ms or more per syllable, open vowels or nasals on held notes, reduced vowels and weak function words off the beats |
| Model-voice habits | Speech voices and singing voicebanks alike | Consonants blur under about 200 ms, consonant clusters need room, bright consonants spit and peak |
| Speech-voice repairs | Speech voices only | The thin held ee and `vowel_body`, `consonant_ceiling` for stinging consonants, the line-ending repair, the strong-form spelling |

- Rules for a voicebank
    + Write by the singing craft and the model-voice habits, and read the speech-voice repairs as background
    + `lint` runs the first two groups on DiffSinger tracks as well
- Order of writing
    + Fix the frame of the melody first: line lengths, the strong-beat positions and the held notes at line ends
    + Write the lyrics so that stressed syllables fall on the strong beats of that frame, and set the note lengths to the spoken stress
    + In verses sung to the same melody, write the lines of the same position with the same number of bars, the same starting beat and the same closing beat
    + Place the title word at least once in a slow line or a repeated line
    + Check syllable counts and stress with `lint`, then revise
- Line length
    + A line is about two bars; leave a rest of at least half a beat between lines
    + Without a rest the last note of one line and the first consonant of the next overlap (`lyrics.no_breath`)
- Syllables match notes
    + One syllable per note
    + The engine's syllable count is the reference, so follow the per-word counts shown by `lint`
    + To sing one syllable on several notes, join the notes with `~` (example : `E4:1~D4:1` sings one syllable bending from E4 to D4)
- Last syllable on a long note
    + On notes held for two beats or more, place words that end in an open vowel or a nasal (day, go, flame, burn)
    + Words ending in a plosive or fricative have their tail cut off on a long note (`lyrics.long_note_ending`)
- Stress
    + Put the stressed syllable of a multi-syllable word on the stronger beat (`lyrics.stress`)
    + Order of beat strength : first beat, third beat, second and fourth beat, the off-beat eighth, sixteenth positions
- Strength of the stress
    + Place the words so that a stressed syllable sounds a little louder than its neighbours, and function words and weak syllables sound quieter than the stressed one
    + Use an intended emphasis sparingly (the climax of the chorus and the like), and keep it where it is used
    + An emphasised syllable can jump out more than intended when a strong beat, a long note, a high note, a plosive and the like fall on it together, so cut out the waveform of the word and check it in a close-up
    + The ee vowel and similar vowels of a speech voice can come out quieter than their neighbours even on a stressed syllable, so include them in the close-ups of the 'Checking procedure'
- Spoken stress and note length
    + After writing a line, mark each syllable strong or weak as it is spoken and set the marks beside the note lengths ("Rise and fall" runs strong, weak, strong)
    + The longest note of a line goes to a content word, and the last word of a line stays off the line's shortest note
    + When a function word or a weak syllable takes the longest note and the stressed syllable after it is clipped short, the stress is reversed ("Rise and fall" with "and" held for two beats and "fall" cut to half a beat)
    + A human singer struggles with such a line too, so give the stressed syllable the long note
- Where the vocal rhythm comes from
    + Take the vocal rhythm from the spoken stress of the words
    + To sing a melody written for an instrument (a lead hook, a theme, a riff), rewrite its rhythm to the spoken stress first
    + In arrangements where the lead plays the vocal's melody (synthpop, futurepop, eurodance, italo disco, etc.), fix the vocal line first and let the lead follow its rhythm
- Where the dramatic devices go
    + Risers, snare rolls and impacts carry the build-up and the drop (trance, big room, etc.)
    + Instruments carry sudden stops and hits (darksynth, etc.) and fast runs and trills (chiptune, etc.)
    + To build tension in a sung line, hold the last word itself
    + For a clipped effect, give the last word a beat or more and cut it with a rest
- Rhythmic density within a line
    + A burst of fast syllables running into a long note, a burst of syllables after a long rest or slow notes, and a long build-up that ends on a clipped last word all leave the singer no place to breathe
    + A last word clipped after a long build-up is over before it is heard (`lyrics.clipped_line_end`: the line ends, after a note held 2 beats or more, on a last syllable a quarter of that note or shorter)
    + Even out a burst to the pace of the line's start or cut syllables from it (`lyrics.fast_syllables` points at fast runs)
- Checking a clipped delivery
    + Keep a clipped delivery that is part of the genre (the shouted lines of EBM, industrial, etc.) only when the last word comes through in the vocal-only render
    + Note the reason for such a line in `notes` and put it on the listening list in the report
    + For sounds whose job is not to carry words (vocal chops, vocal shots), note their purpose in `notes` to keep them apart from the lead lyric lines
- Note length
    + One syllable needs 110 ms or more (`lyrics.short_notes`)
    + In fast songs avoid syllables shorter than an eighth note
- Words with an unstable syllable count
    + Words in which a weak vowel follows a diphthong, such as fire, hour, higher, dial, are one or two syllables depending on the engine (`lyrics.unstable_word`)
    + Put them on one long note or split them over two notes, and check with `lint`
- Position of rests
    + Do not put a rest in the middle of a word (`lyrics.rest_in_word`)
- Rhyme
    + `lint` lists the line-end sounds (`lyrics.rhymes`), so check that the intended pairs match
- Bright consonants
    + Carry a line on voiced consonants (m, n, l, d, b, g, w, r) and open vowels
    + Use t, k, p, s, z and sh as seasoning, about one per word and none right before a held note
    + On the speech voices those sounds spit and hiss
    + Their bursts peak up to 13 dB above the vowel body with a metallic edge
    + A line built on them pokes out of the mix and reaches the limiter first
    + `lyrics.bright_consonants` warns at three bright sounds in five syllables (a cluster such as st or sk counts twice) or at three bright syllables in a row
- Held ee vowels (speech voices only)
    + A speech voice stretched onto a note sings a held ee (he, she, we, see, me, be, free) thin, because the spoken vowel has little body and the stretch keeps it so
    + The word sits under its neighbours, and what is left rings metallic: quiet and sharp at once (in seven songs with Kokoro voices, the body band of an ee syllable sat 9 dB under its line)
    + Keep ee words on short notes and put open vowels (ah, oh, oo, ay) on held notes (`lyrics.held_ee`), or fill the vowel with `style: {vowel_body: 1}`
    + `vowel_body: 1` on 24 lines raised the median ee body from 8.8 to 6.4 dB under the line and left the match scores unchanged
    + A singing voicebank shapes the vowel itself, so this rule and `lyrics.held_ee` do not apply to it
- Reduced vowels and weak function words (any voice)
    + Weak function words (to, the, a) go quiet on long notes: the vowel is reduced in speech, and a singer has to open it on purpose
    + Reduced vowels (the schwa of the, to, a and the first syllable of upon, about) and the short ɪ of it, its, sit have almost no vowel to hold
    + A schwa held for half a second came out 18-22 dB under its line, and "the" sang as breath
    + Give these words short off-beat notes and let a content word take the beat (`lyrics.reduced_vowel_on_beat`, `lyrics.short_vowel_on_beat`, `lyrics.weak_word_on_long_note`)
- Strong-form spelling (speech voices only)
    + When a weak function word must sit on a held note, spell its strong form in the line's `say`: too for to, thee for the, ay for a
    + A singer holds the strong form anyway, and the voice then speaks a full vowel
    + Check that the respelling keeps the meaning, and keep the ordinary spelling in `text` (scores, reports and the MIDI lyrics use `text`)
- Function words on short off-beats (any voice)
    + Give a function word a shorter note than the content words of its line
    + A function word on a short off-beat note can still blur (on a Kokoro `am_michael` song at 134 bpm, listening found the to of "to every" and the could of "could ever" blurred)
    + Keep a function word that is hard to hear short and put a short rest between it and the word before
    + The match score and `ROUGH` rarely catch this fault, so reduce it while writing the lyrics (see 'Known limits' below)
    + Rewrite a line flagged `lyrics.weak_words_in_a_row` only when a content-word phrasing keeps the meaning and the rhyme
    + For the user's lyrics, propose the rewrite
    + If no such phrasing exists, keep the warning and judge the line by ear (see 'Checking procedure' below)

## Patterns that weaken intelligibility

| Pattern | Observed example | Remedy |
|---|---|---|
| Consonants crowded onto short notes | "fields of snow" on one-beat notes at 128 bpm, "only snow" on eighth notes at 156 bpm | Lengthen the notes or use a word with fewer consonants (hills of snow) |
| A run of fast syllables | A whole verse in eighth notes at 156 bpm | Rewrite the rhythm as one syllable per beat |
| Weak function words in a row, or opening the line (`lyrics.weak_words_in_a_row`, `lyrics.weak_opening`) | come what may | Replace with a phrase that includes a content word (anyway) |
| A weak syllable at the head of a line | someone is singing | Put a word that starts with a strong consonant first (voices are singing) |
| A plosive after a long note | hold the light | Replace with a word ending in an open vowel or a nasal |
| Several t, s, z sounds in one line (spit, peaks, a metallic edge) | tests at last | Spread them out or use words with voiced consonants (m, n, l, d) |
| A held ee word on a speech voice (thin, rings metallic) | we will see | Move it to a short note or use a word with an open vowel |
| A word with an unstable syllable count | fire, hour | Change the note layout or use another word |
| A melody outside the voice's range | A line where only breath is left on the low notes | Move the key or the octave |

- This table is a list of risk factors
    + Lines of these patterns are often fine, depending on voice and melody
    + Whether a line is weak is established with `vocal-check`
- The same lyric gives different results in different voices
    + A line that is weak in one voice may be fine in another, so check again after changing the voice
- Remedies are conditional
    + Apply them only to lines confirmed as weak
    + Applied in advance to sound lines, they only make the lyrics awkward
- A yardstick for fast tempos
    + Once a syllable is shorter than about 200 ms, consonants start to blur even with a dedicated singing voicebank (`lyrics.fast_syllables`)
    + At 150 bpm and above avoid runs of eighth-note syllables and start from one syllable per beat

## Checking procedure
- Step 1 : render the vocal alone before mixing
    + `python scripts/studio.py vocal-check song.yaml`
    + Prints the recognised text, the match score and the pitch error (cents) for every line
    + Syllables whose vowel was sung as noise or is barely audible are printed with a `ROUGH` mark (speech voice engines)
    + Syllables whose vowel gets less than its share of the note although the consonants are at their shortest are printed with a `CRAMPED` mark (including those that kept the share because the end of the last consonant before a rest was cut)
    + For each track every syllable is counted once as ok, suspect or not measured, and the suspect syllables are printed in one table (those with marks of different kinds first)
    + Syllables whose vowel is too short to measure are listed with their line numbers as not measured; a line of an engine without syllable times (a voicebank) is not measured as a whole
    + A line whose opening consonants would sound before the song starts loses them, and `render` and `vocal-check` print a `CUT` note with the lost length
    + In that case start the line later or give the song a bar before it
    + For lines with a match below 0.85 or a `ROUGH` or `CRAMPED` mark, a picture and a solo clip are saved in the `vocals/` folder
    + A `vocal-check` or `render` limited with `--sections` saves its vocal check files (`_dry.wav`, `vocal_check.json`, line pictures and clips, `build/vocal_<track>.json`) with `_sections_<section names>` in their names, so the check results of the whole song stay
- The match score, `ROUGH` and `CRAMPED` catch different faults
    + Match score : lines whose words are heard differently
    + `ROUGH` : syllables that are understood but grate (a vowel dragged out as breath, a swallowed syllable)
    + `CRAMPED` : syllables on a note so short that the consonants crowd the vowel out
    + Use the match score to choose the lines to check first, and keep a line with a mark in the listening list even when its score is high
- Step 2 : look at the pictures of weak lines
    + Upper picture : check that horizontal stripes (harmonics) run to the end of each vowel; a smear instead of stripes means a whisper
    + Lower picture : check that the pitch curve lies on the note bars
    + Check that the syllable marker lines agree with where the sound really starts
- Step 3 : check key words and suspicious words in close-ups
    + Key words : pick the title phrase, the chorus hook, the long note at the climax and the words whose loss changes the meaning of a line (imperative verbs, negations, words of quantity and the like), whatever their match score or marks
    + Risky words : pick words on the evidence of recognised text that differs from the lyric, `ROUGH` and `CRAMPED` marks, lyric warnings from `lint`, the types under 'Patterns that weaken intelligibility' and similar signs
    + Words to check for stress : pick syllables with an intended emphasis, stressed syllables that are far too loud, stressed syllables quieter than their neighbours (ee vowels and the like), function words louder than the stressed syllable and similar cases
    + To find a stress fault, compare the level of the syllables within a line and start from the largest differences (the `quiet` of `ROUGH` marks only syllables that are barely audible)
    + Measure the syllables over `vowel_spans` in `build/vocal_<track>.json` (seconds from the start of the line), and over the notes for a voicebank line, which has no such entry
    + Other suspicious words : pick any word that seems wrong in the line picture, the numbers, its place in the melody, a listening comment from the user or anywhere else, whether or not the criteria above name it
    + Draw and check one close-up for each chosen word (method in 'Word close-ups' below)
    + Add the line of each word with a suspected fault to the lines compared in step 4 and to the listening list in the report
- Step 4 : compare candidates
    + Prepare three to five alternatives with the same number of syllables
    + `python scripts/studio.py vocal-try song.yaml --line 13 --text "over hills of snow" --text "over miles of snow"`
    + Each candidate takes a few seconds and is printed with its match score, its `ROUGH` and `CRAMPED` syllables and a solo clip
    + The symbols each candidate was sung with are saved in `build/vocal_<track>_try_line<line>_<number>.json` (number 0 is the current lyric with the line's own `phonemes`, `say` and `speed`)
- Step 5 : choose
    + Prefer a candidate that improves the word in question and keeps the marks of the other syllables as they were; between close candidates the user chooses by ear
    + For lyrics the user wrote, present the original and the candidate clips and let the user choose
    + For lyrics you wrote, take the candidate that harms neither the meaning nor the rhyme
- Handling marked syllables
    + Record for every marked syllable one of a fix, keeping it or asking the user, with the reason, in the report
    + Compare candidates for a marked syllable of a key word before delivery
    + When a syllable of a key word is marked, or one syllable carries marks of different kinds, hand the solo vocal and the list of suspect words to the user before mixing and ask for a listening comment
    + Record the other marks in the listening list of the report, key words first, and go on to the next step (where no answer can be had, record every list in the report and go on)
- What to do about each mark
    + `ROUGH` : a smear instead of stripes at that syllable in the picture is a real fault, so lengthen the note, use a word with fewer consonants around the syllable, or change the voice, then check again
    + `CRAMPED` : lengthen the note, put a short rest before the next word, or use a word with fewer consonants
    + A mark caused by consonants taking up most of a short note may stay when the words around the syllable carry its meaning
- When consonants sting or are buried
    + If the listening comment is that the t or s of a certain word stings, lower it with `style: {consonant_ceiling: -6}` and confirm with `vocal-check` that the match holds
    + If consonants are buried and the words cannot be heard, raise it to `consonant_ceiling: 0`
- When a stress is too strong or too weak
    + Too strong : adjust one of the note length, the pitch and the plosive, and keep the stressed syllable on its strong beat and the intended emphasis in place
    + Too weak : lengthen the note or use a word with an open vowel, and fill a held ee vowel with `vowel_body`
    + Reduce the difference that remains by raising `level` in `style` (speech voices only; it applies to the whole track, so the dynamics of speech shrink with it)
    + The correction of `level` has a limit, so solve a large difference through the notes and the words
    + After the change compare the level of the same syllables again and settle the final verdict by ear
- Faults that neither recognition nor the marks catch
    + A trembling or crackling line end and an over-strong syllable do not show in the match score or in `ROUGH`
    + A blurred short function word is also hard to catch with the match score or `ROUGH` (see 'Known limits' below)
    + Suspect them when the harmonic stripes at a line end blur into a smear in the picture, or when the level goes up and down
    + The final verdict is by ear, so ask the user to listen to the line ends and to lines that keep a `lyrics.weak_words_in_a_row` or `lyrics.clipped_line_end` warning (the listening list in the report)
    + After any change to the way vocals are processed, check line ends and long notes again as well as the places that were fixed
- Cautions in reading recognition results
    + If the last note of the previous line leaks into the clip, the first word may come out different
    + When the recogniser repeats one letter on a long held note, the repeat counts as one letter in the score
    + Proper nouns and rare words are recognised poorly regardless of the singing

## Word close-ups
- What each picture is for
    + Line picture : the harmonics and the pitch of the whole line
    + Close-up : the level of a word, the length of its consonants and vowels, breaks in the sound and similar details, compared with the neighbouring syllables
- Choosing the range
    + Use the solo vocal stem `vocals/<track>_dry.wav` (in the mix the backing can mask the consonants)
    + Find the time of a word by adding the time of its syllable marker in the line picture to the start time of the line (`start_s` in `build/vocal_<track>.json`)
    + For a line without a picture, run `vocal-check` with `--plots all` to draw it
    + Include the syllables before and after the word (they are the reference for level and length)
    + Start the range before the first consonant of the word (the syllable marker is the position of the beat, and the first consonant starts ahead of it)
    + After a change to the song run `vocal-check` again and draw the close-up from the audio and the syllable times of that same run
- Drawing
    + Place the waveform and the spectrogram one above the other on the same time axis
    + Set the analysis window of the spectrogram shorter than the consonants (a long window blurs where a consonant starts and ends)
    + For a key word, set the backing stems of the same range beside the close-up and check whether the first sound of the word coincides with a percussion hit
    + In an environment that cannot show pictures, compare the level and length of the same range as numbers
- Reading
    + Waveform : check the level against the neighbouring syllables, the order of level between stressed and weak syllables, the duration of the vowel, the regularity of the period, sudden breaks and similar signs
    + Spectrogram : check the length and strength of the consonants, the closure and burst of plosives, the boundary between consonant and vowel and similar signs
    + With a short analysis window, dense vertical stripes are the normal form of a voiced sound (horizontal stripes in the line picture)
    + Use the reading as evidence of a suspected fault and settle the final verdict by ear

## Acting on listening comments
- Sort a comment into audibility, natural pronunciation or the flow of the song, then measure the cause at the word in question
    + When the previous fix is the cause, undo it and solve the first problem again from there
    + Find the syllables with the same cause in the whole song, fix them together and measure again
- Apply the means with the smallest reach first, one at a time
    + Note lengths moved within the same line, and a short rest
    + Pitch
    + An alternative wording the user approved
    + The line's `say` and `speed`
    + The line's `phonemes` (the dictionary pronunciation is the default; offer an entry that changes a vowel together with a clip of the dictionary pronunciation and let the user choose)
    + Vocal level and the band of the backing concerned
- While fixing, keep the section layout, the bar count and starting beat of the lines and the continuity of the rhythm parts
- Emptying a rhythm part is a means for the cases where it was planned as a device for the flow of the song
- List the differences from the previous delivery, check that only the intended changes are there, then deliver before and after clips of the changed words

## How a speech voice is turned into singing
- Order of conversion
    + The engine reads one line of lyrics aloud
    + The reading is split into pitch, timbre and breath components
    + The timeline is laid out again so that vowel onsets fall on the beat; consonants are sent ahead of the beat
    + Only the most stable and brightest instant of a vowel is stretched to fill a long note; breath and closures are never stretched
    + After a nasal, liquid or glide that instant is chosen after the vowel's colour has arrived, so the way from the consonant into the vowel plays at spoken speed
    + If there is no voice where the engine says the vowel is, the truly voiced stretch is found inside the same syllable and the boundary is moved
    + A vowel that was read in a whisper is synthesised again as a voiced sound, and the amount of breath in vowels is capped
    + The end of a syllable after the stretched part is kept from exceeding the usual vowel level of its line (prevents a syllable end from popping out)
    + For the last syllable of a phrase that ends in a consonant, the reading's fade-out is used as it is, but its level curve is smoothed so that it only ever goes down (prevents the creak at the end of speech from being heard as a tremble)
    + The last consonant before a rest takes only the stretch in which it is heard in the reading, and the vowel fills the rest of the note (the engine reports that consonant together with the silence after it, so the level of that silence is measured in every reading and sound louder than it counts as the consonant; a line ending rebuilt by the line-ending repair was timed without that silence and keeps its length)
    + When the vowel still gets less than its share with the consonants at their shortest, the end of the last consonant before a rest is cut and the syllable is marked `CRAMPED`
    + The pitch is replaced with a sung curve and the sound is synthesised again
    + Unvoiced consonants are taken unchanged from the original recording to keep them crisp
    + A t, s or k that was read louder than the vowels is turned down to `consonant_ceiling` (a level that is natural in speech stings in singing)
- Correcting the engine's timing information
    + The phone times the engine reports are later than the actual sound
    + The delay is measured by observing sibilant and voicing boundaries in all lines of the song; no fixed value is used
    + The delay is inversely proportional to reading speed, so it is converted by each line's speed before it is applied
    + The gap reported between words is in reality occupied by the neighbouring sounds, so it is divided by a ratio measured per engine
- Reading speed
    + The engine is made to read slower for long notes and faster for short ones, which reduces how much has to be stretched
    + It can be fixed for a track with `vocal: {speed: 0.9}` and for one line with the line's `speed`

## Line-end repair
- Background
    + A speech voice lets the last word of a sentence trail off
    + In lines that end in a close vowel, such as me, sea, you, the last note easily becomes a whisper
- The first measure is always applied
    + The blurred tail of the reading is cut away and the long note is filled from the stable part of the vowel only
- The second measure is decided automatically per line
    + It triggers when the held instant of the last vowel is unvoiced, or its periodicity is below 0.5, or it is 9 dB or more quieter than the other vowels
    + A short word (in English, but) is appended to the line and the line is read once more, which makes the original last word mid-sentence and therefore clear
    + The new reading is joined at the start of the last syllable with a short crossfade
    + Its level is matched to that of the syllable before
- Safeguards
    + If appending the word changes the pronunciation of the original line, the repair is abandoned
    + The carrier word exists for English (but) only, so the repair does not trigger in other languages
    + The result is cached per line
- The mark `ending resung` in the `vocal-check` output shows whether it triggered
- For lines in other languages, where the repair does not trigger, the mark `ending dies` in the `vocal-check` output shows a faded ending
    + Shorten the last note or change the voice, then check again
- It can be switched off with `ending_fix: false`

## Connection to the mix
- Vocal against backing is checked separately in two bands
    + 300-3400 Hz (body) : the vocal must be 0-12 dB above the backing (`vocal_body_db`)
    + 1.3-5 kHz (consonants) : the vocal must be at least 2 dB above the backing (`vocal_consonant_db`)
    + The consonant-band figure is also reported per section, so a vocal that is buried only in the chorus can be found
- Act on the backing first
    + Reduce lead and pad during vocal passages, or clear their register
    + Take more of the consonant band out of the backing with `master.vocal_carve`
- Vocal reverb and delay do not receive the kick sidechain
    + A tail that is cut on every beat makes the vocal sound chopped up
- After changing the voice, check the mix numbers again
    + Each voice has a different spectral centre, so the same settings bury it to a different degree

## DiffSinger voicebanks
- Only voicebanks the user provides are used
    + Give `voice` a folder path (the toolkit neither unpacks archives nor downloads links)
    + For a repository or download link the user hands over, fetch exactly that into a new empty folder outside the song project, then give `voice` that folder
    + Do not search for or download a voicebank the user did not hand over
- Unpacking an archive
    + Unpack an archive into a new empty folder outside the song project, then give `voice` that folder
    + Do not unpack an archive with entries that point outside that folder (absolute paths or `..`)
    + Unpack with `python -m zipfile -e <archive> <folder>`, which keeps file names written in other scripts (a terms document named in Japanese or Russian)
    + `unzip` garbles such names where the system language is not UTF-8
    + When names still come out garbled (an archive made on Japanese Windows), add `--metadata-encoding cp932`
- Before fetching a GitHub repository
    + If the execution environment has a tool that attaches a GitHub repository to the session, call it first
    + Pass the owner and the repository name from the address as separate values
    + Follow any access route the tool's reply names
    + Skip this step when no such tool exists or the call is refused
- Fetching a link
    + Clone with `GIT_LFS_SKIP_SMUDGE=1` so an unreachable LFS server cannot stop the clone
    + Fetch the Git LFS pointer files left after the clone (small files that start with `version https://git-lfs.github.com/spec/v1`) from `https://media.githubusercontent.com/media/<owner>/<repo>/<commit>/<path>` on GitHub or from `<repository address>/resolve/<commit>/<path>` on Hugging Face, and check each against the sha256 in its pointer
    + Use `git lfs pull` for other hosts and for private repositories
    + Do not use a folder while any pointer remains
- Check before use
    + Run `python scripts/studio.py diffsinger-inspect <folder>` to see the speakers, languages and models included
    + Find the terms-of-use documents yourself by checking every file in the voicebank folder, subfolders included
    + File names differ in language and form from bank to bank (for example readme.txt, character.txt, 利用規約.txt)
    + Read those documents and the terms on the distribution page and give the user a summary (commercial use, required credit, prohibited content, limits on use of the output)
    + If the lyrics or the purpose conflict with the terms, discuss it with the user before proceeding
- Settings
```yaml
vocal:
  engine: diffsinger
  voice: /path/to/voicebank
  lang: en              # a language code the voicebank supports
  speaker: normal       # optional; can be mixed as {normal: 0.7, soft: 0.3}
  steps: 20             # sampling steps of the timbre model; higher is slower and finer
  pitch: model          # model is the voicebank's pitch model, curve is the built-in pitch curve
  expr: 1.0             # how far the pitch model moves away from the notes (default 1.0, pitch: model only)
  gender: 0             # timbre shift (-1 to 1)
  breathiness: 0        # more or less breath (dB)
  tension: 0            # more or less tension
```
- Speakers and timbre
    + With several speakers, a clear one and a soft one differ in intelligibility
    + A dark voice easily lacks consonant-band energy in the mix, so look at `vocal_consonant_db` and set EQ around 3 kHz and level separately for each voice
- Range
    + Every voicebank has its own comfortable range
    + Too low or too high, breath increases and the pitch error grows
    + If lines with a `vocal-check` pitch error above 25 cents cluster, move the melody (the part's `octave` or `transpose`)
- Pitch
    + The voicebank's pitch model sings each note with slides and swings of its own, so the start of a note can sit well off the written pitch
    + When notes sound slightly off, lower `expr` from its default 1.0 (try 0.5)
- Pitch measurements (two voicebanks, 27 lines of two songs)
    + Default settings : in the first 90 ms of a note the pitch sat a median 21 cents from the written note (105 cents at the 90th percentile) and 14 cents across the held part
    + `expr: 0.5` : the three figures were 4.2, 9.3 and 4.2 cents, and the recognition match rose from 0.94 to 0.95
    + `pitch: curve` : the three figures were 13, 53 and 8.7 cents
- Pronunciation
    + English words missing from the voicebank's dictionary are filled in from a general pronouncing dictionary and a grapheme-to-phoneme converter
    + Missing German, French, Spanish, Italian, Portuguese and Russian words are filled in from OpenUtau's G2P (a pronouncing dictionary and a small model per language, downloaded once into `models_dir`, about 2 MB each)
    + A syllable group starts at its vowel, and the first consonant of the next syllable sits at the end of the previous note
- Reproducibility
    + Every line starts from the same seed, so the same input gives the same sound
    + A double is a separate take with a different seed and timbre
- Lyric spelling
    + The voicebank's dictionary decides the spelling of the lyrics, so open its dictionary file (`dsdict*.yaml`) and write the lyrics as its `grapheme` entries do
    + A word the dictionary lacks stops the line (`lyrics.pronunciation`)
    + Respell it or give the line a `phonemes` entry in the voicebank's own symbols
- Languages without words in the dictionary
    + A bank whose dictionary holds no words of a language (its OpenUtau phonemizer converts them in code) sings German, French, Spanish, Italian, Portuguese and Russian through that G2P, and any other such language only through `phonemes`
    + In those languages a word with a sound the bank lacks stops the line with an error naming the sound
    + A bank that lists its languages refuses one it neither lists nor has a dictionary file for
- Checking the symbols actually sung
    + A dictionary or a G2P can also write a word wrong
    + When a word sounds like another language, or the recogniser hears a different word, check the symbols actually sung in `phones` and `syllables` of the render report `build/vocal_<track>.json`
    + Where symbols do not match how the language says the word, give the line a `phonemes` entry in the voicebank's own symbols, taking a similar word as the model
- Render time
    + About 10 seconds per line (on a 2-core CPU); results are cached and reused on re-render

## Known limits
- The speech voice path inherits the timbre of reading aloud
    + Belting, falsetto and rough phonation cannot be expressed
    + More than an octave away from the speaking pitch the timbre turns thin or muddy
- The recognition match is most trustworthy in English
    + For other languages trust it only as far as the multilingual recognition model is accurate
    + In languages that write the same words in several scripts (Japanese kana and kanji, Chinese simplified and traditional characters), the recogniser may write a line in a different script from the lyrics, so a line sung right can still match low
    + Judge such a line from the heard text next to the score in the `vocal-check` output
    + The same words in another script (ありがとう and アリガトウ, 谢谢你 and 謝謝你) mean the line came through
    + Other words, or a kanji heard with another reading (君 as くん instead of きみ), mean it was misheard
- Fast rap and runs of sixteenth-note singing blur the syllables
- The stress check runs only for speech voice engines
    + Voicebank dictionaries carry no stress marks, so DiffSinger tracks get the syllable count, pronunciation and the other checks of the singing craft and the model-voice habits
- A blurred short function word (to, could and the like) is hard to catch with the match score
    + The score compares the characters of the whole line, so it stays high even when one short word drops out entirely (a 31-character line heard without its to scores 0.95)
    + The recogniser often fills in a function word from the words around it
    + Reduce it while writing the lyrics, and judge the lines that keep it by ear
