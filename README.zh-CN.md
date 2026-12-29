<p align="center">
  <img src="assets/brand/icon-512.png" alt="" width="104">
</p>

<h1 align="center">piano-paraphrase</h1>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <strong>简体中文</strong> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md">한국어</a> ·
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

<p align="center"><strong>你的歌，改成钢琴独奏，从朴素到华丽。</strong></p>

piano-paraphrase 会把你的歌改编成钢琴独奏。它是 [music-skill](https://github.com/owoevan-dev/music-skill) 的插件，也可以独立当 [agent skill](https://agentskills.io) 使用；要变成声音时才需要 music-skill。

给它旋律与和弦，选一个等级（1 最简单，5 最难），它就会把整首歌改编给两只手弹，写出乐谱、MIDI 文件和一份用大白话写的报告。速度很快，这一页的每首歌在我们的电脑上都不到十秒就改编好。

每个音都来自看得懂的规则，没有用到音频模型或神经网络；同一首歌、同样的设置和种子（seed），写出来的音都一样。它先写一份计划，一个乐句一行，再照着计划弹。哪一句不满意，就改那一行，再弹一次。

> **1.0 之前属实验性质。** 选项、计划文件的格式，以及每个等级写出的音符，以后都可能改变，喜欢的版本请把文件留好。检查依据的是测量出来的手部极限，不能代替钢琴家：教学、演出或印出来之前，请先在钢琴上弹过。

https://github.com/user-attachments/assets/292e7509-c865-43c6-911a-1569b7e3efc1

<p align="center">〈Noon Comes Down the Canyon〉整首，等级 5，原曲是乐队编制的独立摇滚与民谣流行<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-5.mp3">MP3</a> · <a href="examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf">乐谱</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/noon-comes-down-the-canyon.mp3">原曲</a></sub></p>

## 一个等级，或四项分开调

选 1 到 5 的等级最快。同一首歌的同样四小节，依次是等级 1、3、5：

https://github.com/user-attachments/assets/2fdecf15-ffd2-4dad-af3d-6a1fd4c24226

<p align="center"><sub>完整版 MP3： <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-1.mp3">1</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-3.mp3">3</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-5.mp3">5</a> &nbsp;|&nbsp; 乐谱： <a href="examples/noon-comes-down-the-canyon/setting-1/arrangement.pdf">1</a> · <a href="examples/noon-comes-down-the-canyon/setting-3/arrangement.pdf">3</a> · <a href="examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf">5</a></sub></p>

等级背后是四项设置，每一项也可以单独调，同样是 1 到 5：

- **难度**：两只手的负担有多重，要伸多远、跑多快。
- **华丽度**：两只手弹得有多满。它决定左手的伴奏有多丰富，旋律最强的地方用单音、八度还是和弦；超过 4 以后，还决定右手在旋律音之间再弹多少。
- **改编自由度**：加进多少新的小节。3 起可以加结尾；只有旋律的歌，4 起还会加开头，5 会在中间再加一段。
- **起伏**：小声和大声差多少。

## 每首歌有自己的设计

编之前，它先替这首歌回答四个问题，整首照着走，报告会写出答案和理由。想要别的，直接说，或自己指定：

- **主意**：旋律里的几个音，隔一阵子回来一次。可以取自最常回来的那一句、最前面的几个音，或整首共用的节奏。
- **左手**：同一种伴奏越弹越满、每种段落换一种伴奏，或跟着原曲的贝斯。
- **强弱**：越来越强、一开始就很强、最高点之前先有一个小高潮，或后半越来越轻。
- **怎么进入高潮**：停一下、一路推上去，或突然变小声。

## 试听

点图片可以看完整的视频，乐谱会跟着音乐走。

<table>
<tr>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/72de82bf-2dc1-483d-90d3-29a3f5ade4a3"><img src="docs/images/while-the-ink-is-still-wet.jpg" alt="墨未干时：乐谱中正在弹的一小节"></a><br><b><a href="https://github.com/user-attachments/assets/72de82bf-2dc1-483d-90d3-29a3f5ade4a3">墨未干时（While the Ink Is Still Wet）</a></b><br>中国风歌曲的最后一段副歌，由旋律与和弦改编，等级 3<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/while-the-ink-is-still-wet-3.mp3">MP3</a> · <a href="examples/while-the-ink-is-still-wet/setting-3/arrangement.pdf">乐谱</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3">原曲</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/6dc26ded-1bd2-4e2c-ae20-5c177b072555"><img src="docs/images/neon-cloverleaf.jpg" alt="Neon Cloverleaf：乐谱中正在弹的一小节"></a><br><b><a href="https://github.com/user-attachments/assets/6dc26ded-1bd2-4e2c-ae20-5c177b072555">Neon Cloverleaf</a></b><br>synthwave，等级 3<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/neon-cloverleaf-3.mp3">MP3</a> · <a href="examples/neon-cloverleaf/setting-3/arrangement.pdf">乐谱</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/neon-cloverleaf.mp3">原曲</a></sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/af0325c7-230d-4ab2-9ae4-06f50eebfaeb"><img src="docs/images/a-braid-of-three-roads.jpg" alt="A Braid of Three Roads：乐谱中正在弹的一小节"></a><br><b><a href="https://github.com/user-attachments/assets/af0325c7-230d-4ab2-9ae4-06f50eebfaeb">A Braid of Three Roads</a></b><br>带凯尔特色彩的奇幻主题，等级 4<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/a-braid-of-three-roads-4.mp3">MP3</a> · <a href="examples/a-braid-of-three-roads/setting-4/arrangement.pdf">乐谱</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/a-braid-of-three-roads.mp3">原曲</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/e635d653-9bfd-4716-b5e2-32b6190ac4dc"><img src="docs/images/the-haystack-beacons.jpg" alt="The Haystack Beacons：乐谱中正在弹的一小节"></a><br><b><a href="https://github.com/user-attachments/assets/e635d653-9bfd-4716-b5e2-32b6190ac4dc">The Haystack Beacons</a></b><br>完整管弦乐团的预告片配乐，等级 5<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/the-haystack-beacons-5.mp3">MP3</a> · <a href="examples/the-haystack-beacons/setting-5/arrangement.pdf">乐谱</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-haystack-beacons.mp3">原曲</a></sub></td>
</tr>
</table>

每个版本都是一行命令写出来的，计划和音符都没有人动手改过。钢琴由 music-skill 演奏，用的是 Alexander Holm 的 [Salamander Grand Piano](https://rytmenpinne.wordpress.com/sounds-and-such/salamander-grandpiano/)。五首歌都是 [music-skill](https://github.com/owoevan-dev/music-skill) 的示例。歌曲、所有钢琴版和录音都是 [CC0](https://creativecommons.org/publicdomain/zero/1.0/)。乐谱、MIDI 文件、计划和报告都在 [examples](examples)。

## 它能做什么

- **读**：lead sheet、MusicXML、MIDI 和 [music-skill](https://github.com/owoevan-dev/music-skill) 项目。它需要音符，所以不能读录音文件。
- **写**：一份乐谱，有强弱、踏板、圆滑线、和弦记号和指法，可以用 MuseScore 或其他打谱软件打开；还有两只手的 MIDI 文件。
- **配合弹的人**：照你选的等级，两只手弹不过来的音会省略，从最不重要的开始；旋律以及和弦的低音一定保留。
- **把乐队收进钢琴**：原曲贝斯的线条、和旋律一起唱的声部，以及旋律休息时别的乐器接的那一句，也会放进钢琴，等级越高，放进来的越多。其他的略去，报告会写明。
- **听你的要求**：第二段主歌轻一点、高潮前停一下、高潮用八度、副歌左手用摇滚的弹法。喜欢的一句可以锁住。
- **自己检查**：旋律完整而且够突出、手够得着、低音区清楚、不跟旋律相冲、踏板干净。出错时会指出是哪几小节、该怎么改。
- **运行方式**：当 agent 的 skill、自己输入命令，或当 music-skill 的插件。

## 快速开始

1. **安装。** 在 Claude Code：

   ```
   /plugin marketplace add owoevan-dev/piano-paraphrase
   /plugin install piano-paraphrase@piano-paraphrase
   ```

   在 Codex CLI：先 `codex plugin marketplace add owoevan-dev/piano-paraphrase`，再 `codex plugin add piano-paraphrase@piano-paraphrase`。其他 agent：`npx skills add owoevan-dev/piano-paraphrase`。只需要 Python 3.10 以上。[其他装法](#install)。
2. **用大白话说你要什么**，附上歌曲的文件：

   > 把 song.mid 改成钢琴独奏，给中等程度的人弹。

   > 第二段主歌轻一点，最后一次副歌照现在这样保留。

   > 高潮前停一下，左手每种段落换一种弹法。
3. **打开乐谱** `arrangement.musicxml`，用 MuseScore 或其他打谱软件；或把 MIDI 文件放进 DAW。

## 工作方式

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline.zh-CN-dark.svg">
    <img src="docs/images/pipeline.zh-CN.svg" alt="读, 计划, 弹, 检查, 写出" width="900">
  </picture>
</p>

<details>
<summary><b>各步骤的细节</b></summary>

- **先设计，再写计划。** 先回答上面的四个问题，再写成计划，一个乐句一行：旋律怎么弹（单音、八度、和弦）、左手做什么、主意在哪里回来、怎么接到下一句、音量、速度和踏板，每个选择都附一句理由。
- **弹得出来的音符。** 一套手的模型（跨度、速度、一个键要按多久）决定在这个等级里什么放得下；放不下的就拿掉，先拿最不重要的音。旋律音以及和弦的低音一律保留；旋律本身的大跳就算超过这个等级的速度上限，也会保留，报告会写出有几次。
- **检查。** 旋律完整而且听得到、手够得着、一个键一个音、没有不该有的空白、低音区清楚、不跟旋律相冲、每个和弦的特征音都在（爵士和弦连写出来的延伸音也要在）、旋律够突出、踏板干净。出错时会指出小节和该怎么改。
- **81 种手法**，每种一张卡片：适合哪些拍子、等级、速度，出处，以及乐谱里必须出现哪种音型，才算用到这项手法。

</details>

## 更多内容

<a id="install"></a>

<details>
<summary><b>安装</b></summary>

只要你的 agent 能运行 Python 3.10 以上就能用，不需要其他东西。

**Claude Code**（推荐）：

```
/plugin marketplace add owoevan-dev/piano-paraphrase
/plugin install piano-paraphrase@piano-paraphrase
```

更新：在 `/plugin` 的 Installed 标签页打开它，选 **Update now**，或在终端运行 `claude plugin update piano-paraphrase@piano-paraphrase`。

**Codex CLI**：

```
codex plugin marketplace add owoevan-dev/piano-paraphrase
codex plugin add piano-paraphrase@piano-paraphrase
```

更新：先运行 `codex plugin marketplace upgrade piano-paraphrase`，再运行一次 `codex plugin add piano-paraphrase@piano-paraphrase`。

**其他 agent**：`npx skills add owoevan-dev/piano-paraphrase`（更新用 `npx skills update`），或把 `skills/piano-paraphrase` 这个文件夹复制到你的 agent 的 skills 文件夹（Claude Code 是 `~/.claude/skills/`，Codex 是 `~/.codex/skills/`）。

**当作 music-skill 的插件**（0.18 以上），直接用在 music-skill 的项目上。这类插件会以你的权限运行，所以 music-skill 要看到 `--code` 才会启用它：

```
python <music-skill>/scripts/studio.py plugin add https://github.com/owoevan-dev/piano-paraphrase@<commit id> --config config.json --output config2.json --yes
python <music-skill>/scripts/studio.py plugin enable piano-paraphrase --code --config config2.json --output config3.json
python <music-skill>/scripts/studio.py run piano-paraphrase arrange --project song.json --setting=3 --config config3.json --output out1
```

版本会写在 `out1/version`。`arrange` 接受下面 `auto` 的选项；没有项目时用 `--song=`。`build` 用 `--plan=` 指定你改过的计划。插件在自己的文件夹里运行，所以每个文件都要写完整路径。

**手动运行**：命令是 `python <skill 文件夹>/scripts/piano.py`（macOS 和 Linux 多半是 `python3`）；在你自己的文件夹里运行，歌曲和输出文件夹都在那里。用 `python <skill 文件夹>/scripts/piano.py doctor` 检查安装：它会打印 Python 版本、对照 `MANIFEST.sha256` 核对每个文件，再实际改编一次示例。

它读你指定的文件，只写进你指定的文件夹（`doctor` 用一个临时文件夹，用完就删）、不会覆盖里面已有的文件，也没有联网的代码：见 [PRIVACY.md](PRIVACY.md)。

</details>

<details>
<summary><b>使用</b></summary>

一般的用法是**先自动，再调整**。用安装包里附带的示例：

```text
python <skill 文件夹>/scripts/piano.py auto  <skill 文件夹>/examples/ink.lead.txt 3 out1
        设计、计划、音符、文件和报告（先读 out1/report.txt，再读 out1/plan.json）
python <skill 文件夹>/scripts/piano.py auto  <歌曲> 3 out2 --arrival=stop --left=sections
        你指定的照你的，其余由程序根据歌曲决定
python <skill 文件夹>/scripts/piano.py build <歌曲> out1/plan.json out3
        照你改过的计划重新弹，每一行照写的弹（手在那里做不到的手法会让步，报告会注明）
python <skill 文件夹>/scripts/piano.py auto  <歌曲> 3 out4 --plan=out1/plan.json
        重新自动生成，但保留你标了 "lock": true 的行
```

四个问题各有这些答案：

- `--idea=`（主意）：`returning` 最常回来的那一句的开头，多半是副歌；`first` 旋律最前面的几个音；`rhythm` 很多小节共用的节奏。
- `--left=`（左手）：`grow` 同一种伴奏越弹越满；`sections` 每种段落换一种；`bass` 原曲的贝斯，和弦落在弱拍。
- `--shape=`（强弱）：`rise` 越来越强；`full` 一开始就很强；`two` 先有一个小高潮，静下来，再到最高点；`thin` 后半越来越轻。
- `--arrival=`（怎么进入高潮）：`stop` 停一下；`push` 一路推上去；`hush` 先几乎没有声音。

歌做不到的答案会被拒绝，并列出做得到的。想听别种编法，加 `--seed=2`、`--seed=3`，依次换成这首歌的下一组答案。

每一行只能要求它的手法卡片在计划的等级（plan.json 开头的 `floridness`，1 到 5）、这一行的拍子和速度下允许的东西；其他的在弹出任何音之前就会被拒绝，并列出这一行可以改用什么。要用等级更高的手法，就把 `floridness` 和 `settings.floridness` 一起调高；手的能力则由 `settings.difficulty` 决定；会增加小节的段落（开头、中间的一段、结尾）看 `settings.freedom`。

自动计划也会决定曲式：只有一个声部、长度不到 75 秒的旋律会弹两到三遍，强弱照上面的答案安排。停在最强处的歌，从 3 起会加结尾；只有旋律的歌，4 起再加开头，5 起每多弹一遍之前再加一段。这些新的小节都用这首歌的主意写成。报告的 `form:` 那一行会按弹奏的顺序列出歌曲的小节。在 plan.json 里可以删掉一行（那几小节在那里就不弹；如果再也没有一行弹到它们，报告会指出来）或加一行。

想自己写几小节：`piano.py bars out1 5 6 --as=write` 会把第 5、6 小节打印成可以直接改的短格式，改好放进计划那一行的 `write`，再用 `build` 弹。

每个版本都放进新的文件夹：已经有版本的文件夹不会被覆盖。`auto --plan` 从旧计划出发：四个答案和每一行的强弱照旧，除非这次另外勾选了，或加了 `--seed`（没勾选过的换成下一组）。`lock` 是给 `auto --plan` 用的；锁住的行会按它的小节、以及这些小节是第几次出现来找回（一首弹两遍的歌，会有两行小节相同）。新计划里没有位置放的锁定行会被拒绝，并指出是哪一行。歌曲有其他声部时，锁定的行会保留它用过的声部，用 `build` 弹也一样。

也可以在自动之前先说想法，写在一个小文件里（`--wishes=wishes.json`）：

```json
{"wishes": [{"where": "peak", "tune": "octaves"}, {"where": "section:verse", "quiet": true}, {"where": "bars:6-9", "left": "rock"}]}
```

- `where`：`all`、`peak`（高潮的每一行）、`section:<名称>`（叫这个名字的每一段、每一次被弹到的时候，名字后面有没有数字都算：`section:chorus` 会同时包含 chorus1 和 chorus2；曲子里第二个同名的段落叫 `<名称> 2`，第三个叫 `<名称> 3`，写上数字就只指那一段），或 `bars:<起>-<止>`（歌曲的小节，按实际弹的顺序数：弱起小节是第 1 小节，MusicXML 乐谱的反复弹几次就数几次；报告的每一行旁边都会标出来，和印的小节号不同时也会列出对照）。
- 愿望可以要求：`tune`（旋律的处理方式）、`left`（左手的音型）、`quiet`（true）、`strong`（true：比原本安排的更强，各行之间的强弱顺序不变）或 `energy`（0 到 1）。同一行有两个愿望时，后面的算数。
- 指不到任何一行的愿望、不认识的字段或名称，或 0 到 1 以外的 `energy`，会被拒绝，并列出有哪些可选。某一行做不到的愿望，报告会逐行说明，并附上原因。

输出文件夹里有：
- `report.txt`：英文报告，用词浅白（读到了什么、各项检查和该怎么改、愿望和锁定的结果、过程中的修补、曲式、每一行）；`report.json` 有同样的内容和更多细节。
- `plan.json`：计划，一句一行。
- `arrangement.mid`：两手的 MIDI。
- `arrangement.musicxml`：乐谱，可用 MuseScore 或其他打谱软件打开。大谱表，有调号、休止符，每手最多两个声部；标出强弱、踏板、圆滑线、和弦记号和原曲的段落名称；需要的地方标指法（`--fingering=all` 除了装饰音，每个音都标，`--fingering=none` 都不标，`auto` 和 `build` 都能用）。版本里的每个音都在谱上，写在读谱的人预期的位置，和实际弹奏最多差八分之一拍（琶音和弦写在一起、加上琶音记号；装饰音写在它所装饰的音前面；摇摆的八分音符写成平均的，0.58 以上会加上 Swing 记号）。
- `arrangement.json`：每个音的数据（里面的 `row` 从 0 数起；plan.json 和报告从 1 数起）。
- `song.json`：钢琴版的 music-production 项目。

要听的话，先装好 [music-skill](https://github.com/owoevan-dev/music-skill) 0.18 以上（它的 skill 和项目格式都叫 music-production）：

```text
python <skill 文件夹>/scripts/piano.py render out1 --studio=<music-production>/scripts/studio.py --config=<它的 config.json> [--draft]
```

声音会在 `out1/render/preview.mp3`，旁边有 `master.wav` 和 `master.flac`（加了 `--draft` 就没有 FLAC）；music skill 也可能在 `out1` 里留下一个 `cache` 文件夹。

</details>

<details>
<summary><b>lead sheet 的写法</b></summary>

一个文本文件：开头几行标头，接着一小节一行，写和弦和音符。像 `examples/ink.lead.txt` 这样：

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

- `meter:` 例如 `4/4`、`6/8` 或 `7/8 = 2+2+3`（拍子的分组）；`tempo:` 每分钟几个四分音符。两者也可以写在小节之间：从下一小节起生效。
- `swing: 0.67` 让八分音符一长一短：每一对的第一个占 0.67（0.5 是平均，最多 0.8）。音符照平均的写。`swing: 0.6 16ths` 则是十六分音符摇摆（6/8 和 12/8 只有十六分音符能摇摆）。也可以写在小节之间：`swing: 0.5` 之后恢复平均，再写一次原来那行就又开始摇摆（一首歌只有一种摇摆）。
- `section: <名称> <小节数>` 为接下来的小节命名。
- 一小节：先写和弦，接 `|`，再写音符。小节中间换的和弦写上它的拍点，以四分音符为单位、从 1 数起：`C G7@3`（6/8 拍里，`@2.5` 是第四个八分音符）。音符写音高和以四分音符计的长度（`C5/1.5`，四分音符的三分之一写 `C5/1/3`）；`r/1` 是休止。一小节可以比拍子少几拍（结尾是休止）。最后一个音可以延续过小节线，下一小节在它响的期间写休止；但在小节结束之后才开始的音或休止会被拒绝，并指出是哪一行。

</details>

<details>
<summary><b>MusicXML 和 MIDI</b></summary>

- 旋律：你用 `--tune=<声部>` 指定的声部（MusicXML 可以用 `--tune=P1:2` 只指定其中一条线）；没指定的话，MusicXML 取有歌词的那条线；再没有，就逐小节找音符最像旋律的声部（名称是 Melody、Vocal、Lead、主旋律之类的会优先），所以旋律可以在不同声部之间来回。声部少的歌大多找得对；旋律在很多乐器之间传来传去的大编制，会有一些段落取错声部。报告会写出从哪里到哪里是哪个声部。同时也弹和弦的声部（例如整首都在同一轨的钢琴），取不属于伴奏的最高音。只有一两个声部、又没有歌词的乐谱，取第一个声部里多数小节位于最上面的那条线；它休止的地方，取另一条。只有和弦的文件通常会被拒绝，并列出有哪些声部；但和弦的最高音，或和弦持续时移动的声部（例如低音），也可能被当成旋律，报告会写出取了哪个声部。
- 和弦：MusicXML 的和弦记号（`<harmony>`）；MIDI 则取你用 `--chords=<音轨:种类>` 指定的那一串文本事件（种类：`markers`、`lyrics`、`text` 或 `cues`（提示点）），否则取名为 `chords` 或 `harmony` 的音轨，否则取唯一一串含有和弦的文本事件。都没有的话，就从音符识别和弦。和弦可能来自两串文本事件的文件会被拒绝，并列出是哪两串。既可能是和弦也可能是段落名的文本事件（像 C F G7 C 这样的短名称）不会自动采用：如果没有别的文本事件含有和弦，文件会被拒绝并指出它，由你用 `--chords=0:cues` 这样的方式确认。
- music-production 项目（`song.json`）提供它的旋律与和弦；`--tune` 可以指定别的声部。
- 摇摆：乐谱用 Swing 或 Shuffle 这个词标明（从那里开始，到 Straight 这个词为止），项目用声部的 `performance.swing`，MIDI 文件则看反拍（至少十二个）是不是从头到尾都偏晚。改编的版本两只手都会跟着摇摆。

</details>

<details>
<summary><b>设置</b></summary>

- **1，最简单**：旋律单音，左手把每个和弦拆成三下弹。左手仍然要移动十度以上，刚学琴的人还是不容易。
- **2，初中级**：旋律单音，有些地方下面多垫一个音；左手把每个和弦拆成四下。
- **3，程度不错的业余者**：强的地方旋律用八度，左手是连续的八分音符。
- **4，进阶**：左手最满时是十六分音符（快歌用八分），跨约三个八度。
- **5，最难**：除了安静的地方，右手在旋律音之间也一直弹，最快到十六分音符；最强的地方旋律用和弦，左手的低音也用八度。

这是自动编的弹法。另外的弹法可以用愿望指定，或改计划的一行：旋律 18 种、左手 29 种、经过句 12 种、衔接 11 种、独立段落 11 种，从简单的长音和弦到锁手奏法（locked hands）、大跳低音（stride）和华彩乐段。每种手法的卡片都写了它从哪个等级开始使用。

**原曲的其他声部，以及四个设置**

歌曲除了旋律还有其他声部时（music-production 项目、有乐队的 MusicXML 或 MIDI），默认会一起用进来。它逐段、逐行读出每个声部在做什么（加倍旋律、第二声部、有节奏的和弦、长和弦、分解音型、固定音型、独立的旋律线、贝斯，以及鼓的底鼓、军鼓、过门和重音），再把两只手还有位置放的收进来：左手跟着贝斯时，弹原曲的贝斯线，和弦落在军鼓的位置；2 起，有声部加倍旋律的地方加八度；3 起，旋律休息时别的乐器接的那一句会弹出来，代替主意。其他的略去，报告会写明；要用哪一种，可以在计划那一行的 `parts.set` 指定。每个从声部来的音，arrangement.json 里都记下是哪个声部（整套鼓记成 `drums`）；直接对应到那个声部某一个音的，也记下是哪一个。`--parts=none` 完全不把这些声部放进来：原曲的贝斯和鼓只用来引导左手；`--parts=double,comp,drums,bass,counter`（任选）只用指定的几种。演奏录制或做过人性化处理的 MIDI 文件，会按原本想要的拍点改编：每个音放到邻近的十六分音符或八分三连音上，离得太远的音保留自己的时间。

```text
python <skill 文件夹>/scripts/piano.py auto  <歌曲> out5                        每个设置都由歌曲估计，各附理由
python <skill 文件夹>/scripts/piano.py auto  <歌曲> 3 out6 --difficulty=2       都用 3，只有难度降到 2，手比较轻松
python <skill 文件夹>/scripts/piano.py auto  <歌曲> out7 --preset=5 --form=own  最丰富，按原曲曲式（不加任何段落）
```

四个都是 1.0 到 5.0：

- `--difficulty`（难度）：手的负担，也就是手部模型的速度和跨度。
- `--floridness`（华丽度）：两只手弹得有多满。它决定左手的伴奏有多丰富，旋律用单音、八度还是和弦；超过 4 以后，还决定右手在旋律音之间再弹多少。
- `--freedom`（改编自由度）：加进多少新的小节。3 起可以加结尾；只有旋律的歌，4 起还会加开头，5 起每多弹一遍之前再加一段。
- `--arc`（起伏）：力度范围多宽。

`--preset=3` 把四个都设成 3，只写 `3` 也一样。单独指定的设置优先；没给等级也没用 `--preset` 时，没指定的由歌曲估计。另外有 `--hand=octave|ninth|tenth`（一只手最宽能按的和弦）、`--form=own`（按原曲曲式弹一遍：不加段落，短曲也不重复）和 `--colour=on`（行数最多的段落再次出现时，最多把它的两个终止式换成三全音替代和弦或小下属和弦（iv），只在旋律相容的地方；默认关闭）。报告会写出每个设置和理由、每段一行和每行一句，说明各声部在那里做什么，以及单手仍然弹不过来的地方。同一只手的两个和弦之间，会留下所选难度下手臂移动需要的时间。这个难度的手在某一行弹不来的动作，会换成比较简单的，报告在那一行注明。

**0.1 的编法**：加 `--design=off`，就不问四个问题，每一行从所有手法里各挑一种，有乐队的歌要半分钟到几分钟，偶尔十分钟以上。0.1 做的计划仍然可以用 `build` 弹。

</details>

<details>
<summary><b>限制</b></summary>

- 它一个音一个音地保留原旋律，不会写新的旋律。乐器自己的装饰音不算旋律的音，会略去：乐谱上的倚音，还有 MIDI 文件和 music-skill 项目里，吹奏、拉弦或演唱的声部（例如哨笛、提琴）在一个音前面极快带过、短于 60 毫秒的小音；钢琴自己弹的快速小音会保留。其他这么短的音，最多略去每一百个音里的一个。两种在报告里都有数目。
- 它判断不了一个版本好不好听。检查会找出钢琴家弹不出来、或听起来像弹错的地方；其他的要你自己听过才知道。
- 文件里要有旋律，也要有能取得和弦的东西（和弦记号、和弦轨，或能识别出和弦的音）；没有的话会被拒绝，并说明原因。
- 从音符找旋律时，有些地方可能取错声部，大编制尤其如此，报告有时不会提到：请看报告写的旋律取自哪个声部，取错的地方用 `--tune` 指定正确的声部。已知的情况如下，之后的版本会修：
  - 旋律和伴奏在同一轨，伴奏和旋律差不多响或差不多长：部分伴奏可能被收进旋律。
  - 钢琴的旋律有一句换到左手、右手在上面弹和弦：那些和弦的最高音会被当成旋律。
  - 旋律在一小节内换乐器两次以上，那里可能漏掉一个音。
  - 最开头或最后由另一个人唱的几拍，或在另一个声部开始唱歌词之前、单独先唱的声部，可能被漏掉。
  - 只持续一拍左右的变速，或很短的变速和回速，谱上可能没有标；整句都在渐慢或渐快时，谱上可能写成一个固定速度。MIDI 文件照原曲的速度播放。
- 手弹不到的愿望或锁定行，会被拒绝或在报告里说明原因；提出的要求不会被悄悄丢掉。
- MusicXML 乐谱的反复记号和各次结尾（第一房子、第二房子等）会照着弹完；D.C.、D.S. 和 Coda 的跳跃不会照做：乐谱按写的顺序读到最后，报告会注明。反复里面还有反复的乐谱会被拒绝，因为各软件弹的顺序不同：请先在乐谱里把反复展开，或改用导出的 MIDI 文件。
- MusicXML 乐谱里，计划做的时候 `--tune` 指定的是声部里的一条线（例如 `P1:2`），或现在的 `--tune` 指定了一条线，又用新的 `--tune` 沿用旧计划（`build` 或 `auto --plan`）时：锁定行或 `tune` 指定了声部的行，可能改弹这个声部按新读法的音，而不是原来的音；这样换过之后保存的计划，再换一次 `--tune` 时可能被拒绝。之后的版本会修；在那之前，请用 `auto` 加新的 `--tune` 重做这个版本，不沿用旧计划。
- 乐谱每手最多两个声部，和弦里的音共用一个时值：MIDI 文件把键按得更久的地方（按住不放的分解和弦、在同一只手的音型下面按住的低音、踏板再次接住的音），乐谱会把那个音
  写得比较短；在小节里和弦有一个音先放开的地方，乐谱可能把它写得和其他音一样长；任何一个音都可能写得比实际响的长，最多半拍。
- 它本身不会发出声音。要把钢琴版做成音频文件，请用 music-skill。
- 只有一段旋律时一两秒；四五分钟、有乐队的歌，几秒到半分钟，慢的电脑要更久。
- 拍子：手法在 58 种拍子里验证过（五到十二个八分音符以二和三分组的每一种分法、每一种分法的 5/4 和 7/4，以及 2/4、3/4、4/4、6/4、2/2、
  3/8）；其他拍子（例如 13/8）只弹旋律，配上持续的和弦。
- 错误会以 `ERROR: ...` 显示，退出代码 2；没通过必要检查的版本仍会写出并报告，退出代码 1。`doctor` 发现安装包和打包时不一样时，退出代码 1：请重新复制整个文件夹。任何命令后面加 `--help` 会打印用法。

</details>

## 参与贡献

发现问题，或听到不对劲的地方，欢迎开 [issue](https://github.com/owoevan-dev/piano-paraphrase/issues)，用任何语言都可以；做法在 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 许可

代码采用 [MIT](LICENSE) 许可。手法来自我们自己的钢琴作品和文献（每张卡片上都有出处）。部分检查的界限（衔接时旋律能停多久、冲突能响多久、两个改编能多相像）、主意多久回来一次，以及在钢琴声部里分辨旋律和伴奏的标准，是在公共领域乐谱上量出来的（CC BY 4.0 的版本，列在 [CREDITS.md](skills/piano-paraphrase/CREDITS.md)）；改编里没有用到那些乐谱的任何音符或音型。piano-paraphrase 不会对你做出来的音乐附加任何署名或许可条件。别人的歌，改编后仍受原曲的许可条款约束。
