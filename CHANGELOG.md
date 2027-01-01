# Changelog

Dates are in UTC.

날짜는 UTC 기준으로 표기

<!--
Changelog rules
- (Timing) Record each pull request right after it is merged into main.
- (Scope) Check all main history since the last commit that changed CHANGELOG.md and record every merge that is still missing.
- (History command) TZ=UTC git log --first-parent --date=format-local:%Y-%m-%d origin/main
- (Date) Use the UTC date of the merge commit in YYYY-MM-DD format.
- (Date order) Keep the newest date at the top.
- (Entry unit) Write one entry for each change that users can notice.
- (Grouping) Combine same-day pull requests on the same topic into one entry and list every pull request number.
- (Splitting) Split a pull request that contains unrelated changes into separate entries.
- (Skill header) Group the entries of each date under ### headers named after the folders under skills/. Use ### Common for repository-wide changes and changes that apply to every skill. Repeat a change that applies to several skills under each of their headers.
- (Entry order) Put the Common header first and sort the other headers by skill folder name. List the entries under each header in pull request order.
- (English entries) List the English entries first under each header with the "-" bullet.
- (Korean entries) Leave one blank line after the English entries and list the same changes in the same order with the "*" bullet so that they render as a separate list.
- (English format) - Description that starts with the change type verb (#PR number)
- (Korean format) * Korean noun-ending description that ends with the change type word (#PR number)
- (Korean style) Write each Korean entry in formal note style as a simple sentence (단문) with a noun ending. Keep one subject-predicate relation per entry, turn other clauses into noun phrases, and split an entry that carries two messages. Avoid colloquial expressions and placeholder nouns such as 것, 곳, 거, 셈 and 부분.
- (Change types) Added (추가), Changed (변경), Fixed (수정), Removed (삭제), Action needed (필요)
- (Include) Changes to skill outputs, usage steps, or installation.
- (Exclude) Typo and wording fixes, demo image replacements, README changes unrelated to installation, internal refactoring without behavior changes, and commits that only change CHANGELOG.md.
- (Push) Commit on top of the latest main and push directly to main.
-->

## 2027-01-01

### Common
- Added plugin marketplaces that install each skill with a command (`.claude-plugin/marketplace.json` for Claude Code and Codex, `.github/plugin/marketplace.json` for GitHub Copilot) (#109)
- Added install commands for Claude Code, Codex, GitHub Copilot and Antigravity to the README (#109)
- Added a marketplace file in the Codex format (`.agents/plugins/marketplace.json`), which Codex reads in place of `.claude-plugin/marketplace.json` (#110)

* 스킬별 명령어 설치를 지원하는 플러그인 마켓플레이스 추가 (Claude Code와 Codex용 `.claude-plugin/marketplace.json`, GitHub Copilot용 `.github/plugin/marketplace.json`) (#109)
* README에 Claude Code, Codex, GitHub Copilot, Antigravity용 설치 명령어 추가 (#109)
* Codex 전용 형식의 마켓플레이스 파일 `.agents/plugins/marketplace.json` 추가 (Codex는 `.claude-plugin/marketplace.json` 대신 이 파일을 사용) (#110)

## 2026-12-31

### Common
- Added direct listening to the review as a supporting check for models with audio input (a full listen of the first full render and the final render, a close listen in short clips) (#102)
- Added plan, arrangement, sound and singing viewpoints to the full listen (#102)
- Added a step that identifies the traits of a reference song given by the user before the plan summary (#102)
- Added direct listening to the check of the user's samples (#102)
- Added whether direct listening was done and what it showed to the final report (#102)
- Changed the note that the model cannot hear to state that every step is completed without audio input (#102)
- Added criteria for checking the genre's conventions (the skill's description, the model's own knowledge, external material) (#103)
- Added a comparison of the genre's conventions with the model's own knowledge to planning (#103)
- Added whether external material may be collected to the planning questions, for when the model's knowledge needs filling in (#103)
- Added a listening test at the start of the work that finds out with a random sample whether the model can listen (#104)
- Added a report of the test result and its grounds to the user before the next step (#104, #105)
- Changed direct listening to a required part of the review once the listening test is passed (#104)
- Added the reason for any skipped listening to the final report (#104)
- Added a plugin package (`-plugin.zip`) for the Korean and English editions of every skill, with a manifest for the Agent Plugins standard (`plugin.json`) and one for Claude (`.claude-plugin/plugin.json`) (#106)
- Changed the source location of every skill from `ko/<skill name>/` to `ko/skills/<skill name>/` so that `ko/` and `en/` can be installed as plugin folders (same for `en/`) (#106)
- Action needed: replace links to the old source folders with the new path (#106)
- Added a plugin in `plugins/` that installs every skill together (#108)

* 오디오 입력 지원 모델의 보조 검수로 직접 청취 추가 (첫 전체 렌더와 최종 렌더의 전체 청취, 짧은 클립의 구간 청취) (#102)
* 전체 청취에 기획, 편곡, 사운드, 가창의 확인 관점 추가 (#102)
* 기획 요약 전 단계에 사용자 레퍼런스 곡의 특징 파악 절차 추가 (#102)
* 사용자 샘플의 확인 항목에 직접 청취 추가 (#102)
* 최종 보고 항목에 직접 청취의 수행 여부와 결과 추가 (#102)
* 모델의 청취 불가 안내를 오디오 입력 없이 모든 단계를 완료하는 안내로 변경 (#102)
* 장르 관습의 확인 기준 추가 (스킬의 서술, 모델 자체 지식, 외부 자료) (#103)
* 기획 단계에 장르 관습과 모델 자체 지식의 대조 절차 추가 (#103)
* 모델 지식의 보완이 필요한 경우의 기획 질의에 외부 자료의 수집 허용 여부 추가 (#103)
* 작업 시작 단계에 청취 시험 추가 (무작위 샘플을 이용한 모델의 청취 가능 여부 확인) (#104)
* 다음 단계 전의 사용자 보고에 청취 시험의 판정 결과와 근거 추가 (#104, #105)
* 청취 시험 통과 후의 직접 청취를 검수의 필수 절차로 변경 (#104)
* 최종 보고 항목에 청취 생략의 사유 추가 (#104)
* 모든 스킬의 한국어판과 영어판에 플러그인 패키지(`-plugin.zip`) 추가 (Agent Plugins 표준용 `plugin.json`과 Claude용 `.claude-plugin/plugin.json` 포함) (#106)
* `ko/`와 `en/`의 플러그인 폴더 설치를 위해 모든 스킬의 소스 위치를 `ko/스킬 이름/`에서 `ko/skills/스킬 이름/`으로 변경 (`en/`도 동일) (#106)
* 기존 소스 폴더 링크의 새 경로 교체 필요 (#106)
* 모든 스킬을 함께 설치하는 플러그인을 `plugins/`에 추가 (#108)

### spectro-maestro
- Changed the way to fill in unknown genre conventions from web search to external material in general (provided by the user, collected with the user's permission) (#103)

* 미확인 장르 관습의 보완 수단을 웹 검색에서 외부 자료 전반으로 변경 (사용자 제공 자료, 사용자의 허용을 받은 수집 자료 등) (#103)

## 2026-12-27

### spectro-maestro
- Changed closing consonants before a rest to last only as long as they are heard in the reading, with the rest of the note given to the vowel (#96)
- Changed held vowels to stretch only after the timbre of the preceding consonant has cleared (#96)
- Changed the vocal cache version, so the vocals of existing songs are sung again at the next render (#96)
- Added a table to `vocal-check` that counts every syllable as fine, suspect or not measured (#96)
- Added the `CROWDED` mark for syllables whose consonants leave the vowel too little of the note (#96)
- Added `ROUGH` and `CROWDED` marks for each candidate of `vocal-try` (#96)
- Fixed `vocal-try` singing the current lyric without the `phonemes` of its line (#96)
- Added the `say` and `speed` options to lyric lines (#96)
- Fixed checks and renders with `--sections` replacing the vocal results of the whole song (#96)
- Changed the lyric approval steps so that lyric lines are sung only after approval (#96)
- Added guidance on lyric writing, marked syllables and listening comments (#96)
- Changed vowels to start on the beat where their voice runs on unbroken, with the tail of the preceding word and a short silence sung ahead of it (#98)
- Fixed layers and checks with `--sections` measuring a timing of their own instead of the timing of the whole song (#98)
- Added a second alignment by the line's own timing for lines with noise in place of a voiced consonant (#98)
- Changed the vocal cache version, so the vocals of existing songs are sung again at the next render (#98)
- Added the `HISS` mark for syllables with noise in place of a voiced consonant to `vocal-check` and `vocal-try` (#98)
- Added a list of the words heard as other sounds to `vocal-check`, whatever the match of their line (#98)
- Changed the syllable table of `vocal-check` to report "without a mark" and what was measured in place of "fine" (#98)
- Added the `--reading` option to `vocal-try`, which compares speed, respelling and phonemes for the same words (#98)
- Fixed the weak-word rules of `lint` never reporting (they appear as info on English lines) (#98)
- Added guidance on key words, the rhythm of a whole line, word boundaries, strong forms and remedies by cause (#98)
- Added the `lyrics.thin_line_end` entry to `lint` for lines that end on a short ɪ and a nasal (in, him, skin) (shown as info) (#99)
- Added guidance on avoiding words that are easily rushed or covered by the backing from the first draft of the lyrics (#99)
- Added guidance on preferring a long vowel to a weak -ing at the end of chorus and title lines (#99)
- Changed the words recommended for held notes to leave out the oo vowel and nasals after a short ɪ (#99)
- Added words that are easily lost (a short ɪ with a nasal, a line-end oo or weak -ing) to the words to check in a close-up (#100, #101)

* 쉼 앞 끝 자음의 길이를 낭독의 가청 구간으로 변경 (음표의 나머지는 모음에 배정) (#96)
* 긴 모음의 연장 시작 지점을 앞 자음의 음색 소멸 이후로 변경 (#96)
* 보컬 캐시 버전 변경 (기존 곡의 보컬은 다음 렌더에서 재합성) (#96)
* `vocal-check`에 전체 음절의 정상, 의심, 측정 제외 집계표 추가 (#96)
* 자음 과밀로 인한 모음 길이 부족을 알리는 `CROWDED` 표시 추가 (#96)
* `vocal-try`의 후보별 `ROUGH`와 `CROWDED` 표시 추가 (#96)
* `vocal-try`가 현재 가사의 합성에서 해당 줄의 `phonemes`를 누락하는 오류 수정 (#96)
* 가사 줄에 `say`와 `speed` 옵션 추가 (#96)
* `--sections` 지정 점검과 렌더가 곡 전체의 보컬 결과를 덮어쓰는 오류 수정 (#96)
* 가사 줄의 가창 시점을 사용자 승인 이후로 통일하는 가사 승인 절차 변경 (#96)
* 가사 작성, 표시 음절의 처리, 청취 의견의 반영에 대한 지침 추가 (#96)
* 모음의 박 위치를 끊김 없이 이어지는 유성 구간의 시작으로 변경 (앞 단어의 잔향과 짧은 무음은 박 앞에 배치) (#98)
* 레이어와 `--sections` 점검이 곡 전체와 다른 시간 보정값을 사용하는 오류 수정 (#98)
* 유성 자음 자리에 잡음이 있는 줄의 재정렬 단계 추가 (줄 자체의 시간 보정값 사용) (#98)
* 보컬 캐시 버전 변경 (기존 곡의 보컬은 다음 렌더에서 재합성) (#98)
* `vocal-check`와 `vocal-try`에 유성 자음 자리의 잡음을 알리는 `HISS` 표시 추가 (#98)
* `vocal-check`에 일치율과 관계없이 출력되는 다르게 들린 단어 목록 추가 (#98)
* `vocal-check` 집계표의 "정상" 표기를 "표시 없음"과 측정 항목의 병기로 변경 (#98)
* `vocal-try`에 같은 문구의 낭독 속도, 낭독 원고, 발음 기호를 비교하는 `--reading` 옵션 추가 (#98)
* `lint`의 약한 기능어 규칙이 작동하지 않는 오류 수정 (영어 줄에 정보 항목으로 표시) (#98)
* 핵심 단어, 줄 단위의 박자, 단어 경계, 강형 발음, 원인별 수정 수단에 대한 지침 추가 (#98)
* `lint`에 줄 끝의 짧은 ɪ와 비음 조합(in, him, skin 등)을 알리는 `lyrics.thin_line_end` 정보 항목 추가 (#99)
* 급한 발음과 반주의 가림에 취약한 단어를 가사 작성 단계부터 피하는 지침 추가 (#99)
* 후렴과 제목의 줄 끝에 약한 -ing보다 긴 모음을 우선하는 지침 추가 (#99)
* 긴 음의 권장 단어 범위 변경 (oo 모음과 짧은 ɪ 뒤의 비음 제외) (#99)
* 단어 확대 대상에 전달력 취약 단어 추가 (짧은 ɪ와 비음 조합, 줄 끝의 oo와 약한 -ing) (#100, #101)

### synth-ventriloquist
- Changed closing consonants before a rest to last only as long as they are heard in the reading, with the rest of the note given to the vowel (#96)
- Changed vowels after a voiced consonant to stretch only after the timbre of that consonant has cleared (#96)
- Changed the vocal cache version, so the vocals of existing songs are sung again at the next render (#96)
- Added the `syllable_check` finding that counts every syllable as fine, suspect or not measured (#96)
- Added the `crowded_syllables` finding for syllables whose consonants leave the vowel too little of the note (#96)
- Added rough and crowded syllables for each candidate of `compare` (#96)
- Added the `say` and `speed` options to lyric lines and to the commands that try a line (#96)
- Changed the lyric approval steps so that lyric lines are sung only after approval (#96)
- Added guidance on lyric writing, marked syllables and listening comments (#96)
- Changed vowels whose voice breaks off and starts again to start on the beat from the new start (#98)
- Changed the vocal cache version, so the vocals of existing songs are sung again at the next render (#98)
- Added the `hiss_syllables` finding for syllables with noise in place of a voiced consonant (#98)
- Added syllables with that noise for each candidate of `compare` (#98)
- Added the `misheard_words` finding that lists the words heard as other sounds, whatever the score of their line (#98)
- Changed the `syllable_check` finding to report "without a mark" and what was measured in place of "fine" (#98)
- Fixed the weak-word rules of `lint` and `lyric-lint` naming the wrong word after words read as one (on the, in the) (#98)
- Changed the weak-word rules to apply to English lines only and to leave out function words stressed in `phonemes` (#98)
- Added guidance on key words, the rhythm of a whole line, word boundaries, strong forms and remedies by cause (#98)
- Added the `thin_line_end` finding to `lint` and `lyric-lint` for lines that end on a short ɪ and a nasal (in, him, skin) (shown as info) (#99)
- Added guidance on avoiding words that are easily rushed or covered by the backing from the first draft of the lyrics (#99)
- Added guidance on preferring a long vowel to a weak -ing at the end of chorus and title lines (#99)
- Changed the recommended line ends and held vowels to leave out "you" and the oo vowel (#99)
- Added words that are easily lost (a short ɪ with a nasal, a line-end oo or weak -ing) to the words to check in a close-up (#100, #101)

* 쉼 앞 끝 자음의 길이를 낭독의 가청 구간으로 변경 (음표의 나머지는 모음에 배정) (#96)
* 유성 자음 뒤 모음의 연장 시작 지점을 해당 자음의 음색 소멸 이후로 변경 (#96)
* 보컬 캐시 버전 변경 (기존 곡의 보컬은 다음 렌더에서 재합성) (#96)
* 전체 음절의 정상, 의심, 측정 제외 집계를 출력하는 `syllable_check` 항목 추가 (#96)
* 자음 과밀로 인한 모음 길이 부족을 알리는 `crowded_syllables` 항목 추가 (#96)
* `compare`의 후보별 거친 음절과 자음 과밀 음절 표시 추가 (#96)
* 가사 줄과 줄 시험 명령에 `say`와 `speed` 옵션 추가 (#96)
* 가사 줄의 가창 시점을 사용자 승인 이후로 통일하는 가사 승인 절차 변경 (#96)
* 가사 작성, 표시 음절의 처리, 청취 의견의 반영에 대한 지침 추가 (#96)
* 목소리가 끊겼다가 다시 시작하는 모음의 박 위치를 재시작 지점으로 변경 (#98)
* 보컬 캐시 버전 변경 (기존 곡의 보컬은 다음 렌더에서 재합성) (#98)
* 유성 자음 자리의 잡음을 알리는 `hiss_syllables` 항목 추가 (#98)
* `compare`의 후보별 유성 자음 잡음 음절 표시 추가 (#98)
* 점수와 관계없이 다르게 들린 단어를 나열하는 `misheard_words` 항목 추가 (#98)
* `syllable_check`의 "정상" 표기를 "표시 없음"과 측정 항목의 병기로 변경 (#98)
* `lint`와 `lyric-lint`의 약한 기능어 규칙이 한 단어로 붙여 읽는 표현(on the, in the) 뒤에서 다른 단어를 지목하는 오류 수정 (#98)
* 약한 기능어 규칙의 적용 대상을 영어 줄의 강세 없는 기능어로 변경 (#98)
* 핵심 단어, 줄 단위의 박자, 단어 경계, 강형 발음, 원인별 수정 수단에 대한 지침 추가 (#98)
* `lint`와 `lyric-lint`에 줄 끝의 짧은 ɪ와 비음 조합(in, him, skin 등)을 알리는 `thin_line_end` 정보 항목 추가 (#99)
* 급한 발음과 반주의 가림에 취약한 단어를 가사 작성 단계부터 피하는 지침 추가 (#99)
* 후렴과 제목의 줄 끝에 약한 -ing보다 긴 모음을 우선하는 지침 추가 (#99)
* 줄 끝의 권장 단어와 긴 음의 권장 모음 변경 (you와 oo 모음 제외) (#99)
* 단어 확대 대상에 전달력 취약 단어 추가 (짧은 ɪ와 비음 조합, 줄 끝의 oo와 약한 -ing) (#100, #101)

## 2026-12-25

### spectro-maestro
- Fixed `vocal-check` stopping with an IndexError after `vocal-try` in the same output folder (#94)
- Fixed `vocal-check` showing the `ROUGH` marks of another section with the same number of lines (#94)
- Changed `vocal-try` to save its reports in a separate file for each candidate (#94)
- Added a checking step that looks at key words, risky words and other suspicious words in a close-up of the waveform and spectrogram (#94)
- Added lyric and checking guidance on stress that is too strong or too weak (#94)
- Added playback of the user's samples and recordings through the new `sample` patch engine (#95)
- Added guidance on using the user's samples, SoundFonts and plug-ins (context, purpose, placement, usage terms) (#95)
- Added the conversion of sample tracks to AudioFileProcessor tracks in the LMMS export (#95)
- Fixed drum tracks with more than one pitch playing 9 semitones low in the LMMS export (#95)

* 같은 출력 폴더의 `vocal-try` 실행 후 `vocal-check`가 IndexError로 중단되는 오류 수정 (#94)
* `vocal-check`가 줄 수가 같은 다른 섹션의 `ROUGH` 표시를 출력하는 오류 수정 (#94)
* `vocal-try` 보고 파일의 저장 방식을 후보별 별도 파일로 변경 (#94)
* 핵심 단어, 위험 단어, 그 밖의 의심 단어의 파형과 스펙트로그램 확대 확인 단계 추가 (#94)
* 과하거나 약한 강세에 대한 가사 작성 요령과 점검 지침 추가 (#94)
* 신규 `sample` 패치 엔진을 통한 사용자 샘플과 녹음 파일의 재생 기능 추가 (#95)
* 사용자의 샘플, SoundFont, 플러그인 사용 지침 추가 (맥락 파악, 용도 확인, 배치, 이용 조건) (#95)
* LMMS 내보내기에 샘플 트랙의 AudioFileProcessor 변환 추가 (#95)
* 음높이가 여러 개인 드럼 트랙이 LMMS 내보내기에서 9반음 낮게 재생되는 오류 수정 (#95)

### synth-ventriloquist
- Added review guidance that looks at key words, risky words and other suspicious words in a close-up of the waveform and spectrogram (#94)
- Added lyric and checking guidance on stress that is too strong or too weak (#94)
- Added guidance on using the user's samples, SoundFonts and plug-ins (context, purpose, placement, usage terms) (#95)
- Fixed `pack` including its own output file and earlier zip files in the archive (#95)

* 핵심 단어, 위험 단어, 그 밖의 의심 단어의 파형과 스펙트로그램 확대 확인 지침 추가 (#94)
* 과하거나 약한 강세에 대한 가사 작성 요령과 점검 지침 추가 (#94)
* 사용자의 샘플, SoundFont, 플러그인 사용 지침 추가 (맥락 파악, 용도 확인, 배치, 이용 조건) (#95)
* `pack`의 압축 파일에 결과 파일 자신과 이전 zip 파일이 포함되는 오류 수정 (#95)

## 2026-12-13

### spectro-maestro
- Added a rule that uses the packages and tools `doctor` reports as present and installs only the missing ones (an unfit existing install kept and the required version installed in an isolated environment on a machine that persists) (#92)
- Removed the pyworld version from the install note on the `pkg_resources` import error (#93)

* `doctor`가 보고한 기존 패키지와 도구의 우선 사용 규칙 추가 (누락 항목 한정 설치, 세션 뒤에도 유지되는 환경의 요구 조건 미충족 설치 유지와 격리 환경 설치) (#92)
* `pkg_resources` 불러오기 오류 설치 안내의 pyworld 버전 표기 삭제 (#93)

### synth-ventriloquist
- Added a rule that uses the packages and tools `doctor` reports as present and installs only the missing ones (an unfit existing install kept and the required version installed in an isolated environment on a machine that persists) (#92)
- Removed the pyworld version from the troubleshooting entry on the `pkg_resources` import error in references/setup.md (#93)

* `doctor`가 보고한 기존 패키지와 도구의 우선 사용 규칙 추가 (누락 항목 한정 설치, 세션 뒤에도 유지되는 환경의 요구 조건 미충족 설치 유지와 격리 환경 설치) (#92)
* references/setup.md `pkg_resources` 불러오기 오류 항목의 pyworld 버전 표기 삭제 (#93)

## 2026-10-25

### Common
- Fixed the mix style descriptions and measurement figures in the reference pages to match the five styles in the code and the measurement tables (#82)
- Changed multi-sentence bullets and paragraphs of SKILL.md and the reference pages into sub-bullets with one instruction each (#82)
- Fixed sentences that could be misread and terms that differed between pages in both editions of SKILL.md and the reference pages (#82)
- Changed the default of low-energy sections (bridge, break, breakdown) from removing the kick and bass to a device chosen from the user's instruction, the genre and the song (#84)
- Added the low-energy device and its reason to the planning summary shown to the user (#84)
- Added harmonic rhythm choices and a colour chord option to the harmony guidance (#84)
- Added melody guidance on root endings, asymmetric phrase lengths and off-beats in instrument parts (#84)
- Added one other device compared to the low-energy line of the planning summary (#86)
- Added a rule for reading genre wording that tells apart text stating an action on parts, text listing the remaining parts and text giving only the section name (#86)
- Changed low-energy sections (bridge, break, breakdown) to contrast sections that refresh the ear through rhythm, harmony, timbre or arrangement (#89)
- Added the sparse kick and filtered drums devices to the contrast-section device list (#89)
- Added what each contrast-section device gains and gives up (#89)
- Changed the compared device of the planning summary to a device from a means other than the chosen device's (#89)
- Added a choice step that turns the song's own input into one effect before linking it to a device (#89)
- Changed the kickless default of club form breaks and breakdowns to a device chosen on the same order of grounds (#89)

* 코드의 다섯 가지 스타일과 측정표에 맞게 참조 문서의 믹스 스타일 설명과 측정 수치 수정 (#82)
* 여러 문장이 쌓인 SKILL.md와 참조 문서의 불렛과 문단을 지시 하나씩 담은 하위 불렛으로 변경 (#82)
* 두 판의 SKILL.md와 참조 문서에서 달리 읽힐 수 있는 문장과 문서마다 다른 용어 수정 (#82)
* 저에너지 구간(bridge, break, breakdown)의 킥과 베이스 제거 기본값을 사용자 지시, 장르, 곡 근거에 따른 장치 선택으로 변경 (#84)
* 사용자에게 보여 주는 기획 요약에 저에너지 구간 장치와 근거 추가 (#84)
* 화성 지침에 화성 리듬 선택지와 색채 코드 추가 (#84)
* 근음 종결, 비대칭 프레이즈 길이, 악기 파트 엇박을 다루는 선율 지침 추가 (#84)
* 기획 요약의 저에너지 구간 항목에 비교한 다른 장치 1개 추가 (#86)
* 동작을 적은 문구, 남는 파트를 나열한 문구, 섹션 이름만 적은 문구를 구분하는 장르 문구 해석 기준 추가 (#86)
* 리듬, 화성, 음색, 편성으로 귀를 환기하는 대비 구간으로 저에너지 구간(bridge, break, breakdown)의 명칭 변경 (#89)
* 대비 구간 장치 목록에 성긴 킥과 필터 드럼 추가 (#89)
* 대비 구간 장치마다 얻는 효과와 잃는 효과 추가 (#89)
* 기획 요약의 비교 장치를 고른 장치와 다른 수단의 장치로 변경 (#89)
* 곡 고유 입력을 구간이 맡을 효과 하나로 옮긴 뒤 장치에 연결하는 선택 절차 추가 (#89)
* 클럽 형식 break와 breakdown의 킥 없는 기본값을 같은 근거 순서의 장치 선택으로 변경 (#89)

### spectro-maestro
- Fixed two tables in SKILL.md and references/export.md that were shown as plain text (#82)
- Fixed the measurement notes of references/mixing-qa.md that listed the forward and blended window checks under the backbeat style (#82)
- Removed the "most general" label of the i VI III VII progression in references/composition.md (#84)
- Changed the weak-drop remedy of references/mixing-qa.md to compare the planned energy order with the measured loudness order (#84)
- Added the low-energy device list of references/composition.md to step 1 of SKILL.md and to references/planning.md (#86)
- Changed step 2 of SKILL.md to rewrite the play and energy of the starter's low-energy sections for the planned device (#86)
- Changed song form and club form in references/composition.md to be told apart by whether the structure has a chorus (#86)
- Removed the default energy values of contrast sections from step 2 of SKILL.md and from the device list of references/composition.md (#88, #89)
- Changed references/composition.md so that a contrast section only needs to sit below the chorus and the drop (#89)
- Added a note to step 1 of SKILL.md and to references/composition.md that the song starter of a genre file is not a planning ground (#89)

* SKILL.md와 references/export.md에서 일반 텍스트로 표시되던 표 2개 수정 (#82)
* references/mixing-qa.md에서 백비트 전면 아래에 잘못 놓였던 전면과 융합의 판정 창 검증 기록 수정 (#82)
* references/composition.md의 i VI III VII 진행에 붙어 있던 '가장 범용적' 표시 삭제 (#84)
* 기획 energy 순서와 측정 음량 순서를 대조하도록 references/mixing-qa.md의 드롭 약화 처방 변경 (#84)
* SKILL.md 1단계와 references/planning.md에 references/composition.md의 저에너지 구간 장치 목록 안내 추가 (#86)
* 스타터 저에너지 구간의 play와 energy를 기획한 장치대로 다시 쓰도록 SKILL.md 2단계 변경 (#86)
* chorus 유무로 구분하도록 references/composition.md의 노래 형식과 클럽 형식 정의 변경 (#86)
* SKILL.md 2단계와 references/composition.md 장치 목록의 대비 구간 energy 기본값 삭제 (#88, #89)
* chorus와 drop보다 낮으면 충분하도록 references/composition.md의 대비 구간 energy 기준 변경 (#89)
* 장르 파일의 song 스타터를 기획 근거에서 제외하는 안내를 SKILL.md 1단계와 references/composition.md에 추가 (#89)

### synth-ventriloquist
- Changed the stage 1 planning list of SKILL.md to ask mix style and adherence as separate questions, each with its own default (#82)
- Fixed the GitHub repository step of references/setup.md, which came after the LMMS 1.2.2 download it precedes (#82)
- Changed the visual review of references/visual-qa.md to judge low stripes and drum lines against the parts the plan takes out (#84)
- Added a note to references/composing.md that keeps riff patterns and stab rhythms from overlapping under half-bar chords (#84)
- Changed the section_energy expectation of references/mixing.md to a bridge or breakdown below the chorus or drop (#86)
- Changed references/composing.md so that a bridge need not sit below the verse (#89)

* SKILL.md 1단계 기획 목록의 믹스 스타일과 준수를 기본값이 따로 있는 별도 질문으로 변경 (#82)
* references/setup.md에서 LMMS 1.2.2 내려받기 뒤에 놓였던 GitHub 저장소 연결 단계의 순서 수정 (#82)
* 기획에서 뺀 파트를 기준으로 저역 줄무늬와 드럼 선을 판정하도록 references/visual-qa.md의 시각 검수 변경 (#84)
* 반 마디 코드에서 riff 패턴과 스탭 리듬의 음 겹침을 막는 references/composing.md 주의 문장 추가 (#84)
* 브리지와 브레이크다운이 코러스나 드롭보다 낮은 상태를 기대하도록 references/mixing.md의 section_energy 기준 변경 (#86)
* 브리지가 벌스보다 낮을 필요가 없도록 references/composing.md의 에너지 기준 변경 (#89)

## 2026-10-22

### Common
- Changed the description of each skill to state its purpose without limiting it to electronic music (#80)

* 전자음악 한정 없이 각 스킬의 용도를 설명하도록 description 문구 변경 (#80)

## 2026-10-21

### spectro-maestro
- Fixed the pyworld import that failed without pkg_resources (setuptools 82 or later, or none) and stopped vocal rendering (#76)
- Fixed vocal-check and vocal-try letting a multilingual recognition model guess the language of a track without lang (#76)
- Changed doctor to show the import error of each missing package so that a broken install and an absent one read differently (#78)
- Action needed: install setuptools below 82 where pyworld fails to import with No module named 'pkg_resources' (#78)

* pkg_resources가 없는 환경(setuptools 82 이상 또는 미설치)의 pyworld 불러오기 실패로 보컬 렌더가 중단되는 오류 수정 (#76)
* lang이 없는 트랙의 vocal-check와 vocal-try에서 다국어 인식 모델이 언어를 추정하는 오류 수정 (#76)
* 누락 패키지마다 불러오기 오류 문구를 함께 표시하도록 doctor 출력 변경 (#78)
* pyworld 불러오기가 No module named 'pkg_resources'로 실패하는 환경의 setuptools 82 미만 설치 필요 (#78)

### synth-ventriloquist
- Changed doctor to show the import error of each missing package so that a broken install and an absent one read differently (#78)
- Action needed: install setuptools below 82 where pyworld fails to import with No module named 'pkg_resources' (#78)

* 누락 패키지마다 불러오기 오류 문구를 함께 표시하도록 doctor 출력 변경 (#78)
* pyworld 불러오기가 No module named 'pkg_resources'로 실패하는 환경의 setuptools 82 미만 설치 필요 (#78)

## 2026-10-20

### Common
- Changed Kokoro downloads to a pinned commit that the kokoro_revision setting can replace (#68)
- Added a planning question that sets the reading speed of speech voices to agent-decided, melody-matched or fixed (#69)
- Fixed the lyric lint warning on stressed reduced vowels (#69)
- Fixed three German words (wir, wich, verbums) that the pinned OpenUtau German pack writes with English sounds or cut short (#70)
- Fixed low scores of Japanese and Chinese lines that the recogniser writes in another script (#70)
- Changed syllable counting outside English to join vowels until a line fits its notes (#71)
- Removed the built-in per-language pronunciation tables and non-English carrier words so that the agent supplies the language knowledge (#71)
- Changed the flexible mix style adherence to switch styles without asking (#73)
- Added a flexible-HITL option that asks before switching the mix style (#73)

* kokoro_revision 설정으로 리비전을 선택할 수 있는 Kokoro 고정 커밋 다운로드로 변경 (#68)
* TTS 목소리의 읽기 속도를 에이전트 판단, 멜로디 맞춤, 고정 속도 중에서 선택하는 기획 질문 추가 (#69)
* 강세 위치의 약화 모음에도 가사 린트 경고가 표시되는 오류 수정 (#69)
* 고정 OpenUtau 독일어 팩의 독일어 단어 3개(wir, wich, verbums) 발음 오류 수정 (#70)
* 인식기의 다른 문자 표기로 일본어와 중국어 라인 점수가 낮게 나오는 오류 수정 (#70)
* 영어 외 언어의 음절 수 산정 방식을 라인 음표 수 기준의 인접 모음 병합으로 변경 (#71)
* 언어 지식을 에이전트가 제공하도록 내장 언어별 발음 표 및 영어 외 캐리어 단어 삭제 (#71)
* 유연 준수에서 사용자 확인 없이 믹스 스타일을 전환하도록 변경 (#73)
* 믹스 스타일 전환 전 사용자에게 확인하는 유연-HITL 옵션 추가 (#73)

### spectro-maestro
- Fixed cut model downloads that were kept and reused as broken files (#68)
- Fixed the exposed-note lyric rules that read bright consonant counts as beat weights (#69)

* 다운로드 중단 모델 파일의 보존으로 손상 파일을 반복 사용하는 오류 수정 (#68)
* 노출 음표 가사 규칙이 강한 자음 개수를 박 강세로 해석하는 오류 수정 (#69)

### synth-ventriloquist
- Changed speech-voice lines to read at the pace of their melody (#69)
- Added a phonemes option that sings a line from given IPA or voicebank symbols (#71)

* TTS 목소리 라인의 읽기 속도를 멜로디 속도에 맞추도록 변경 (#69)
* 사용자 지정 IPA 또는 보이스뱅크 기호로 라인을 가창하는 phonemes 옵션 추가 (#71)

## 2026-10-19

### Common
- Added a mix style question to the plan with the forward, balanced, blended, vocal and backbeat presets and an adherence setting (#63)
- Fixed newer DiffSinger exports that stopped at the first line with a missing duration model input (#63)
- Added singing of German, French, Spanish, Italian, Portuguese and Russian words on DiffSinger voicebanks (#67)
- Added a planning question for the recognition model of the vocal checks (#67)
- Added a warning when the opening consonants of a line fall before the song start (#67)
- Fixed European lyrics sung with wrong syllable counts (#67)
- Fixed Brazilian Kokoro voices that read European Portuguese (#67)

* 전면, 균형, 융합, 보컬 전면, 백비트 전면 프리셋 및 준수 수준 설정을 갖춘 믹스 스타일 기획 질문 추가 (#63)
* 최신 DiffSinger 내보내기 모델이 길이 모델 입력 누락으로 첫 라인에서 중단되는 오류 수정 (#63)
* DiffSinger 보이스뱅크의 독일어, 프랑스어, 스페인어, 이탈리아어, 포르투갈어, 러시아어 가창 추가 (#67)
* 보컬 검사용 음성 인식 모델을 묻는 기획 질문 추가 (#67)
* 라인 첫 자음이 곡 시작 전에 놓일 때의 경고 추가 (#67)
* 유럽 언어 가사의 음절 수 오류 수정 (#67)
* 브라질 Kokoro 목소리가 유럽 포르투갈어로 발음하는 오류 수정 (#67)

### spectro-maestro
- Fixed voicebanks whose pitch or variance model lists fewer speakers than the acoustic model (#63)
- Fixed lines whose phonemes entry was written for another engine, which collapsed into one syllable and stopped the render (#66)
- Fixed vocal-try wordings typed in decomposed form that lost their accents (#67)

* 음향 모델보다 피치 또는 분산 모델의 화자 수가 적은 보이스뱅크의 사용 불가 오류 수정 (#63)
* 다른 엔진 기호의 phonemes 항목에 따른 단일 음절 처리로 렌더링이 중단되는 오류 수정 (#66)
* 분해형 입력 vocal-try 문구의 악센트가 누락되는 오류 수정 (#67)

## 2026-10-18

### Common
- Fixed API names, defaults and figures in the skill documents that did not match the toolkit code (#41, #42)
- Added a lyric step that plans new lyrics and reviews user-written lyrics against what the chosen voice sings well (#45, #47)
- Added a lyric tip on short function words that blur on off-beat notes while the match score passes them (#52)
- Added a lyric review from several seats where the rules are silent (#53)
- Added a step that attaches GitHub repositories before using a voicebank repository or downloading the LMMS AppImage (#54)
- Changed voicebank downloads, unpacking and terms-of-use lookup to agent steps so that terms files under any name are found (#54)
- Added the default of the expressiveness setting of the voicebank pitch model with guidance on when to lower it (#56)
- Added lint warnings for clipped line endings and rushed lines (#57)
- Added guidance that takes vocal rhythm from spoken stress (#57)
- Fixed Korean, Japanese, Chinese and Russian lyrics that broke at the text level (#58)
- Fixed doctor stopping before its report on machines without the core packages (#60)

* 툴킷 코드와 맞지 않던 스킬 문서의 API 이름, 기본값, 수치 수정 (#41, #42)
* 목소리별 가창 적합성 기준의 신규 가사 기획 및 사용자 가사 검토 단계 추가 (#45, #47)
* 약박 음표에서 짧은 기능어의 불명확한 발음이 일치 점수를 통과하는 사례의 가사 작성 지침 추가 (#52)
* 규칙 범위 밖의 가사 문제를 여러 관점에서 점검하는 검토 단계 추가 (#53)
* 보이스뱅크 저장소 사용 또는 LMMS AppImage 다운로드 전 GitHub 저장소 연결 단계 추가 (#54)
* 파일 이름과 무관하게 이용 약관 문서를 찾도록 보이스뱅크 다운로드, 압축 해제, 약관 확인을 에이전트 단계로 변경 (#54)
* 보이스뱅크 피치 모델의 expressiveness 기본값 및 하향 조정 시점 안내 추가 (#56)
* 라인 끝 단어 단축 및 음절 과밀의 린트 경고 추가 (#57)
* 말의 강세를 기준으로 보컬 리듬을 정하는 지침 추가 (#57)
* 한국어, 일본어, 중국어, 러시아어 가사의 텍스트 처리 오류 수정 (#58)
* 핵심 패키지 미설치 컴퓨터에서 doctor가 보고 전에 중단되는 오류 수정 (#60)

### spectro-maestro
- Added a step that confirms the full lyrics before any line is sung (#50)
- Changed the planning defaults to list the song file and project JSON as deliverables (#52)
- Changed the default render formats to include ogg (#55)
- Fixed vocal checks that scored non-English lines as weak (#59)

* 가창 렌더링 전 전체 가사의 사용자 승인 단계 추가 (#50)
* 기획 단계 기본 산출물에 곡 파일 및 프로젝트 JSON을 포함하도록 변경 (#52)
* 기본 렌더링 형식에 ogg를 포함하도록 변경 (#55)
* 영어 외 라인을 보컬 검사에서 약한 라인으로 판정하는 오류 수정 (#59)

### synth-ventriloquist
- Changed planning to go ahead with a plan that the user keeps after stating the expected loss of quality once (#48)
- Removed the planning rule that declined lyrics the skill would not write in other contexts (#48)
- Changed the voices offered at planning to the default Kokoro voices af_heart and am_michael (#51)
- Changed the encoder for ogg, mp3 and flac from ffmpeg to soundfile (#55)
- Fixed sung syllables that landed off the beat (#56)
- Fixed hiss that was resynthesized as pitched noise (#56)
- Fixed voicebank renders of the same line that differed within one run (#58)

* 사용자의 기존 기획 유지 시 예상 품질 저하의 1회 고지 후 기획대로 진행하도록 변경 (#48)
* 기획 단계의 가사 내용 거절 규칙 삭제 (#48)
* 기획 단계에서 소개하는 목소리를 Kokoro 기본 목소리 af_heart 및 am_michael로 변경 (#51)
* ogg, mp3, flac 인코딩 도구를 ffmpeg에서 soundfile로 변경 (#55)
* 가창 음절이 박자 위치에서 벗어나는 오류 수정 (#56)
* 마찰음이 유성 잡음으로 재합성되는 오류 수정 (#56)
* 같은 실행 안에서 같은 라인의 보이스뱅크 렌더링 결과가 달라지는 오류 수정 (#58)

## 2026-10-17

### Common
- Added lyric writing guidance for bright consonants, held ee vowels and weak words on exposed notes (#22, #23, #27, #33, #38)
- Added an opt-in body fill for held ee vowels (Style vowel_body) (#24)
- Added a lyric lint for bright consonants, held ee vowels and reduced vowels on exposed notes that runs on every lead line while drafting (#25, #26, #27, #28, #30)
- Added SHA256SUMS.txt files with the checksums of the install packages to each skill folder (#29, #30, #31)
- Added a README note on building a dependency skill with offline-deps-builder where network access is blocked (#34, #35)
- Fixed DiffSinger voicebanks whose acoustic export takes an integer shallow-diffusion depth (#36, #37)

* 노출 음표 위의 강한 자음, 장음 ee 모음, 약한 단어를 다루는 가사 작성 지침 추가 (#22, #23, #27, #33, #38)
* 장음 ee 모음의 중역대를 보강하는 선택형 설정(Style vowel_body) 추가 (#24)
* 강한 자음, 장음 ee 모음, 노출 음표 위의 약화 모음을 가사 초안 단계의 모든 리드 라인에서 검사하는 가사 린트 추가 (#25, #26, #27, #28, #30)
* 스킬 폴더별 설치용 패키지의 체크섬을 담은 SHA256SUMS.txt 파일 추가 (#29, #30, #31)
* 네트워크 차단 환경에서 offline-deps-builder로 의존성 스킬을 생성하는 README 안내 추가 (#34, #35)
* 음향 모델이 정수형 얕은 확산 깊이를 받는 DiffSinger 보이스뱅크의 렌더링 실패 수정 (#36, #37)

### synth-ventriloquist
- Added vocal checks for off-pitch lines, rough or swallowed vowels, stress on weak beats and line endings that still die after repair, covering backing vocals too (#15, #16, #18, #21)
- Changed the vocal strip to drop the de-esser and narrow the duck dip so that speech-voice leads sound brighter (#18)
- Added opt-in settings for a de-esser, bright consonant taming and the width of the duck dip (#19, #20)
- Fixed vocal margin checks that misread the mix (#19)
- Fixed recognition scores that changed between near-identical renders (#19)
- Fixed doubled vocal takes leveled as a second lead when mix roles are guessed from track names (#20)
- Changed vocal timing to follow vowel periodicity so that held words no longer start as a long hiss (#28, #37)

* 음정 이탈, 모음 잡음화, 모음 묻힘, 약박 강세, 보정 후 라인 끝 소실을 백킹 보컬까지 확인하는 보컬 검사 추가 (#15, #16, #18, #21)
* TTS 목소리 리드의 고음역 유지를 위해 기본 보컬 처리를 디에서 제외 및 더킹 대역 축소로 변경 (#18)
* 디에서, 강한 자음 억제, 더킹 대역 폭을 선택할 수 있는 설정 추가 (#19, #20)
* 보컬 여유 검사의 믹스 판독 오류 수정 (#19)
* 거의 같은 렌더링에서 인식 점수가 달라지는 오류 수정 (#19)
* 트랙 이름에 따른 믹스 역할 추정 시 더블 보컬 테이크를 두 번째 리드 레벨로 조정하는 오류 수정 (#20)
* 장음 단어의 긴 마찰음 시작 방지를 위해 라인 타이밍 정렬 기준을 모음 주기성으로 변경 (#28, #37)

## 2026-10-16

### synth-ventriloquist
- Changed songs with vocals to duck the music under sung lead lines by default (#13)
- Changed the vocal ceiling check to judge each section (#13)

* 보컬 포함 곡에서 리드 보컬 구간의 음악 레벨 감쇠를 기본 적용하도록 변경 (#13)
* 보컬 상한 검사를 섹션별로 판정하도록 변경 (#13)

## 2026-10-14

### Common
- Changed the English edition skill names to the Korean edition names (#9)

* 영어판 스킬 이름을 한국어판 스킬 이름과 동일하게 변경 (#9)

### synth-ventriloquist
- Added the GPL license text and DrumSynth preset sources to kit folders, project folders and packs that carry recorded drum hits (#7)
- Added fallbacks for drum kits that the installed LMMS cannot record (#8)
- Fixed the LMMS version read from the official AppImage (#8)

* 녹음 드럼 타격을 담은 킷 폴더, 프로젝트 폴더, 팩에 GPL 라이선스 전문 및 DrumSynth 프리셋 원본 추가 (#7)
* 기존 설치 LMMS의 드럼 킷 녹음 불가 시 대체 절차 추가 (#8)
* 공식 AppImage에서 LMMS 버전을 잘못 인식하는 오류 수정 (#8)

## 2026-10-13

### Common
- Added the first public release with the Korean and English editions of the skills

* 한국어판 및 영어판 스킬을 담은 최초 공개 버전 추가
