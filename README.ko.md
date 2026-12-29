<p align="center">
  <img src="assets/brand/icon-512.png" alt="" width="104">
</p>

<h1 align="center">piano-paraphrase</h1>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <strong>한국어</strong> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a>
</p>

<p align="center">
  <a href="https://github.com/owoevan-dev/piano-paraphrase/actions/workflows/tests.yml"><img src="https://github.com/owoevan-dev/piano-paraphrase/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-111111" alt="Licence: MIT"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-111111" alt="Python 3.10 or newer">
</p>

<p align="center"><strong>당신의 노래를 피아노 독주로, 소박한 것부터 화려한 것까지.</strong></p>

piano-paraphrase는 당신의 노래를 피아노 독주로 편곡합니다. [music-skill](https://github.com/owoevan-dev/music-skill)의 플러그인이며, 단독 [agent skill](https://agentskills.io)로도 쓸 수 있습니다. music-skill은 소리로 만들 때만 필요합니다.

선율과 코드를 주고 단계를 고르세요. 1이 가장 쉽고, 5가 가장 어렵습니다. 곡 전체를 두 손으로 칠 수 있게 편곡하고 악보, MIDI 파일, 쉬운 말로 쓴 보고서를 씁니다. 빠릅니다. 이 페이지의 곡은 우리 컴퓨터에서 모두 10초 안에 편곡되었습니다.

음은 모두 읽을 수 있는 규칙에서 나옵니다. 오디오 모델도 신경망도 들어 있지 않으며, 같은 곡, 같은 설정, 같은 시드는 같은 음을 냅니다. 먼저 한 프레이즈에 한 줄씩 계획을 쓰고, 그 계획대로 연주합니다. 마음에 들지 않는 곳이 있으면 그 줄을 고쳐 다시 연주하게 하면 됩니다.

> **1.0 전까지는 실험 단계입니다.** 옵션, 계획의 형식, 각 단계에서 쓰는 음은 앞으로 바뀔 수 있으니, 마음에 드는 버전의 파일은 보관해 두세요. 검사는 측정된 손의 한계를 기준으로 할 뿐 피아니스트를 대신하지 못합니다. 레슨이나 연주, 인쇄에 쓰기 전에 피아노로 직접 쳐 보세요.

## 단계 하나, 또는 설정 네 가지

1에서 5까지의 단계를 고르는 것이 가장 간편합니다. 같은 곡의 같은 네 마디를 1단계, 3단계, 5단계 순서로:

https://github.com/user-attachments/assets/2fdecf15-ffd2-4dad-af3d-6a1fd4c24226

<p align="center"><sub>전체 MP3: <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-1.mp3">1</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-3.mp3">3</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-5.mp3">5</a> &nbsp;|&nbsp; 악보: <a href="examples/noon-comes-down-the-canyon/setting-1/arrangement.pdf">1</a> · <a href="examples/noon-comes-down-the-canyon/setting-3/arrangement.pdf">3</a> · <a href="examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf">5</a></sub></p>

단계 안에는 네 가지 설정이 있고, 하나씩 따로 1에서 5까지 정할 수도 있습니다.

- **난이도**: 손의 부담. 얼마나 멀리 뻗고 얼마나 빨리 움직이는지.
- **화려함**: 양손이 얼마나 많은 음을 치는지. 왼손 반주가 얼마나 풍성해지는지, 가장 센 곳의 선율이 단음인지 옥타브인지 화음인지, 4를 넘으면 오른손이 선율의 음 사이를 얼마나 치는지.
- **자유도**: 새 마디를 얼마나 더하는지. 3부터는 엔딩이 붙을 수 있고, 선율만 있는 곡이면 4부터는 전주도, 5에서는 중간의 간주도 붙을 수 있습니다.
- **기복**: 여린 소리와 센 소리의 폭.

## 곡마다 하나의 설계

편곡하기 전에 그 곡에 대한 네 가지 질문에 답하고, 처음부터 끝까지 그 답을 따릅니다. 답과 이유는 보고서에 적힙니다. 다른 것을 원하면 그렇게 말하거나 직접 고르세요.

- **아이디어**: 이따금 돌아오는, 선율 속의 몇 음. 가장 자주 돌아오는 프레이즈의 첫머리, 선율의 첫 몇 음, 또는 곡 전체가 함께 쓰는 리듬에서 가져옵니다.
- **왼손**: 같은 반주가 점점 두터워지거나, 구간의 종류마다 바뀌거나, 원곡의 베이스를 따릅니다.
- **세기**: 점점 세게, 처음부터 세게, 앞에서 한 번 높아졌다가 정점으로, 또는 후반으로 갈수록 점점 여리게.
- **가장 센 곳으로 들어가는 방법**: 잠시 멈추거나, 위로 달려 올라가거나, 갑자기 조용해집니다.

## 들어 보기

https://github.com/user-attachments/assets/292e7509-c865-43c6-911a-1569b7e3efc1

<p align="center">〈Noon Comes Down the Canyon〉 전곡, 5단계. 원곡은 밴드 편성의 인디 록과 포크 팝<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-5.mp3">MP3</a> · <a href="examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf">악보</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/noon-comes-down-the-canyon.mp3">원곡</a></sub></p>

그림을 누르면 영상을 볼 수 있습니다. 악보가 음악에 맞춰 움직입니다.

<table>
<tr>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/72de82bf-2dc1-483d-90d3-29a3f5ade4a3"><img src="docs/images/while-the-ink-is-still-wet.jpg" alt="While the Ink Is Still Wet: 연주 중인 마디를 표시한 악보"></a><br><b><a href="https://github.com/user-attachments/assets/72de82bf-2dc1-483d-90d3-29a3f5ade4a3">While the Ink Is Still Wet(墨未乾時)</a></b><br>중국풍 노래의 마지막 후렴을 멜로디와 코드로 편곡, 3단계<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/while-the-ink-is-still-wet-3.mp3">MP3</a> · <a href="examples/while-the-ink-is-still-wet/setting-3/arrangement.pdf">악보</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3">원곡</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/6dc26ded-1bd2-4e2c-ae20-5c177b072555"><img src="docs/images/neon-cloverleaf.jpg" alt="Neon Cloverleaf: 연주 중인 마디를 표시한 악보"></a><br><b><a href="https://github.com/user-attachments/assets/6dc26ded-1bd2-4e2c-ae20-5c177b072555">Neon Cloverleaf</a></b><br>신스웨이브, 3단계<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/neon-cloverleaf-3.mp3">MP3</a> · <a href="examples/neon-cloverleaf/setting-3/arrangement.pdf">악보</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/neon-cloverleaf.mp3">원곡</a></sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/af0325c7-230d-4ab2-9ae4-06f50eebfaeb"><img src="docs/images/a-braid-of-three-roads.jpg" alt="A Braid of Three Roads: 연주 중인 마디를 표시한 악보"></a><br><b><a href="https://github.com/user-attachments/assets/af0325c7-230d-4ab2-9ae4-06f50eebfaeb">A Braid of Three Roads</a></b><br>켈트풍의 판타지 테마, 4단계<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/a-braid-of-three-roads-4.mp3">MP3</a> · <a href="examples/a-braid-of-three-roads/setting-4/arrangement.pdf">악보</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/a-braid-of-three-roads.mp3">원곡</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/e635d653-9bfd-4716-b5e2-32b6190ac4dc"><img src="docs/images/the-haystack-beacons.jpg" alt="The Haystack Beacons: 연주 중인 마디를 표시한 악보"></a><br><b><a href="https://github.com/user-attachments/assets/e635d653-9bfd-4716-b5e2-32b6190ac4dc">The Haystack Beacons</a></b><br>풀 오케스트라의 예고편 음악, 5단계<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/the-haystack-beacons-5.mp3">MP3</a> · <a href="examples/the-haystack-beacons/setting-5/arrangement.pdf">악보</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-haystack-beacons.mp3">원곡</a></sub></td>
</tr>
</table>

모든 버전은 명령 하나가 쓴 그대로입니다. 계획의 줄도, 음도 사람이 손대지 않았습니다. 피아노는 music-skill이 Alexander Holm의 [Salamander Grand Piano](https://rytmenpinne.wordpress.com/sounds-and-such/salamander-grandpiano/)로 연주했습니다. 다섯 곡 모두 [music-skill](https://github.com/owoevan-dev/music-skill)의 예제입니다. 곡과 모든 피아노 버전, 녹음은 [CC0](https://creativecommons.org/publicdomain/zero/1.0/)입니다. 악보, MIDI 파일, 계획, 보고서는 [examples](examples)에 있습니다.

## 할 수 있는 일

- **읽기**: 리드 시트, MusicXML, MIDI, [music-skill](https://github.com/owoevan-dev/music-skill) 프로젝트. 음표가 있어야 하므로 녹음은 읽지 못합니다.
- **쓰기**: 셈여림, 페달, 이음줄, 코드 기호, 손가락 번호가 있는 악보(MuseScore 같은 악보 프로그램에서 열 수 있습니다)와 두 손의 MIDI 파일.
- **치는 사람에게 맞추기**: 고른 단계에서 두 손으로 칠 수 없는 음은 가장 덜 중요한 것부터 뺍니다. 선율과 코드의 베이스는 반드시 남깁니다.
- **밴드까지 피아노로**: 원곡 베이스의 선, 선율과 함께 노래하는 파트, 선율이 쉬는 동안 다른 악기가 이어받는 대목도 피아노에 담습니다. 단계가 높을수록 더 많이 담습니다. 나머지는 빼고, 보고서에 적습니다.
- **원하는 대로**: 2절은 더 조용하게, 클라이맥스 앞에서 잠시 멈추고, 클라이맥스는 옥타브로, 후렴의 왼손은 록 스타일로. 마음에 드는 프레이즈는 잠가 둘 수 있습니다.
- **스스로 검사**: 선율이 그대로 남아 앞에 나오는지, 손이 닿는지, 저음역이 맑은지, 선율과 부딪치지 않는지, 페달이 깨끗한지. 잘못은 마디와 고칠 방법과 함께 보여 줍니다.
- **실행 방법**: 에이전트의 스킬로, 직접 명령을 실행해서, 또는 music-skill의 플러그인으로.

## 빠른 시작

1. **설치합니다.** Claude Code에서는:

   ```
   /plugin marketplace add owoevan-dev/piano-paraphrase
   /plugin install piano-paraphrase@piano-paraphrase
   ```

   Codex CLI에서는 `codex plugin marketplace add owoevan-dev/piano-paraphrase`, 이어서 `codex plugin add piano-paraphrase@piano-paraphrase`. 다른 에이전트에서는 `npx skills add owoevan-dev/piano-paraphrase`. Python 3.10 이상만 있으면 됩니다. [다른 방법](#install).
2. **곡 파일과 함께 평범한 말로 부탁합니다**:

   > song.mid를 피아노 독주로 편곡해 줘. 중급자가 칠 수 있게.

   > 2절은 더 조용하게 하고, 마지막 후렴은 지금 그대로 둬.

   > 클라이맥스 앞에서 잠시 멈추고, 왼손은 구간의 종류마다 다르게 해 줘.
3. **악보** `arrangement.musicxml`을 MuseScore 같은 악보 프로그램에서 엽니다. MIDI 파일은 DAW에서 열 수 있습니다.

## 작동 방식

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline.ko-dark.svg">
    <img src="docs/images/pipeline.ko.svg" alt="읽기, 계획, 연주, 검사, 쓰기" width="900">
  </picture>
</p>

<details>
<summary><b>각 과정의 자세한 내용</b></summary>

- **먼저 설계, 그다음 계획.** 위의 네 가지 질문에 답한 뒤, 한 프레이즈에 한 줄씩 계획을 씁니다: 선율을 어떻게 칠지(단음, 옥타브, 화음), 왼손이 무엇을 할지, 아이디어가 어디서 돌아오는지, 다음 줄로 넘어가는 방식, 음량, 템포와 페달, 그리고 각 선택의 이유를 말로.
- **피아니스트가 칠 수 있는 음.** 손의 모델(손이 닿는 범위, 움직이는 속도, 건반을 누르고 있어야 하는 시간)이 고른 단계에서 칠 수 있는 음을 정합니다. 들어가지 않는 것은 가장 덜 중요한 음부터 뺍니다. 선율과 코드의 베이스는 절대 빼지 않습니다. 그 단계의 손에는 너무 빠른 선율 자체의 도약도 남기고, 그 수를 보고서에 적습니다.
- **검사.** 선율이 그대로 들리는지, 손이 닿는지, 한 건반에 한 음, 원치 않는 공백이 없는지, 저음역이 맑은지, 선율과 부딪치지 않는지, 각 코드의 특징음(재즈 코드는 적힌 텐션까지 모두), 선율이 앞에 나오는지, 페달이 깨끗한지. 잘못은 마디와 고칠 방법과 함께 보여 줍니다.
- **81가지 기법**, 기법마다 카드 한 장: 어울리는 박자, 단계, 템포, 출처, 그리고 최종 음 안에 반드시 있어야 인정되는 패턴.

</details>

## 더 보기

<a id="install"></a>

<details>
<summary><b>설치</b></summary>

에이전트가 Python 3.10 이상을 실행할 수 있는 곳이면 어디서나 동작하며, 다른 것은 필요 없습니다.

**Claude Code**(추천):

```
/plugin marketplace add owoevan-dev/piano-paraphrase
/plugin install piano-paraphrase@piano-paraphrase
```

업데이트: `/plugin`의 Installed 탭에서 열어 **Update now**를 고르거나, 셸에서 `claude plugin update piano-paraphrase@piano-paraphrase`를 실행합니다.

**Codex CLI**:

```
codex plugin marketplace add owoevan-dev/piano-paraphrase
codex plugin add piano-paraphrase@piano-paraphrase
```

업데이트: `codex plugin marketplace upgrade piano-paraphrase`를 실행한 뒤 `codex plugin add piano-paraphrase@piano-paraphrase`를 한 번 더 실행합니다.

**다른 에이전트**: `npx skills add owoevan-dev/piano-paraphrase`(업데이트는 `npx skills update`), 또는 `skills/piano-paraphrase` 폴더를 에이전트의 스킬 폴더에 복사합니다(Claude Code는 `~/.claude/skills/`, Codex는 `~/.codex/skills/`).

**music-skill의 플러그인으로**(0.18 이상), music-skill 프로젝트에 바로 씁니다. 이런 플러그인은 당신의 권한으로 실행되므로, music-skill은 `--code`를 붙였을 때만 켭니다:

```
python <music-skill>/scripts/studio.py plugin add https://github.com/owoevan-dev/piano-paraphrase@<commit id> --config config.json --output config2.json --yes
python <music-skill>/scripts/studio.py plugin enable piano-paraphrase --code --config config2.json --output config3.json
python <music-skill>/scripts/studio.py run piano-paraphrase arrange --project song.json --setting=3 --config config3.json --output out1
```

버전은 `out1/version`에 쓰입니다. `arrange`는 아래 `auto`의 옵션을 받으며, 프로젝트가 없을 때는 `--song=`을 씁니다. `build`에는 `--plan=`으로 고친 계획을 줍니다. 플러그인은 자기 폴더에서 실행되므로 파일은 모두 전체 경로로 지정하세요.

**직접 실행**: 명령은 `python <스킬 폴더>/scripts/piano.py`입니다(macOS와 Linux에서는 대개 `python3`). 곡과 출력 폴더가 있는 자기 폴더에서 실행합니다. `python <스킬 폴더>/scripts/piano.py doctor`로 설치를 확인합니다. Python 버전을 보여 주고, 모든 파일을 `MANIFEST.sha256`과 대조하고, 예제를 한 곡 편곡합니다.

지정한 파일을 읽고, 지정한 폴더에만 쓰되(`doctor`는 임시 폴더를 쓰고 끝나면 지웁니다) 거기 있는 파일을 덮어쓰지 않으며, 네트워크에 접속하는 코드가 없습니다: [PRIVACY.md](PRIVACY.md).

</details>

<details>
<summary><b>사용법</b></summary>

보통은 **먼저 자동, 그다음 조정**입니다. 패키지에 들어 있는 예제로:

```text
python <스킬 폴더>/scripts/piano.py auto  <스킬 폴더>/examples/ink.lead.txt 3 out1
        설계, 계획, 음, 파일, 보고서(out1/report.txt를 읽고, 그다음 out1/plan.json)
python <스킬 폴더>/scripts/piano.py auto  <곡> 3 out2 --arrival=stop --left=sections
        고른 것은 그대로 따르고, 나머지는 곡이 정함
python <스킬 폴더>/scripts/piano.py build <곡> out1/plan.json out3
        고친 계획대로, 모든 줄을 쓰인 그대로 다시 연주(그 자리에서 손이 감당하지 못하는 기법은 다른 것으로 바뀌고, 보고서에 적힘)
python <스킬 폴더>/scripts/piano.py auto  <곡> 3 out4 --plan=out1/plan.json
        "lock": true를 단 줄은 남기고 새 자동 계획을 만듦
```

네 가지 질문의 답은 다음과 같습니다:

- `--idea=`(아이디어): `returning` 가장 자주 돌아오는 프레이즈의 첫머리, 대개 후렴; `first` 선율의 첫 몇 음; `rhythm` 많은 마디가 함께 쓰는 리듬.
- `--left=`(왼손): `grow` 같은 반주가 점점 두터워짐; `sections` 구간의 종류마다 하나; `bass` 원곡의 베이스, 화음은 백비트에.
- `--shape=`(세기): `rise` 점점 세게; `full` 처음부터 세게; `two` 앞에서 한 번 높아지고, 조용해졌다가, 그다음 정점; `thin` 후반으로 갈수록 점점 여리게.
- `--arrival=`(가장 센 곳으로 들어가는 방법): `stop` 잠시 멈춤; `push` 달려 올라감; `hush` 그 앞에서 거의 소리가 없어짐.

그 곡에 맞지 않는 답은 거부하고, 쓸 수 있는 답을 보여 줍니다. 다른 편곡을 듣고 싶으면 `--seed=2`, `--seed=3`을 붙이세요. 그 곡의 다음 답 묶음으로 차례로 바뀝니다.

각 줄은 그 기법의 카드가 계획의 단계(plan.json 맨 위의 `floridness`, 1부터 5), 그 줄의 박자와 템포에서 허락하는 것만 요청할 수 있습니다. 그 밖의 것은 음 하나 연주하기 전에 거부되고, 그 줄에서 대신 쓸 수 있는 것이 표시됩니다. 더 높은 단계의 기법을 쓰려면 `floridness`와 `settings.floridness`를 함께 올리세요. 손의 능력은 `settings.difficulty`가, 마디를 더하는 부분(전주, 중간의 대목, 엔딩)은 `settings.freedom`이 정합니다.

자동 계획은 곡의 형식도 정합니다. 한 파트로만 온 75초 미만의 선율은 두세 번 연주되고, 세기는 위의 답을 따릅니다. 가장 센 곳에서 끝나는 곡에는 3부터 엔딩이 붙습니다. 선율만 있는 곡에는 4부터 전주도, 5부터는 선율을 반복할 때마다 그 직전의 간주도 붙습니다. 새 마디는 모두 그 곡의 아이디어로 만듭니다. 보고서의 `form:` 줄은 곡의 마디를 연주하는 순서대로 보여 줍니다. plan.json에서 줄을 지우거나(그 자리에서는 그 마디를 연주하지 않으며, 어느 줄도 연주하지 않게 된 마디는 보고서에 표시됩니다) 더할 수 있습니다.

몇 마디를 직접 쓰려면: `piano.py bars out1 5 6 --as=write`가 5, 6마디를 고치기 쉬운 짧은 형식으로 보여 줍니다. 고친 것을 계획의 그 줄의 `write`에 넣고 `build`로 연주하세요.

모든 버전은 새 폴더에 들어갑니다. 이미 버전이 들어 있는 폴더는 덮어쓰지 않습니다. `auto --plan`은 이전 계획에서 시작합니다. 이번에 새로 고른 것이나 `--seed`를 붙였을 때(고르지 않은 답이 다음 묶음으로 바뀝니다)를 빼면, 네 가지 답과 각 줄의 세기는 그대로 남습니다. `lock`은 `auto --plan`을 위한 것입니다. 잠근 줄은 그 마디와, 그 마디가 몇 번째로 오는지로 다시 찾습니다(두 번 연주하는 곡에는 같은 마디의 줄이 두 개 있습니다). 새 계획에 자리가 없는 잠근 줄은 어느 줄인지 밝히며 거부됩니다. 다른 파트가 있는 곡에서는 잠근 줄이 썼던 파트를 그대로 유지하며, `build`로 연주할 때도 같습니다.

자동 계획 전에 원하는 것을 작은 파일로 말할 수도 있습니다(`--wishes=wishes.json`):

```json
{"wishes": [{"where": "peak", "tune": "octaves"}, {"where": "section:verse", "quiet": true}, {"where": "bars:6-9", "left": "rock"}]}
```

- `where`: `all`, `peak`(클라이맥스의 모든 줄), `section:<이름>`(그 이름의 모든 구간이 연주될 때마다. 이름 뒤에 번호가 있든 없든 마찬가지여서, `section:chorus`는 chorus1과 chorus2를 모두 가리킵니다. 곡 안에서 같은 이름의 두 번째 구간은 `<이름> 2`, 세 번째는 `<이름> 3`이며, 번호까지 쓰면 그 구간만 가리킵니다), 또는 `bars:<처음>-<끝>`(곡의 마디. 치는 순서대로 셉니다. 못갖춘마디가 1번 마디이고, MusicXML 악보의 반복은 칠 때마다 셉니다. 보고서의 각 줄 옆에 표시되며, 인쇄된 마디 번호와 다르면 그 대응도 적힘).
- 바랄 수 있는 것: `tune`(선율 처리), `left`(왼손 형태), `quiet`(true), `strong`(true: 계획보다 강하게, 줄끼리의 세기 순서는 그대로), `energy`(0부터 1). 한 줄에 바람이 둘이면 뒤의 것을 따릅니다.
- 어느 줄도 가리키지 않는 바람, 모르는 키나 이름, 0부터 1 밖의 `energy`는 고를 수 있는 것을 보여 주며 거부됩니다. 반영하지 못한 바람은 보고서에 줄마다 이유와 함께 적힙니다.

출력 폴더에 들어 있는 것:
- `report.txt`: 쉬운 영어로 쓴 보고서(읽어 들인 것, 각 검사와 고칠 방법, 바람과 잠금의 결과, 중간의 수정, 곡의 형식, 각 줄). `report.json`에는 같은 내용과 더 자세한 정보가 있습니다.
- `plan.json`: 계획, 한 프레이즈에 한 줄.
- `arrangement.mid`: 두 손의 MIDI.
- `arrangement.musicxml`: 악보. MuseScore 같은 악보 프로그램으로 엽니다. 큰보표에 조표와 쉼표, 한 손에 성부는 둘까지. 셈여림, 페달, 이음줄, 코드 기호, 원곡의 구간 이름을 적고, 필요한 곳에 손가락 번호를 붙입니다(`--fingering=all`은 꾸밈음을 뺀 모든 음에, `--fingering=none`은 붙이지 않음. `auto`와 `build` 모두에서 쓸 수 있음). 버전의 모든 음이 읽는 사람이 예상하는 자리에 적히며, 실제로 치는 때와의 차이는 많아야 8분의 1박입니다(아르페지오 화음은 기호를 붙여 세로로 모아 적고, 꾸밈음은 꾸미는 음 바로 앞에 적으며, 스윙하는 8분음표는 고르게 적고 0.58 이상이면 Swing 지시를 붙입니다).
- `arrangement.json`: 모든 음의 데이터(그 안의 `row`는 0부터 셉니다. plan.json과 보고서는 1부터).
- `song.json`: 피아노 버전의 music-production 프로젝트.

들어 보려면 [music-skill](https://github.com/owoevan-dev/music-skill) 0.18 이상을 설치해 둡니다(그 스킬도 프로젝트 형식도 이름이 music-production입니다):

```text
python <스킬 폴더>/scripts/piano.py render out1 --studio=<music-production>/scripts/studio.py --config=<그 config.json> [--draft]
```

소리는 `out1/render/preview.mp3`에 생기고, 옆에 `master.wav`와 `master.flac`이 있습니다(`--draft`를 쓰면 FLAC은 없습니다). music 스킬이 `out1`에 `cache` 폴더를 남길 수도 있습니다.

</details>

<details>
<summary><b>리드 시트 쓰는 법</b></summary>

텍스트 파일입니다. 머리글 몇 줄 다음에 한 마디에 한 줄씩 코드와 음을 씁니다. `examples/ink.lead.txt`처럼:

```text
title: While the Ink Is Still Wet (the last chorus)
meter: 4/4
tempo: 85
section: chorus 4
Dmaj13          | B4/1.5 F#5/1.5 A5/2
A/C#            | r/1 F#5/.5 E5/.5 C#5/1.5
Bm11            | A4/1 B4/.5 E5/1.5 F#5/1.5
E9sus4 E7@3     | r/.5 A5/.5 F#5/.5 E5/.5 C#5/.5 B4/1
```

- `meter:`는 `4/4`, `6/8`, `7/8 = 2+2+3`(박의 묶음) 등. `tempo:`는 1분에 4분음표 몇 개인지. 둘 다 마디 사이에 쓸 수도 있으며, 다음 마디부터 적용됩니다.
- `swing: 0.67`은 8분음표를 길고 짧게 연주합니다. 두 음씩 한 쌍에서 첫 음이 전체 길이의 0.67을 차지합니다(0.5는 고르게, 최대 0.8). 음표는 고르게 적습니다. `swing: 0.6 16ths`는 16분음표를 스윙합니다(6/8과 12/8에서는 16분음표만 스윙할 수 있습니다). 마디 사이에도 쓸 수 있으며, `swing: 0.5` 뒤로는 다시 고르게 되고, 첫 줄을 다시 쓰면 다시 스윙합니다(한 곡의 스윙은 한 가지입니다).
- `section: <이름> <마디 수>`는 뒤따르는 마디에 이름을 붙입니다.
- 한 마디: 코드, `|`, 음 순서로 씁니다. 마디 중간의 코드에는 4분음표 단위로 1부터 센 박을 붙입니다: `C G7@3`(6/8에서 `@2.5`는 네 번째 8분음표). 음은 음높이와 4분음표 단위의 길이(`C5/1.5`, 3분의 1이면 `C5/1/3`), `r/1`은 쉼표입니다. 한 마디를 다 채우지 않아도 됩니다(남은 부분은 쉼이 됩니다). 마지막 음은 마디선을 넘어 울려도 되며, 그동안 다음 마디는 쉽니다. 하지만 마디가 끝난 뒤에 시작하는 음이나 쉼표는 그 줄을 밝히며 거부됩니다.

</details>

<details>
<summary><b>MusicXML과 MIDI</b></summary>

- 선율: `--tune=<파트>`로 지정한 파트(MusicXML에서는 `--tune=P1:2`처럼 그중 한 성부만 지정할 수도 있습니다). 지정이 없으면 MusicXML에서는 가사가 있는 성부. 그것도 없으면 음이 가장 선율다운 파트를 한 마디씩 찾습니다(Melody, Vocal, Lead, 멜로디 같은 이름도 참고합니다). 선율이 한 파트에서 다른 파트로 넘어갔다가 돌아와도 됩니다. 파트가 적은 곡에서는 대체로 맞지만, 선율이 여러 악기를 옮겨 다니는 큰 편곡에서는 일부 대목을 잘못된 파트에서 가져옵니다. 어디부터 어디까지 어느 파트인지 보고서에 적힙니다. 한 트랙에 담긴 피아노처럼 화음도 치는 파트에서는 반주가 아닌 맨 윗음을 씁니다. 가사가 없는 한두 파트짜리 악보에서는 첫 파트의 성부 가운데 맨 위에 놓이는 마디가 가장 많은 것을 쓰고, 그 성부가 쉬는 곳에서는 다른 성부를 씁니다. 화음만 있는 파일은 보통 파트 이름을 밝히며 거부됩니다. 다만 화음의 맨 윗음이나, 화음이 이어지는 동안 움직이는 파트(베이스 등)가 선율로 쓰일 수도 있으며, 그때는 어느 파트를 썼는지 보고서에 적힙니다.
- 코드: MusicXML의 코드 기호(`<harmony>`). MIDI에서는 `--chords=<트랙:종류>`로 지정한 텍스트 이벤트(종류: `markers`, `lyrics`, `text`, `cues`(큐 포인트)), 없으면 `chords`나 `harmony`라는 이름의 트랙, 없으면 코드를 담은 단 하나의 텍스트 이벤트 흐름. 아무것도 없으면 음에서 코드를 알아냅니다. 코드가 두 흐름 어느 쪽에서도 나올 수 있는 파일은 그 둘을 밝히며 거부됩니다. 코드로도 구간 이름으로도 읽힐 수 있는 흐름(C F G7 C 같은 짧은 이름)은 저절로 쓰지 않습니다. 코드를 담은 다른 흐름이 없으면 그 흐름을 밝히며 파일을 거부하니 `--chords=0:cues`처럼 지정해 확인하세요.
- music-production 프로젝트(`song.json`)는 그 선율과 코드를 줍니다. `--tune`으로 다른 파트를 지정할 수 있습니다.
- 스윙: 악보는 Swing이나 Shuffle이라는 말로(거기서부터 Straight라는 말까지), 프로젝트는 파트의 `performance.swing`으로, MIDI 파일은 뒤쪽 8분음표(열두 개 이상)가 처음부터 끝까지 늦는 것으로 나타냅니다. 편곡한 버전도 두 손 모두 스윙합니다.

</details>

<details>
<summary><b>설정</b></summary>

- **1, 가장 쉬움**: 선율은 단음, 왼손은 각 화음을 세 번에 나누어 칩니다. 그래도 왼손이 10도 넘게 움직이므로, 막 배우기 시작한 사람에게는 쉽지 않습니다.
- **2, 중급 초입**: 선율은 단음이고, 군데군데 아래에 한 음을 더합니다. 왼손은 각 화음을 네 번에 나누어 칩니다.
- **3, 실력 있는 아마추어**: 선율이 센 곳은 옥타브, 왼손은 쉬지 않고 이어지는 8분음표.
- **4, 상급자**: 왼손은 가장 두터운 곳에서 16분음표(빠른 곡에서는 8분음표)로, 약 세 옥타브에 걸칩니다.
- **5, 가장 어려움**: 조용한 곳을 빼고는 오른손이 선율의 음 사이도 계속 칩니다(가장 빠를 때 16분음표). 가장 센 곳의 선율은 화음, 왼손의 베이스도 옥타브.

자동으로 편곡할 때는 이렇게 칩니다. 다른 기법은 원하는 바로 지정하거나 계획의 줄을 고쳐서 씁니다. 선율을 놓는 방법 18가지, 왼손 음형 29가지, 경과구 12가지, 연결 11가지, 독립된 대목 11가지로, 단순한 지속 화음부터 양손 블록 코드 주법(locked hands), 스트라이드, 카덴차까지 있습니다. 몇 단계부터 쓰는지는 각 기법의 카드에 적혀 있습니다.

**원곡의 다른 파트, 그리고 하나 대신 네 가지 설정**

선율 외에 다른 파트가 있는 곡(music-production 프로젝트, 밴드 편성의 MusicXML이나 MIDI)은 기본으로 그 파트들도 함께 써서 편곡합니다. 구간마다, 줄마다 각 파트가 무엇을 하는지 읽고(선율 겹치기, 제2성부, 리듬 있는 화음, 지속 화음, 분산 음형, 리프, 독립 선율, 베이스, 드럼의 킥·스네어·필·히트) 두 손에 여유가 있는 만큼 받아들입니다. 왼손이 베이스를 따를 때는 원곡의 베이스 라인을 치고, 화음을 스네어 자리에 놓습니다. 2부터는 파트가 선율을 겹치는 곳에서 옥타브를 더합니다. 3부터는 선율이 쉬는 동안 다른 악기가 연주하는 대목을 아이디어 대신 칩니다. 나머지는 빼고 보고서에 적습니다. 쓰고 싶은 것은 계획의 그 줄의 `parts.set`으로 지정할 수 있습니다. 파트에서 온 모든 음은 arrangement.json에 그 파트가 적히고(드럼 전체는 `drums`), 그 파트의 특정한 음에 해당하면 그 음도 적힙니다. `--parts=none`은 이 파트들을 가져오지 않으며, 원곡의 베이스와 드럼은 왼손의 길잡이로만 쓰입니다. `--parts=double,comp,drums,bass,counter`(아무거나)는 지정한 것만 씁니다. 연주해서 녹음했거나 사람이 친 듯한 흔들림을 더한 MIDI는 의도한 박자 위치로 편곡합니다. 각 음은 가까운 16분음표나 8분 셋잇단음표 자리에 놓고, 크게 벗어난 음은 원래 시각을 그대로 둡니다.

```text
python <스킬 폴더>/scripts/piano.py auto  <곡> out5                        모든 설정을 곡에서 추정, 각각 이유와 함께
python <스킬 폴더>/scripts/piano.py auto  <곡> 3 out6 --difficulty=2       모두 3, 난이도만 2로 낮춰 손을 편하게
python <스킬 폴더>/scripts/piano.py auto  <곡> out7 --preset=5 --form=own  가장 풍성하게, 원곡의 형식대로(아무것도 더하지 않음)
```

네 가지 모두 1.0부터 5.0까지입니다:

- `--difficulty`(난이도): 손의 부담, 곧 손 모델이 움직일 수 있는 속도와 한 손으로 닿을 수 있는 범위.
- `--floridness`(화려함): 양손이 얼마나 많은 음을 치는지. 왼손 반주가 얼마나 풍성해지는지, 선율이 단음인지 옥타브인지 화음인지, 4를 넘으면 오른손이 선율의 음 사이를 얼마나 치는지.
- `--freedom`(자유도): 새 마디를 얼마나 더하는지. 3부터는 엔딩이 붙을 수 있고, 선율만 있는 곡이면 4부터는 전주도, 5부터는 선율을 반복할 때마다 그 직전의 간주도 붙을 수 있습니다.
- `--arc`(기복): 음량의 폭.

`--preset=3`은 네 가지를 모두 3으로 합니다. `3`만 써도 같습니다. 따로 지정한 설정이 우선합니다. 단계도 `--preset`도 주지 않으면, 지정하지 않은 것은 곡에서 추정합니다. 그 밖에 `--hand=octave|ninth|tenth`(한 손으로 잡는 가장 넓은 화음), `--form=own`(원곡의 형식대로 한 번: 아무것도 더하지 않고 짧은 곡도 반복하지 않음), `--colour=on`(줄 수가 가장 많은 구간이 다시 나올 때 그 종지를 최대 두 곳, 선율이 맞는 곳에서만 트라이톤 대리화음이나 서브도미넌트 마이너(iv)로; 기본값은 꺼짐). 보고서에는 각 설정과 그 이유, 구간마다·줄마다 각 파트가 거기서 하는 일, 한 손으로는 아직 다 칠 수 없는 곳이 적힙니다. 같은 손의 두 화음 사이에는 고른 난이도에서 팔이 옮겨 가는 데 필요한 시간을 둡니다. 그 난이도의 손이 어떤 줄에서 칠 수 없는 것은 더 쉬운 것으로 바뀌고, 보고서의 그 줄에 적힙니다.

**0.1의 방식**: `--design=off`를 붙이면 네 가지 질문 없이 줄마다 모든 기법 가운데서 고릅니다. 밴드가 있는 곡은 30초에서 몇 분, 때로는 10분 넘게 걸립니다. 0.1이 만든 계획은 지금도 `build`로 연주할 수 있습니다.

</details>

<details>
<summary><b>한계</b></summary>

- 선율을 한 음 한 음 그대로 지킵니다. 새 선율을 쓰지 않습니다. 악기 자체의 장식음은 선율의 음으로 치지 않고 뺍니다: 악보의 꾸밈음, 그리고 MIDI 파일이나 music-skill 프로젝트에서 불거나 활로 켜거나 노래하는 파트(휘슬, 피들 등)가 다음 음 바로 앞에 넣는 60ms 미만의 음입니다. 피아노 자체의 빠른 음은 남깁니다. 그만큼 짧은 다른 음은 100음에 한 음까지 빠질 수 있습니다. 둘 다 보고서가 수를 알려 줍니다.
- 편곡이 듣기 좋은지는 판단하지 못합니다. 검사가 찾는 것은 피아니스트가 칠 수 없는 곳과 듣는 사람에게 실수로 들릴 곳입니다. 나머지는 직접 들어 보고 판단해야 합니다.
- 파일에는 선율과 코드를 얻을 수 있는 것(코드 기호, 코드 트랙, 코드를 알아낼 수 있는 음)이 있어야 합니다. 없으면 이유와 함께 거부합니다.
- 음표에서 선율을 찾을 때, 특히 큰 편곡에서는 군데군데 다른 파트를 가져올 수 있으며, 보고서에 나오지 않을 때도 있습니다. 보고서가 선율로 적은 파트를 확인하고, 틀렸다면 `--tune`으로 올바른 파트를 지정하세요. 알려진 경우는 다음과 같으며, 이후 버전에서 고칠 예정입니다.
  - 선율과 반주가 한 트랙에 있고, 반주가 선율과 거의 같은 세기나 길이일 때: 반주의 일부가 선율에 들어갈 수 있습니다.
  - 피아노의 선율이 한 프레이즈 동안 왼손으로 옮겨 가고 오른손이 그 위에서 화음을 칠 때: 그 화음의 맨 윗음이 선율로 읽힙니다.
  - 한 마디 안에서 선율이 악기를 두 번 이상 바꿀 때: 거기서 한 음이 빠질 수 있습니다.
  - 곡의 맨 처음이나 끝의 몇 박을 다른 사람이 부를 때, 또는 다른 성부가 가사를 부르기 전에 한 성부만 먼저 부를 때: 그 부분이 빠질 수 있습니다.
  - 한 박 정도만 이어지는 템포 변화나, 짧은 변화와 그 복귀는 악보에 표시되지 않을 수 있습니다. 프레이즈 전체가 점점 느려지거나 빨라질 때는 한 템포로 적힐 수 있습니다. MIDI 파일은 원곡의 템포대로 재생합니다.
- 손으로 칠 수 없는 바람이나 잠근 줄은 거부되거나 이유와 함께 보고됩니다. 요청한 것이 조용히 버려지지 않습니다.
- MusicXML 악보의 도돌이표와 그 괄호(1번 괄호, 2번 괄호 등)는 그대로 칩니다. D.C., D.S., 코다로 건너뛰는 지시는 따르지 않습니다. 악보를 적힌 순서대로 끝까지 읽고, 보고서에 그렇게 적습니다. 도돌이표 안에 다른 도돌이표가 있는 악보는 프로그램마다 연주 순서가 달라 거부됩니다. 먼저 악보에서 반복을 풀어 적거나, 내보낸 MIDI 파일을 쓰세요.
- MusicXML 악보에서, 계획을 만들 때의 `--tune`이 한 파트의 한 성부(`P1:2` 등)를 가리켰거나 지금의 `--tune`이 한 성부를 가리키는데, 새 `--tune`으로 이전 계획을 그대로 쓰면(`build` 또는 `auto --plan`), 잠근 줄이나 `tune`에 파트를 지정한 줄이 원래 음 대신 그 파트를 새로 읽은 음을 칠 수 있습니다. 또 그렇게 바꾼 뒤 저장한 계획은 `--tune`을 다시 바꿀 때 거부될 수 있습니다. 이후 버전에서 고칠 예정입니다. 그때까지는 이전 계획 없이 새 `--tune`을 붙인 `auto`로 그 버전을 다시 만드세요.
- 악보는 한 손에 성부가 둘까지이고, 화음의 음들은 하나의 음가를 함께 씁니다. MIDI 파일이 건반을 더 오래 누르고 있는 곳(누른 채로 두는 분산화음, 같은 손의 음형 아래에서
  유지되는 베이스, 페달이 다시 잡는 음)에서는 악보가 그 음을 더 짧게 적습니다. 마디 안에서 화음의 한 음만 먼저 떼는 곳에서는 악보가 그 음을 다른 음과 같은 길이로 적을 수 있습니다.
  또 어떤 음이든 실제로 울리는 것보다 최대 반 박 길게 적을 수 있습니다.
- 이것 자체는 소리를 내지 않습니다. 버전은 music-skill이 렌더링합니다.
- 선율만 있으면 1~2초입니다. 밴드가 있는 4~5분짜리 곡은 몇 초에서 30초쯤이고, 느린 컴퓨터에서는 더 걸립니다.
- 박자: 기법은 58가지 박자에서 검증되었습니다(8분음표 5~12개를 2와 3으로 나누는 모든 분할, 모든 분할의 5/4와 7/4, 그리고 2/4, 3/4, 4/4, 6/4,
  2/2, 3/8). 그 밖의 박자(13/8 등)에서는 선율만 지속되는 화음 위에서 연주합니다.
- 오류는 `ERROR: ...`로 표시되고 종료 코드는 2입니다. 필수 검사를 통과하지 못한 버전도 쓰고 보고서에 적으며, 종료 코드는 1입니다. `doctor`는 패키지가 빌드했을 때와 다르면 종료 코드 1을 돌려줍니다. 폴더를 다시 복사하세요. 어느 명령 뒤에든 `--help`를 붙이면 사용법이 나옵니다.

</details>

## 참여하기

버그 제보와 들어 본 소감은 [issue](https://github.com/owoevan-dev/piano-paraphrase/issues)로 환영합니다. 어떤 언어로 써도 됩니다. 방법은 [CONTRIBUTING.md](CONTRIBUTING.md)에 있습니다.

## 라이선스

코드는 [MIT](LICENSE) 라이선스입니다. 기법은 우리 자신의 피아노 작품과 문헌(카드마다 출처)에서 왔습니다. 검사에 쓰는 기준값 중 일부(연결에서 선율이 얼마나 기다려도 되는지, 충돌이 얼마나 울려도 되는지, 두 편곡이 얼마나 비슷해도 되는지), 곡의 아이디어가 돌아오는 간격, 피아노 파트에서 선율과 반주를 가려내는 기준은 퍼블릭 도메인 악보(CC BY 4.0 판, [CREDITS.md](skills/piano-paraphrase/CREDITS.md)에 기재)에서 측정했습니다. 편곡에는 그 악보의 음이나 형태를 하나도 쓰지 않습니다. piano-paraphrase는 이것으로 만든 음악에 크레디트나 라이선스 조건을 붙이지 않습니다. 다른 사람의 곡은 편곡한 뒤에도 원곡의 조건을 따릅니다.
