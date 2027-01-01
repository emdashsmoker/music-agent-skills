# music-agent-skills

Agent skills that turn a user request into a finished song through theory-based composition, arrangement, mixing and mastering, revisable by section and by track. Vocals are rendered either by converting synthesized speech voices into singing or from a singing voicebank supplied by the user. Finished songs can also be exported in MIDI, LMMS and DAWproject formats. Every skill is provided as a Korean original with an English translation.

사용자의 요청을 음악 이론에 근거한 작곡, 편곡, 믹싱, 마스터링을 거쳐 섹션 및 트랙 단위로 수정 가능한 곡으로 완성하는 에이전트 스킬 모음입니다. 보컬은 음성 합성 음색의 가창 변환 또는 사용자가 제공한 가창 보이스뱅크로 구현합니다. 완성곡은 MIDI, LMMS, DAWproject 형식으로도 내보낼 수 있습니다. 모든 스킬은 한국어 원본과 영어 번역본으로 제공합니다.

<p align="center">
<img src="assets/readme/studio-chain.png" width="100%" alt="A song plan runs through a drum machine, a synthesizer and a voice, then effects, a mixer and a master, and comes out as audio and project files, automated end to end by an AI agent">
</p>

<details>
<summary><b>English</b></summary>

## Skills

### LMMS-based

- [`synth-ventriloquist`](skills/synth-ventriloquist): Writes an LMMS project and renders every sound through LMMS running without its window. It also analyzes and edits existing LMMS projects (.mmp, .mmpz).

### Non-LMMS

- [`spectro-maestro`](skills/spectro-maestro): Renders a YAML song file with its own Python synthesizer, mixer and mastering chain, so a finished song needs no DAW. It can export the result as audio, MIDI, project JSON, LMMS and DAWproject files.

## Demos

The `demo/` folder of each skill holds the audio (.ogg), the project file and the lyrics of each song.

- [`synth-ventriloquist`](skills/synth-ventriloquist)
    - [Anyway](skills/synth-ventriloquist/demo/anyway): coldwave, 142 BPM, F minor
    - [Fair Weather](skills/synth-ventriloquist/demo/fair_weather): futurepop, 126 BPM, B minor
    - [Second Brain](skills/synth-ventriloquist/demo/second_brain): futurepop, 136 BPM, F minor
- [`spectro-maestro`](skills/spectro-maestro)
    - [Abundance](skills/spectro-maestro/demo/abundance): futurepop, 132 BPM, D minor
    - [Bring Us Your Morning](skills/spectro-maestro/demo/bring_us_your_morning): futurepop, 134 BPM, C minor
    - [Coat by the Door](skills/spectro-maestro/demo/coat_by_the_door): coldwave, 144 BPM, D minor

The project archives of the LMMS demos open in LMMS 1.2 or newer. `HOW_TO_OPEN.txt` inside each archive explains how.

## Installation

Each skill folder holds the install packages, a checksum file, the plugin folders and the demo songs.

```
skills/<skill-name>/
├── <skill-name>-ko.skill         Korean skill package
├── <skill-name>-en.skill         English skill package
├── <skill-name>-ko-plugin.zip    Korean plugin package
├── <skill-name>-en-plugin.zip    English plugin package
├── SHA256SUMS.txt                SHA-256 checksums of the packages
├── ko/                           Korean plugin folder (skill in ko/skills/<skill-name>/)
├── en/                           English plugin folder (skill in en/skills/<skill-name>/)
└── demo/                         demo songs
```

