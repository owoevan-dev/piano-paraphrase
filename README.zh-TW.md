<p align="center">
  <img src="assets/brand/icon-512.png" alt="" width="104">
</p>

<h1 align="center">piano-paraphrase</h1>

<p align="center">
  <a href="README.md">English</a> ·
  <strong>繁體中文</strong> ·
  <a href="README.zh-CN.md">简体中文</a> ·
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

<p align="center"><strong>你的歌，改成鋼琴獨奏，從樸素到華麗。</strong></p>

piano-paraphrase 會把你的歌改編成鋼琴獨奏。它是 [music-skill](https://github.com/owoevan-dev/music-skill) 的插件，也可以獨立當 [agent skill](https://agentskills.io) 使用；要變成聲音時才需要 music-skill。

給它旋律與和弦，選一個等級（1 最簡單，5 最難），它就會把整首歌改編給兩隻手彈，寫出樂譜、MIDI 檔和一份白話報告。速度很快，這一頁的每首歌在我們的電腦上都不到十秒就改編好。

每個音都來自看得懂的規則，沒有用到音訊模型或神經網路；同一首歌、同樣的設定和種子（seed），寫出來的音都一樣。它先寫一份計畫，一個樂句一行，再照著計畫彈。哪一句不滿意，就改那一行，再彈一次。

> **1.0 之前屬實驗性質。** 選項、計畫檔的格式，以及每個等級寫出的音符，之後都可能改變，喜歡的版本請把檔案留著。檢查依據的是量測出來的手部極限，不能代替鋼琴家：教學、演出或印出來之前，請先在鋼琴上彈過。

https://github.com/user-attachments/assets/292e7509-c865-43c6-911a-1569b7e3efc1

<p align="center">〈Noon Comes Down the Canyon〉整首，等級 5，原曲是樂團編制的獨立搖滾與民謠流行<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-5.mp3">MP3</a> · <a href="examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf">樂譜</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/noon-comes-down-the-canyon.mp3">原曲</a></sub></p>

## 一個等級，或四項分開調

選 1 到 5 的等級最快。同一首歌的同樣四小節，依序是等級 1、3、5：

https://github.com/user-attachments/assets/2fdecf15-ffd2-4dad-af3d-6a1fd4c24226

<p align="center"><sub>完整版 MP3： <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-1.mp3">1</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-3.mp3">3</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-5.mp3">5</a> &nbsp;|&nbsp; 樂譜： <a href="examples/noon-comes-down-the-canyon/setting-1/arrangement.pdf">1</a> · <a href="examples/noon-comes-down-the-canyon/setting-3/arrangement.pdf">3</a> · <a href="examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf">5</a></sub></p>

等級背後是四項設定，每一項也可以單獨調，同樣是 1 到 5：

- **難度**：兩手的負擔有多重，要伸多遠、跑多快。
- **華麗度**：兩手彈得有多滿。它決定左手的伴奏有多豐富，旋律最強的地方用單音、八度還是和弦；超過 4 以後，還決定右手在旋律音之間再彈多少。
- **改編自由度**：加進多少新的小節。3 起可以加結尾；只有旋律的歌，4 起還會加開頭，5 會在中間再加一段。
- **起伏**：小聲和大聲差多少。

## 每首歌有自己的設計

編之前，它先替這首歌回答四個問題，整首照著走，報告會寫出答案和理由。想要別的，直接說，或自己指定：

- **主意**：旋律裡的幾個音，隔一陣子回來一次。可以取自最常回來的那一句、最前面的幾個音，或整首共用的節奏。
- **左手**：同一種伴奏越彈越滿、每種段落換一種伴奏，或跟著原曲的貝斯。
- **強弱**：越來越強、一開始就很強、最高點之前先有一個小高潮，或後半越來越輕。
- **怎麼進入高潮**：停一下、一路推上去，或突然變小聲。

## 試聽

點圖片可以看完整的影片，樂譜會跟著音樂走。

<table>
<tr>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/72de82bf-2dc1-483d-90d3-29a3f5ade4a3"><img src="docs/images/while-the-ink-is-still-wet.jpg" alt="墨未乾時：樂譜中正在彈的一小節"></a><br><b><a href="https://github.com/user-attachments/assets/72de82bf-2dc1-483d-90d3-29a3f5ade4a3">墨未乾時（While the Ink Is Still Wet）</a></b><br>中國風歌曲的最後一段副歌，由旋律與和弦改編，等級 3<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/while-the-ink-is-still-wet-3.mp3">MP3</a> · <a href="examples/while-the-ink-is-still-wet/setting-3/arrangement.pdf">樂譜</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3">原曲</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/6dc26ded-1bd2-4e2c-ae20-5c177b072555"><img src="docs/images/neon-cloverleaf.jpg" alt="Neon Cloverleaf：樂譜中正在彈的一小節"></a><br><b><a href="https://github.com/user-attachments/assets/6dc26ded-1bd2-4e2c-ae20-5c177b072555">Neon Cloverleaf</a></b><br>synthwave，等級 3<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/neon-cloverleaf-3.mp3">MP3</a> · <a href="examples/neon-cloverleaf/setting-3/arrangement.pdf">樂譜</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/neon-cloverleaf.mp3">原曲</a></sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/af0325c7-230d-4ab2-9ae4-06f50eebfaeb"><img src="docs/images/a-braid-of-three-roads.jpg" alt="A Braid of Three Roads：樂譜中正在彈的一小節"></a><br><b><a href="https://github.com/user-attachments/assets/af0325c7-230d-4ab2-9ae4-06f50eebfaeb">A Braid of Three Roads</a></b><br>帶凱爾特色彩的奇幻主題，等級 4<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/a-braid-of-three-roads-4.mp3">MP3</a> · <a href="examples/a-braid-of-three-roads/setting-4/arrangement.pdf">樂譜</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/a-braid-of-three-roads.mp3">原曲</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/e635d653-9bfd-4716-b5e2-32b6190ac4dc"><img src="docs/images/the-haystack-beacons.jpg" alt="The Haystack Beacons：樂譜中正在彈的一小節"></a><br><b><a href="https://github.com/user-attachments/assets/e635d653-9bfd-4716-b5e2-32b6190ac4dc">The Haystack Beacons</a></b><br>完整管弦樂團的預告片配樂，等級 5<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/the-haystack-beacons-5.mp3">MP3</a> · <a href="examples/the-haystack-beacons/setting-5/arrangement.pdf">樂譜</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-haystack-beacons.mp3">原曲</a></sub></td>
</tr>
</table>

每個版本都是一行指令寫出來的，計畫和音符都沒有人動手改過。鋼琴由 music-skill 演奏，用的是 Alexander Holm 的 [Salamander Grand Piano](https://rytmenpinne.wordpress.com/sounds-and-such/salamander-grandpiano/)。五首歌都是 [music-skill](https://github.com/owoevan-dev/music-skill) 的範例。歌曲、所有鋼琴版和錄音都是 [CC0](https://creativecommons.org/publicdomain/zero/1.0/)。樂譜、MIDI 檔、計畫和報告都在 [examples](examples)。

## 它能做什麼

- **讀**：lead sheet、MusicXML、MIDI 和 [music-skill](https://github.com/owoevan-dev/music-skill) 專案。它需要音符，所以不能讀錄音檔。
- **寫**：一份樂譜，有強弱、踏板、圓滑線、和弦記號和指法，可用 MuseScore 或其他打譜軟體開啟；還有兩手的 MIDI 檔。
- **配合彈的人**：照你選的等級，兩手彈不過來的音會省略，從最不重要的開始；旋律以及和弦的低音一定保留。
- **把樂團收進鋼琴**：原曲貝斯的線條、和旋律一起唱的聲部，以及旋律休息時別的樂器接的那一句，也會放進鋼琴，等級越高，放進來的越多。其他的略去，報告會寫明。
- **聽你的要求**：第二段主歌輕一點、高潮前停一下、高潮用八度、副歌左手用搖滾的彈法。喜歡的一句可以鎖住。
- **自己檢查**：旋律完整而且夠突出、手搆得到、低音區清楚、不和旋律相衝、踏板乾淨。有錯會指出是哪幾小節、該怎麼改。
- **執行方式**：當 agent 的 skill、自己下指令，或當 music-skill 的插件。

## 快速開始

1. **安裝。** 在 Claude Code：

   ```
   /plugin marketplace add owoevan-dev/piano-paraphrase
   /plugin install piano-paraphrase@piano-paraphrase
   ```

   在 Codex CLI：先 `codex plugin marketplace add owoevan-dev/piano-paraphrase`，再 `codex plugin add piano-paraphrase@piano-paraphrase`。其他 agent：`npx skills add owoevan-dev/piano-paraphrase`。只需要 Python 3.10 以上。[其他裝法](#install)。
2. **用白話說你要什麼**，附上歌曲的檔案：

   > 把 song.mid 改成鋼琴獨奏，給中等程度的人彈。

   > 第二段主歌輕一點，最後一次副歌照現在這樣保留。

   > 高潮前停一下，左手每種段落換一種彈法。
3. **打開樂譜** `arrangement.musicxml`，用 MuseScore 或其他打譜軟體；或把 MIDI 檔放進 DAW。

## 運作方式

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline.zh-TW-dark.svg">
    <img src="docs/images/pipeline.zh-TW.svg" alt="讀, 計畫, 彈, 檢查, 寫出" width="900">
  </picture>
</p>

<details>
<summary><b>各步驟的細節</b></summary>

- **先設計，再寫計畫。** 先回答上面的四個問題，再寫成計畫，一個樂句一行：旋律怎麼彈（單音、八度、和弦）、左手做什麼、主意在哪裡回來、怎麼接到下一句、音量、速度和踏板，每個選擇都附一句理由。
- **彈得出來的音符。** 一套手的模型（跨度、速度、一個鍵要按多久）決定在這個等級裡什麼放得下；放不下的就拿掉，先拿最不重要的音。旋律音以及和弦的低音一律保留；旋律本身的大跳就算超過這個等級的速度上限，也會保留，報告會寫出有幾次。
- **檢查。** 旋律完整而且聽得到、手搆得到、一個鍵一個音、沒有不該有的空白、低音區清楚、不跟旋律相衝、每個和弦的特徵音都在（爵士和弦連寫出來的延伸音也要在）、旋律夠突出、踏板乾淨。出錯時會指出小節和該怎麼改。
- **81 種手法**，每種一張卡片：適合哪些拍子、等級、速度，出處，以及樂譜裡必須出現哪種音型，才算用到這項手法。

</details>

## 更多內容

<a id="install"></a>

<details>
<summary><b>安裝</b></summary>

只要你的 agent 能執行 Python 3.10 以上就能用，不需要其他東西。

**Claude Code**（推薦）：

```
/plugin marketplace add owoevan-dev/piano-paraphrase
/plugin install piano-paraphrase@piano-paraphrase
```

更新：在 `/plugin` 的 Installed 分頁打開它，選 **Update now**，或在終端機執行 `claude plugin update piano-paraphrase@piano-paraphrase`。

**Codex CLI**：

```
codex plugin marketplace add owoevan-dev/piano-paraphrase
codex plugin add piano-paraphrase@piano-paraphrase
```

更新：先執行 `codex plugin marketplace upgrade piano-paraphrase`，再執行一次 `codex plugin add piano-paraphrase@piano-paraphrase`。

**其他 agent**：`npx skills add owoevan-dev/piano-paraphrase`（更新用 `npx skills update`），或把 `skills/piano-paraphrase` 這個資料夾複製到你的 agent 的 skills 資料夾（Claude Code 是 `~/.claude/skills/`，Codex 是 `~/.codex/skills/`）。

**當成 music-skill 的插件**（0.18 以上），直接用在 music-skill 的專案上。這類插件會以你的權限執行，所以 music-skill 要看到 `--code` 才會啟用它：

```
python <music-skill>/scripts/studio.py plugin add https://github.com/owoevan-dev/piano-paraphrase@<commit id> --config config.json --output config2.json --yes
python <music-skill>/scripts/studio.py plugin enable piano-paraphrase --code --config config2.json --output config3.json
python <music-skill>/scripts/studio.py run piano-paraphrase arrange --project song.json --setting=3 --config config3.json --output out1
```

版本會寫在 `out1/version`。`arrange` 接受下面 `auto` 的選項；沒有專案時用 `--song=`。`build` 用 `--plan=` 指定你改過的計畫。插件在自己的資料夾裡執行，所以每個檔案都要寫完整路徑。

**手動執行**：指令是 `python <skill 資料夾>/scripts/piano.py`（macOS 和 Linux 多半是 `python3`）；在你自己的資料夾裡執行，歌曲和輸出資料夾都在那裡。用 `python <skill 資料夾>/scripts/piano.py doctor` 檢查安裝：它會印出 Python 版本、對照 `MANIFEST.sha256` 核對每個檔案，再實際改編一次範例。

它讀你指定的檔案，只寫進你指定的資料夾（`doctor` 用一個暫存資料夾，用完就刪）、不會蓋掉裡面已有的檔案，也沒有連網的程式：見 [PRIVACY.md](PRIVACY.md)。

</details>

<details>
<summary><b>使用方式</b></summary>

一般的用法是**先自動，再調整**。用安裝包裡附的範例：

```text
python <skill 資料夾>/scripts/piano.py auto  <skill 資料夾>/examples/ink.lead.txt 3 out1
        設計、計畫、音符、檔案和報告（先讀 out1/report.txt，再讀 out1/plan.json）
python <skill 資料夾>/scripts/piano.py auto  <歌曲> 3 out2 --arrival=stop --left=sections
        你指定的照你的，其餘由程式依歌曲決定
python <skill 資料夾>/scripts/piano.py build <歌曲> out1/plan.json out3
        照你改過的計畫重新彈，每一行照寫的彈（手在那裡做不到的手法會讓步，報告會註明）
python <skill 資料夾>/scripts/piano.py auto  <歌曲> 3 out4 --plan=out1/plan.json
        重新自動產生，但保留你標了 "lock": true 的行
```

四個問題各有這些答案：

- `--idea=`（主意）：`returning` 最常回來的那一句的開頭，多半是副歌；`first` 旋律最前面的幾個音；`rhythm` 很多小節共用的節奏。
- `--left=`（左手）：`grow` 同一種伴奏越彈越滿；`sections` 每種段落換一種；`bass` 原曲的貝斯，和弦落在弱拍。
- `--shape=`（強弱）：`rise` 越來越強；`full` 一開始就很強；`two` 先有一個小高潮，靜下來，再到最高點；`thin` 後半越來越輕。
- `--arrival=`（怎麼進入高潮）：`stop` 停一下；`push` 一路推上去；`hush` 先幾乎沒有聲音。

歌做不到的答案會被拒絕，並列出做得到的。想聽別種編法，加 `--seed=2`、`--seed=3`，依序換成這首歌的下一組答案。

每一行只能要求它的手法卡片在計畫的等級（plan.json 開頭的 `floridness`，1 到 5）、這一行的拍子和速度下允許的東西；其他的在彈出任何音之前就會被拒絕，並列出這一行可以改用什麼。要用等級更高的手法，就把 `floridness` 和 `settings.floridness` 一起調高；手的能力則由 `settings.difficulty` 決定；會增加小節的段落（開頭、中間的一段、結尾）看 `settings.freedom`。

自動計畫也會決定曲式：只有一個聲部、長度不到 75 秒的旋律會彈兩到三遍，強弱照上面的答案安排。停在最強處的歌，從 3 起會加結尾；只有旋律的歌，4 起再加開頭，5 起每多彈一遍之前再加一段。這些新的小節都用這首歌的主意寫成。報告的 `form:` 那一行會依彈奏的順序列出歌曲的小節。在 plan.json 裡可以刪掉一行（那幾小節在那裡就不彈；如果再也沒有一行彈到它們，報告會指出來）或加一行。

想自己寫幾小節：`piano.py bars out1 5 6 --as=write` 會把第 5、6 小節印成可以直接改的短格式，改好放進計畫那一行的 `write`，再用 `build` 彈。

每個版本都放進新的資料夾：已經有版本的資料夾不會被覆蓋。`auto --plan` 從舊計畫出發：四個答案和每一行的強弱照舊，除非這次另外勾了，或加了 `--seed`（沒勾過的換成下一組）。`lock` 是給 `auto --plan` 用的；鎖住的行會按它的小節、以及這些小節是第幾次出現來找回（一首彈兩遍的歌，會有兩行小節相同）。新計畫裡沒有位置放的鎖定行會被拒絕，並指出是哪一行。歌曲有其他聲部時，鎖定的行會保留它用過的聲部，用 `build` 彈也一樣。

也可以在自動之前先說想法，寫在一個小檔案裡（`--wishes=wishes.json`）：

```json
{"wishes": [{"where": "peak", "tune": "octaves"}, {"where": "section:verse", "quiet": true}, {"where": "bars:6-9", "left": "rock"}]}
```

- `where`：`all`、`peak`（高潮的每一行）、`section:<名稱>`（叫這個名字的每一段、每一次被彈到的時候，名字後面有沒有數字都算：`section:chorus` 會同時包含 chorus1 和 chorus2；曲子裡第二個同名的段落叫 `<名稱> 2`，第三個叫 `<名稱> 3`，寫上數字就只指那一段），或 `bars:<起>-<迄>`（歌曲的小節，照實際彈的順序數：弱起小節是第 1 小節，MusicXML 樂譜的反覆彈幾次就數幾次；報告的每一行旁邊都會標出來，和印的小節編號不同時也會列出對照）。
- 願望可以要求：`tune`（旋律的處理方式）、`left`（左手的音型）、`quiet`（true）、`strong`（true：比原本安排的更強，各行之間的強弱順序不變）或 `energy`（0 到 1）。同一行有兩個願望時，後面的算數。
- 指不到任何一行的願望、不認得的欄位或名稱，或 0 到 1 以外的 `energy`，會被拒絕，並列出有哪些可選。某一行做不到的願望，報告會逐行說明，並附上原因。

輸出資料夾裡有：
- `report.txt`：英文報告，用詞淺白（讀到了什麼、各項檢查和該怎麼改、願望和鎖定的結果、過程中的修補、曲式、每一行）；`report.json` 有同樣的內容和更多細節。
- `plan.json`：計畫，一句一行。
- `arrangement.mid`：兩手的 MIDI。
- `arrangement.musicxml`：樂譜，可用 MuseScore 或其他打譜軟體開啟。大譜表，有調號、休止符，每手最多兩個聲部；標出強弱、踏板、圓滑線、和弦記號和原曲的段落名稱；需要的地方標指法（`--fingering=all` 除了裝飾音，每個音都標，`--fingering=none` 都不標，`auto` 和 `build` 都能用）。版本裡的每個音都在譜上，寫在讀譜的人預期的位置，和實際彈奏最多差八分之一拍（琶音和弦寫在一起、加上琶音記號；裝飾音寫在它所裝飾的音前面；搖擺的八分音符寫成平均的，0.58 以上會加上 Swing 記號）。
- `arrangement.json`：每個音的資料（裡面的 `row` 從 0 數起；plan.json 和報告從 1 數起）。
- `song.json`：鋼琴版的 music-production 專案。

要聽的話，先裝好 [music-skill](https://github.com/owoevan-dev/music-skill) 0.18 以上（它的 skill 和專案格式都叫 music-production）：

```text
python <skill 資料夾>/scripts/piano.py render out1 --studio=<music-production>/scripts/studio.py --config=<它的 config.json> [--draft]
```

聲音會在 `out1/render/preview.mp3`，旁邊有 `master.wav` 和 `master.flac`（加了 `--draft` 就沒有 FLAC）；music skill 也可能在 `out1` 裡留下一個 `cache` 資料夾。

</details>

<details>
<summary><b>lead sheet 的寫法</b></summary>

一個文字檔：開頭幾行標頭，接著一小節一行，寫和弦和音符。像 `examples/ink.lead.txt` 這樣：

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

- `meter:` 例如 `4/4`、`6/8` 或 `7/8 = 2+2+3`（拍子的分組）；`tempo:` 每分鐘幾個四分音符。兩者也可以寫在小節之間：從下一小節起生效。
- `swing: 0.67` 讓八分音符一長一短：每一對的第一個佔 0.67（0.5 是平均，最多 0.8）。音符照平均的寫。`swing: 0.6 16ths` 則是十六分音符搖擺（6/8 和 12/8 只有十六分音符能搖擺）。也可以寫在小節之間：`swing: 0.5` 之後恢復平均，再寫一次原來那行就又開始搖擺（一首歌只有一種搖擺）。
- `section: <名稱> <小節數>` 為接下來的小節命名。
- 一小節：先寫和弦，接 `|`，再寫音符。小節中間換的和弦寫上它的拍點，以四分音符為單位、從 1 數起：`C G7@3`（6/8 拍裡，`@2.5` 是第四個八分音符）。音符寫音高和以四分音符計的長度（`C5/1.5`，四分音符的三分之一寫 `C5/1/3`）；`r/1` 是休止。一小節可以比拍子少幾拍（尾巴是休止）。最後一個音可以延續過小節線，下一小節在它響的期間寫休止；但在小節結束之後才開始的音或休止會被拒絕，並指出是哪一行。

</details>

<details>
<summary><b>MusicXML 和 MIDI</b></summary>

- 旋律：你用 `--tune=<聲部>` 指定的聲部（MusicXML 可以用 `--tune=P1:2` 只指定其中一條線）；沒指定的話，MusicXML 取有歌詞的那條線；再沒有，就逐小節找音符最像旋律的聲部（名稱是 Melody、Vocal、Lead、主旋律之類的會優先），所以旋律可以在不同聲部之間來回。聲部少的歌大多找得對；旋律在很多樂器之間傳來傳去的大編制，會有一些段落取錯聲部。報告會寫出從哪裡到哪裡是哪個聲部。同時也彈和弦的聲部（例如整首都在同一軌的鋼琴），取不屬於伴奏的最高音。只有一兩個聲部、又沒有歌詞的樂譜，取第一個聲部裡多數小節位在最上面的那條線；它休止的地方，取另一條。只有和弦的檔案通常會被拒絕，並列出有哪些聲部；但和弦的最高音，或和弦持續時移動的聲部（例如低音），也可能被當成旋律，報告會寫出取了哪個聲部。
- 和弦：MusicXML 的和弦記號（`<harmony>`）；MIDI 則取你用 `--chords=<音軌:種類>` 指定的那一串文字事件（種類：`markers`、`lyrics`、`text` 或 `cues`（提示點）），否則取名為 `chords` 或 `harmony` 的音軌，否則取唯一一串含有和弦的文字事件。都沒有的話，就從音符辨認和弦。和弦可能來自兩串文字事件的檔案會被拒絕，並列出是哪兩串。既可能是和弦也可能是段落名稱的文字事件（像 C F G7 C 這樣的短名稱）不會自動採用：如果沒有別的文字事件含有和弦，檔案會被拒絕並指出它，由你用 `--chords=0:cues` 這樣的方式確認。
- music-production 專案（`song.json`）提供它的旋律與和弦；`--tune` 可以指定別的聲部。
- 搖擺：樂譜用 Swing 或 Shuffle 這個字標明（從那裡開始，到 Straight 這個字為止），專案用聲部的 `performance.swing`，MIDI 檔則看反拍（至少十二個）是不是從頭到尾都偏晚。改編的版本兩手都會跟著搖擺。

</details>

<details>
<summary><b>設定</b></summary>

- **1，最簡單**：旋律單音，左手把每個和弦拆成三下彈。左手仍然要移動十度以上，剛學琴的人還是不容易。
- **2，初中級**：旋律單音，有些地方下面多墊一個音；左手把每個和弦拆成四下。
- **3，程度不錯的業餘者**：強的地方旋律用八度，左手是連續的八分音符。
- **4，進階**：左手最滿時是十六分音符（快歌用八分），跨約三個八度。
- **5，最難**：除了安靜的地方，右手在旋律音之間也一直彈，最快到十六分音符；最強的地方旋律用和弦，左手的低音也用八度。

這是自動編的彈法。另外的彈法可以用願望指定，或改計畫的一行：旋律 18 種、左手 29 種、經過句 12 種、銜接 11 種、獨立段落 11 種，從簡單的長音和弦到鎖手奏法（locked hands）、大跳低音（stride）和華彩樂段。每種手法的卡片都寫了它從哪個等級開始使用。

**原曲的其他聲部，以及四個設定**

歌曲除了旋律還有其他聲部時（music-production 專案、有樂團的 MusicXML 或 MIDI），預設會一起用進來。它逐段、逐行讀出每個聲部在做什麼（加倍旋律、第二聲部、有節奏的和弦、長和弦、分解音型、固定音型、獨立的旋律線、貝斯，以及鼓的大鼓、小鼓、過門和重音），再把兩手還有位置放的收進來：左手跟著貝斯時，彈原曲的貝斯線，和弦落在小鼓的位置；2 起，有聲部加倍旋律的地方加八度；3 起，旋律休息時別的樂器接的那一句會彈出來，代替主意。其他的略去，報告會寫明；要用哪一種，可以在計畫那一行的 `parts.set` 指定。每個從聲部來的音，arrangement.json 裡都記下是哪個聲部（整套鼓記成 `drums`）；直接對應到那個聲部某一個音的，也記下是哪一個。`--parts=none` 完全不把這些聲部放進來：原曲的貝斯和鼓只用來引導左手；`--parts=double,comp,drums,bass,counter`（任選）只用指定的幾種。現場彈奏錄下、或經過人性化處理的 MIDI 檔，會照原本想要的拍點改編：每個音放到鄰近的十六分音符或八分三連音上，離得太遠的音保留自己的時間。

```text
python <skill 資料夾>/scripts/piano.py auto  <歌曲> out5                        每個設定都由歌曲估計，各附理由
python <skill 資料夾>/scripts/piano.py auto  <歌曲> 3 out6 --difficulty=2       都用 3，只有難度降到 2，手比較輕鬆
python <skill 資料夾>/scripts/piano.py auto  <歌曲> out7 --preset=5 --form=own  最豐富，照原曲曲式（不加任何段落）
```

四個都是 1.0 到 5.0：

- `--difficulty`（難度）：手的負擔，也就是手部模型的速度和跨度。
- `--floridness`（華麗度）：兩手彈得有多滿。它決定左手的伴奏有多豐富，旋律用單音、八度還是和弦；超過 4 以後，還決定右手在旋律音之間再彈多少。
- `--freedom`（改編自由度）：加進多少新的小節。3 起可以加結尾；只有旋律的歌，4 起還會加開頭，5 起每多彈一遍之前再加一段。
- `--arc`（起伏）：力度範圍多寬。

`--preset=3` 把四個都設成 3，只寫 `3` 也一樣。單獨指定的設定優先；沒給等級也沒用 `--preset` 時，沒指定的由歌曲估計。另外有 `--hand=octave|ninth|tenth`（一手最寬能按的和弦）、`--form=own`（照原曲曲式彈一遍：不加段落，短曲也不重複）和 `--colour=on`（行數最多的段落再次出現時，最多把它的兩個終止式換成三全音代理和弦或小下屬和弦（iv），只在旋律相容的地方；預設關閉）。報告會寫出每個設定和理由、每段一行和每行一句，說明各聲部在那裡做什麼，以及單手仍然彈不過來的地方。同一手的兩個和弦之間，會留下所選難度下手臂移動需要的時間。這個難度的手在某一行彈不來的動作，會換成比較簡單的，報告在那一行註明。

**0.1 的編法**：加 `--design=off`，就不問四個問題，每一行從所有手法裡各挑一種，有樂團的歌要半分鐘到幾分鐘，偶爾十分鐘以上。0.1 做的計畫仍然可以用 `build` 彈。

</details>

<details>
<summary><b>限制</b></summary>

- 它一個音一個音地保留原旋律，不會寫新的旋律。樂器自己的裝飾音不算旋律的音，會略去：樂譜上的倚音，還有 MIDI 檔和 music-skill 專案裡，吹奏、拉弦或演唱的聲部（例如哨笛、提琴）在一個音前面極快帶過、短於 60 毫秒的小音；鋼琴自己彈的快速小音會保留。其他這麼短的音，最多略去每一百個音裡的一個。兩種在報告裡都有數目。
- 它判斷不了一個版本好不好聽。檢查會找出鋼琴家彈不出來、或聽起來像彈錯的地方；其他的要你自己聽過才知道。
- 檔案裡要有旋律，也要有能取得和弦的東西（和弦記號、和弦軌，或能辨認出和弦的音）；沒有的話會被拒絕，並說明原因。
- 從音符找旋律時，有些地方可能取錯聲部，大編制尤其如此，報告有時不會提到：請看報告寫的旋律取自哪個聲部，取錯的地方用 `--tune` 指定正確的聲部。已知的情況如下，之後的版本會修：
  - 旋律和伴奏在同一軌，伴奏和旋律差不多大聲或差不多長：部分伴奏可能被收進旋律。
  - 鋼琴的旋律有一句換到左手、右手在上面彈和弦：那些和弦的最高音會被當成旋律。
  - 旋律在一小節內換樂器兩次以上，那裡可能漏掉一個音。
  - 最開頭或最後由另一個人唱的幾拍，或在另一個聲部開始唱歌詞之前、單獨先唱的聲部，可能被漏掉。
  - 只維持一拍左右的變速，或很短的變速和回速，譜上可能沒有標；整句都在漸慢或漸快時，譜上可能寫成一個固定速度。MIDI 檔照原曲的速度播放。
- 手彈不到的願望或鎖定行，會被拒絕或在報告裡說明原因；提出的要求不會被默默丟掉。
- MusicXML 樂譜的反覆記號和各次結尾（第一房、第二房等）會照著彈完；D.C.、D.S. 和 Coda 的跳躍不會照做：樂譜照寫的順序讀到最後，報告會註明。反覆裡面還有反覆的樂譜會被拒絕，因為各軟體彈的順序不同：請先在樂譜裡把反覆展開，或改用匯出的 MIDI 檔。
- MusicXML 樂譜裡，計畫做的時候 `--tune` 指定的是聲部裡的一條線（例如 `P1:2`），或現在的 `--tune` 指定了一條線，又用新的 `--tune` 沿用舊計畫（`build` 或 `auto --plan`）時：鎖定行或 `tune` 指定了聲部的行，可能改彈這個聲部照新讀法的音，而不是原本的音；這樣換過之後存下的計畫，再換一次 `--tune` 時可能被拒絕。之後的版本會修；在那之前，請用 `auto` 加新的 `--tune` 重做這個版本，不沿用舊計畫。
- 樂譜每手最多兩個聲部，和弦裡的音共用一個時值：MIDI 檔把鍵按得更久的地方（按住不放的分解和弦、在同一隻手的音型下面按住的低音、踏板再次接住的音），樂譜會把那個音
  寫得比較短；在小節裡和弦有一個音先放開的地方，樂譜可能把它寫得和其他音一樣長；任何一個音都可能寫得比實際響的長，最多半拍。
- 它本身不會發出聲音。要把鋼琴版做成音檔，請用 music-skill。
- 只有一段旋律時一兩秒；四五分鐘、有樂團的歌，幾秒到半分鐘，慢的電腦要更久。
- 拍子：手法在 58 種拍子裡驗證過（五到十二個八分音符以二和三分組的每一種分法、每一種分法的 5/4 和 7/4，以及 2/4、3/4、4/4、6/4、2/2、
  3/8）；其他拍子（例如 13/8）只彈旋律，配上持續的和弦。
- 錯誤會以 `ERROR: ...` 顯示，結束代碼 2；沒通過必要檢查的版本仍會寫出並報告，結束代碼 1。`doctor` 發現安裝包和打包時不一樣時，結束代碼 1：請重新複製整個資料夾。任何指令後面加 `--help` 會印出用法。

</details>

## 參與貢獻

發現問題，或聽到不對勁的地方，歡迎開 [issue](https://github.com/owoevan-dev/piano-paraphrase/issues)，用任何語言都可以；做法在 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 授權

程式碼採 [MIT](LICENSE) 授權。手法來自我們自己的鋼琴作品和文獻（每張卡片上都有出處）。部分檢查的界限（銜接時旋律能停多久、衝突能響多久、兩個改編能多相像）、主意多久回來一次，以及在鋼琴聲部裡分辨旋律和伴奏的標準，是在公共領域樂譜上量出來的（CC BY 4.0 的版本，列在 [CREDITS.md](skills/piano-paraphrase/CREDITS.md)）；改編裡沒有用到那些樂譜的任何音符或音型。piano-paraphrase 不會對你做出來的音樂附加任何署名或授權條件。別人的歌，改編後仍受原曲的授權條款約束。