- A `.skill` file is a zip archive of the skill folder. Where only `.zip` uploads are accepted, rename the extension to `.zip`.
- A `-plugin.zip` file installs the skill in harnesses that support plugins. It works in harnesses that follow the [Agent Plugins](https://agent-plugins.org/specification) standard and in Claude.
- The `.skill` file and the `-plugin.zip` file hold the same skill, so install only one of them.
- To install from a folder, download this repository and copy `en/skills/<skill-name>/` into your harness's skills folder. For the Korean edition, copy `ko/skills/<skill-name>/`.
- The Korean and English editions of a skill share one skill name. Install one of the two.
- On claude.ai with access to outside addresses such as GitHub and Hugging Face blocked, or on a closed network, the skills cannot install their dependencies at run time. In that case, use [`offline-deps-builder`](https://github.com/emdashsmoker/biz-agent-skills/tree/main/skills/offline-deps-builder) in an environment with network access to build a dependency skill that holds the required files. Then load the dependency skill together with the original skill. Large dependencies such as LMMS and the vocal models exceed the skill upload limit and are hard to fit in a dependency skill.

### Install commands

The plugin marketplace of this repository lists every skill. The plugin name is `<skill-name>-en` for the English edition and `<skill-name>-ko` for the Korean edition. The commands below install the English edition of `spectro-maestro`. Change the skill name in the commands to install another skill.

Sync the marketplace with the `main` branch, which holds the final merged changes. Other branches can contain experiments and work in progress, and may be unstable.

- Claude Code

  ```bash
  claude plugin marketplace add emdashsmoker/music-agent-skills
  claude plugin install spectro-maestro-en@music-agent-skills
  ```

- ChatGPT (Codex)

  ```bash
  codex plugin marketplace add emdashsmoker/music-agent-skills
  codex plugin add spectro-maestro-en@music-agent-skills
  ```

- GitHub Copilot

  ```bash
  copilot plugin marketplace add emdashsmoker/music-agent-skills
  copilot plugin install spectro-maestro-en@music-agent-skills
  ```

- Antigravity: The last part of the address selects the edition, `en` for English and `ko` for Korean.

  ```bash
  agy plugin install https://github.com/emdashsmoker/music-agent-skills/tree/main/skills/spectro-maestro/en
  ```

### All-skills plugin

The `plugins/` folder holds a plugin that installs every skill together.

```
plugins/
├── music-agent-skills-ko-plugin.zip    Korean edition
├── music-agent-skills-en-plugin.zip    English edition
└── SHA256SUMS.txt                      SHA-256 checksums of the packages
```

## Updates

Changes are recorded in [CHANGELOG.md](CHANGELOG.md).

## Limitations

- Testing used the latest versions of Claude Opus and Claude Fable. Results may differ with other models and environments.
- Testing did not cover every edge case.
- The model uses the example songs bundled in each skill as a reference for edge cases and mixing, so results may come out close to those examples or the demos.
- For results that do not resemble them, add an instruction such as `Do not make it similar to the examples or demos in the skill.` to your request.
- Speech voices turned into singing sound synthetic, and some words may come out mispronounced.
- The terms of each voice model or voicebank also apply to the sung audio. Some allow non-commercial use only.
- Every skill needs a code execution environment and network access.
- Making a song uses a large number of tokens. This is because the model reads the long instructions and reference pages of each stage. The model also checks the measurements and charts of a new render after each fix. A model that supports audio input listens to the render as well, which uses additional tokens. Check the usage limits or token pricing of the service you use before you start.
- `synth-ventriloquist` works where LMMS is installed. The LMMS integration was tested with LMMS 1.2.2 on Linux.

## Disclaimer

The skills come as they are, without any warranty. Correct operation in every environment is not guaranteed. The end user bears responsibility for using the skills and their output.

## License

[AGPL-3.0-or-later](LICENSE). Copyright (C) 2026 Em Dash Smoker.

Each skill carries its own `LICENSE` and third-party notice. Under the output exception, the songs, audio, MIDI and project files you make with a skill are free of AGPL terms. The example songs in each skill's `examples/` folder stay under AGPL-3.0-or-later with the skill.

The demo songs in the `demo/` folders (audio, lyrics and project files) are licensed under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The drum samples in `samples/kit/` inside the LMMS project archives are recordings of LMMS DrumSynth presets and stay under GPL-2.0-or-later.

</details>

<details>
<summary><b>한국어</b></summary>

## 스킬 목록

### LMMS 기반

- [`synth-ventriloquist`](skills/synth-ventriloquist): LMMS 프로젝트를 작성하고 창 없이 실행한 LMMS로 모든 소리를 렌더링합니다. 기존 LMMS 프로젝트(.mmp, .mmpz)의 분석과 편집도 지원합니다.

### 비LMMS 기반

- [`spectro-maestro`](skills/spectro-maestro): YAML 곡 파일을 자체 파이썬 신시사이저, 믹서, 마스터링 체인으로 렌더링해 DAW 없이 완성곡을 만듭니다. 완성곡은 오디오, MIDI, 프로젝트 JSON, LMMS, DAWproject 파일로 내보낼 수 있습니다.

## 데모

스킬 폴더의 `demo/` 폴더에 곡별 음원(.ogg), 프로젝트 파일, 가사가 있습니다.

- [`synth-ventriloquist`](skills/synth-ventriloquist)
    - [Anyway](skills/synth-ventriloquist/demo/anyway): 콜드웨이브, 142 BPM, F 단조
    - [Fair Weather](skills/synth-ventriloquist/demo/fair_weather): 퓨처팝, 126 BPM, B 단조
    - [Second Brain](skills/synth-ventriloquist/demo/second_brain): 퓨처팝, 136 BPM, F 단조
- [`spectro-maestro`](skills/spectro-maestro)
    - [Abundance](skills/spectro-maestro/demo/abundance): 퓨처팝, 132 BPM, D 단조
    - [Bring Us Your Morning](skills/spectro-maestro/demo/bring_us_your_morning): 퓨처팝, 134 BPM, C 단조
    - [Coat by the Door](skills/spectro-maestro/demo/coat_by_the_door): 콜드웨이브, 144 BPM, D 단조

LMMS 데모의 프로젝트 압축 파일은 LMMS 1.2 이상에서 열 수 있습니다. 여는 방법은 압축 파일 안의 `HOW_TO_OPEN.txt`에 있습니다.

## 설치

스킬 폴더마다 설치용 패키지, 체크섬 파일, 플러그인 폴더, 데모 곡이 들어 있습니다.

```
skills/스킬명/
├── 스킬명-ko.skill         한국어판 스킬 패키지
├── 스킬명-en.skill         영어판 스킬 패키지
├── 스킬명-ko-plugin.zip    한국어판 플러그인 패키지
├── 스킬명-en-plugin.zip    영어판 플러그인 패키지
├── SHA256SUMS.txt          설치용 패키지 SHA-256 체크섬
├── ko/                     한국어판 플러그인 폴더 (스킬은 ko/skills/스킬명/에 위치)
├── en/                     영어판 플러그인 폴더 (스킬은 en/skills/스킬명/에 위치)
└── demo/                   데모 곡
```

- `.skill` 파일은 스킬 폴더를 묶은 zip 파일입니다. `.zip` 파일만 업로드할 수 있는 환경에서는 확장자를 `.zip`으로 변경한 후 업로드합니다.
- `-plugin.zip` 파일은 플러그인을 지원하는 하네스에 스킬을 설치할 때 사용합니다. [Agent Plugins](https://agent-plugins.org/specification) 표준을 따르는 하네스와 Claude에서 사용할 수 있습니다.
- `.skill` 파일과 `-plugin.zip` 파일에는 같은 스킬이 들어 있으므로 하나만 설치해야 합니다.
- 폴더로 설치하려면 이 저장소를 내려받아 `ko/skills/스킬명/` 폴더를 하네스의 스킬 폴더에 복사합니다. 영어판은 `en/skills/스킬명/` 폴더를 복사합니다.
- 한국어판과 영어판은 같은 스킬 이름을 사용합니다. 둘 중 하나만 설치해야 합니다.
- GitHub, Hugging Face 등 외부 주소에 대한 접근이 차단된 claude.ai 환경이나 폐쇄망에서는 스킬이 실행 중에 의존성을 설치할 수 없습니다. 이 경우 네트워크를 사용할 수 있는 환경에서 [`offline-deps-builder`](https://github.com/emdashsmoker/biz-agent-skills/tree/main/skills/offline-deps-builder)로 필요한 파일을 포함한 의존성 스킬을 사전에 생성합니다. 생성한 의존성 스킬은 원래 스킬과 함께 로드합니다. 다만 LMMS, 보컬 모델처럼 용량이 큰 의존성은 스킬 업로드 한도를 넘어서 의존성 스킬에 포함하기 어렵습니다.

### 설치 명령어

이 저장소의 플러그인 마켓플레이스에는 모든 스킬이 등록되어 있습니다. 플러그인 이름은 한국어판이 `스킬명-ko`, 영어판이 `스킬명-en`입니다. 아래 명령어는 `spectro-maestro` 한국어판을 설치합니다. 명령어의 스킬명을 변경하면 다른 스킬을 설치할 수 있습니다.

마켓플레이스는 최종 병합된 `main` 브랜치를 기준으로 동기화하는 것을 권장합니다. 다른 브랜치에는 테스트 및 작업 중인 내용이 포함될 수 있으며 작동이 불안정할 수 있습니다.

- Claude Code

  ```bash
  claude plugin marketplace add emdashsmoker/music-agent-skills
  claude plugin install spectro-maestro-ko@music-agent-skills
  ```

- ChatGPT (Codex)

  ```bash
  codex plugin marketplace add emdashsmoker/music-agent-skills
  codex plugin add spectro-maestro-ko@music-agent-skills
  ```

- GitHub Copilot

  ```bash
  copilot plugin marketplace add emdashsmoker/music-agent-skills
  copilot plugin install spectro-maestro-ko@music-agent-skills
  ```

- Antigravity: 주소의 마지막 부분이 `ko`이면 한국어판, `en`이면 영어판을 설치합니다.

  ```bash
  agy plugin install https://github.com/emdashsmoker/music-agent-skills/tree/main/skills/spectro-maestro/ko
  ```

### 전체 스킬 플러그인

`plugins/` 폴더에는 모든 스킬을 함께 설치하는 플러그인이 있습니다.

```
plugins/
├── music-agent-skills-ko-plugin.zip    한국어판
├── music-agent-skills-en-plugin.zip    영어판
└── SHA256SUMS.txt                      설치용 패키지 SHA-256 체크섬
```

## 업데이트

변경 내역은 [CHANGELOG.md](CHANGELOG.md)에 기록합니다.

## 한계

- 테스트는 Claude Opus와 Claude Fable의 최신 버전에서 진행했습니다. 다른 모델과 실행 환경에서는 결과가 달라질 수 있습니다.
- 모든 예외 상황을 테스트하지는 못했습니다.
- 모델은 예외 상황과 믹싱을 처리할 때 스킬에 들어 있는 예제 곡을 기준 자료로 참고합니다. 그래서 결과물이 예제나 데모와 비슷해질 수 있습니다.
- 예제와 다른 결과물이 필요하면 요청 시 `스킬에 들어 있는 예제나 데모와 비슷하게 만들지 마세요` 같은 제외 지시를 함께 포함하기를 권장합니다.
- 음성 합성 목소리로 부른 노래에는 기계음이 섞입니다. 일부 단어는 발음이 부정확할 수 있습니다.
- 음성 모델과 보이스뱅크의 이용 조건은 노래한 오디오에도 적용됩니다. 비상업 전용인 모델도 있습니다.
- 모든 스킬은 코드 실행 환경과 네트워크 연결이 있어야 작동합니다.
- 곡을 완성하는 데 많은 토큰이 소모됩니다. 모델이 단계마다 긴 스킬 지침과 참고 문서를 읽기 때문입니다. 또한 모델은 곡을 수정할 때마다 렌더링 결과의 측정값과 차트를 다시 확인합니다. 오디오 입력을 지원하는 모델은 렌더링 결과의 직접 청취도 수행하므로 토큰이 추가로 소모됩니다. 작업을 시작하기 전에 이용 중인 서비스의 토큰 한도나 요금을 확인하기를 권장합니다.
- `synth-ventriloquist`는 LMMS가 설치된 환경에서 작동합니다. LMMS 연동은 Linux의 LMMS 1.2.2에서 테스트했습니다.

## 면책 고지

이 저장소의 스킬은 어떠한 보증 없이 있는 그대로 제공합니다. 모든 환경에서 정상 작동을 보장하지 않습니다. 스킬 사용과 결과물에 대한 책임은 최종 사용자에게 있습니다.

## 라이선스

[AGPL-3.0-or-later](LICENSE)를 따릅니다. Copyright (C) 2026 Em Dash Smoker.

스킬마다 `LICENSE`와 제3자 고지 파일이 들어 있습니다. 출력물 예외 조항에 따라 스킬로 만든 곡, 오디오, MIDI, 프로젝트 파일은 AGPL 조건 없이 사용할 수 있습니다. 스킬 안의 `examples/` 예제 곡은 스킬과 함께 AGPL-3.0-or-later를 따릅니다.

`demo/` 폴더의 데모 곡(음원, 가사, 프로젝트 파일)은 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/deed.ko)을 따릅니다. LMMS 프로젝트 압축 파일 안의 드럼 샘플(`samples/kit/`)은 LMMS DrumSynth 프리셋의 녹음본이므로 CC BY-NC 4.0 대신 GPL-2.0-or-later를 따릅니다.

</details>

## References

Thanks to the developers and contributors of these projects.

이 프로젝트들의 개발자와 기여자분들께 감사드립니다.

- [LMMS](https://lmms.io)
- [DAWproject](https://github.com/bitwig/dawproject)
- [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M)
- [Piper](https://github.com/OHF-Voice/piper1-gpl)
- [DiffSinger](https://github.com/openvpi/DiffSinger)
- [OpenUtau](https://github.com/stakira/OpenUtau)
- [eSpeak NG](https://github.com/espeak-ng/espeak-ng)
- [WORLD](https://github.com/mmorise/World)
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
