<p align="center">
  <img src="assets/brand/icon-512.png" alt="" width="104">
</p>

<h1 align="center">piano-paraphrase</h1>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <strong>日本語</strong> ·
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

<p align="center"><strong>あなたの歌をピアノ独奏に。素朴なものから華やかなものまで。</strong></p>

piano-paraphrase はあなたの歌をピアノ独奏に編曲します。[music-skill](https://github.com/owoevan-dev/music-skill) のプラグインで、単独の [agent skill](https://agentskills.io) としても使えます。music-skill が必要なのは、音にするときだけです。

旋律とコードを渡し、段階を選んでください。1 がいちばんやさしく、5 がいちばん難しくなります。曲全体を両手のために編曲し、楽譜、MIDI ファイル、わかりやすい言葉のレポートを書き出します。速く動きます。このページの曲は、私たちのパソコンでどれも 10 秒かからずに編曲できました。

音はすべて、読める規則から生まれます。音声モデルもニューラルネットワークも入っていません。同じ曲、同じ設定、同じシードなら、同じ音になります。まず一つのフレーズに一行のプランを書き、それに沿って弾きます。気に入らないところがあれば、その行を書き換えて弾き直せます。

> **1.0 までは実験的な段階です。** オプション、プランの形式、各段階で書かれる音は、今後変わることがあります。気に入った版のファイルは残しておいてください。検査の基準は測定にもとづく手の限界で、ピアニストの代わりにはなりません。レッスンや演奏、印刷に使う前に、ピアノで弾いて確かめてください。

## 一つの段階、または四つの設定

1 から 5 の段階を選ぶのがいちばん手軽です。同じ曲の同じ 4 小節を、段階 1、3、5 の順に：

https://github.com/user-attachments/assets/2fdecf15-ffd2-4dad-af3d-6a1fd4c24226

<p align="center"><sub>全体の MP3： <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-1.mp3">1</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-3.mp3">3</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-5.mp3">5</a> &nbsp;|&nbsp; 楽譜： <a href="examples/noon-comes-down-the-canyon/setting-1/arrangement.pdf">1</a> · <a href="examples/noon-comes-down-the-canyon/setting-3/arrangement.pdf">3</a> · <a href="examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf">5</a></sub></p>

段階の中身は四つの設定で、それぞれを 1 から 5 で別々に決めることもできます。

- **難しさ**：手の負担。どこまで届き、どれだけ速く動くか。
- **華やかさ**：両手で弾く音の厚み。左手の伴奏がどこまで豊かになるか、いちばん強いところの旋律が単音か、オクターブか、和音か、4 を超えると右手が旋律の音のあいだをどれだけ弾くか。
- **自由度**：新しい小節をどれだけ足すか。3 からはエンディングが付くことがあり、旋律だけの曲なら 4 からは前奏も、5 では途中の間奏も付くことがあります。
- **起伏**：弱い音と強い音の幅。

## 曲ごとの設計

編曲の前に、その曲について四つの問いに答え、最初から最後までその答えに従います。答えと理由はレポートに書かれます。違うものがよければ、そう伝えるか、自分で選んでください。

- **アイデア**：ときどき戻ってくる、旋律の中の数音。いちばんよく戻ってくるフレーズの出だし、旋律の最初の数音、または曲全体に共通するリズムから取ります。
- **左手**：同じ伴奏がだんだん厚くなる、セクションの種類ごとに変える、または原曲のベースに沿う。
- **強さ**：だんだん強くなる、最初から強い、手前に一度山を作ってから頂点へ、または後半だんだん弱くなる。
- **いちばん強いところへの入り方**：一度止まる、駆け上がる、または急に静かになる。

## 試聴

https://github.com/user-attachments/assets/292e7509-c865-43c6-911a-1569b7e3efc1

<p align="center">「Noon Comes Down the Canyon」の全曲、段階 5。原曲はバンドのインディーロックとフォークポップ<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-5.mp3">MP3</a> · <a href="examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf">楽譜</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/noon-comes-down-the-canyon.mp3">原曲</a></sub></p>

画像を開くと、動画が見られます。楽譜が音楽に合わせて進みます。

<table>
<tr>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/72de82bf-2dc1-483d-90d3-29a3f5ade4a3"><img src="docs/images/while-the-ink-is-still-wet.jpg" alt="While the Ink Is Still Wet：弾いている小節に印を付けた楽譜"></a><br><b><a href="https://github.com/user-attachments/assets/72de82bf-2dc1-483d-90d3-29a3f5ade4a3">While the Ink Is Still Wet（墨未乾時）</a></b><br>中国風の曲の最後のサビを、メロディとコードから編曲、段階 3<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/while-the-ink-is-still-wet-3.mp3">MP3</a> · <a href="examples/while-the-ink-is-still-wet/setting-3/arrangement.pdf">楽譜</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3">原曲</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/6dc26ded-1bd2-4e2c-ae20-5c177b072555"><img src="docs/images/neon-cloverleaf.jpg" alt="Neon Cloverleaf：弾いている小節に印を付けた楽譜"></a><br><b><a href="https://github.com/user-attachments/assets/6dc26ded-1bd2-4e2c-ae20-5c177b072555">Neon Cloverleaf</a></b><br>シンセウェイヴ、段階 3<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/neon-cloverleaf-3.mp3">MP3</a> · <a href="examples/neon-cloverleaf/setting-3/arrangement.pdf">楽譜</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/neon-cloverleaf.mp3">原曲</a></sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/af0325c7-230d-4ab2-9ae4-06f50eebfaeb"><img src="docs/images/a-braid-of-three-roads.jpg" alt="A Braid of Three Roads：弾いている小節に印を付けた楽譜"></a><br><b><a href="https://github.com/user-attachments/assets/af0325c7-230d-4ab2-9ae4-06f50eebfaeb">A Braid of Three Roads</a></b><br>ケルト風のファンタジーのテーマ、段階 4<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/a-braid-of-three-roads-4.mp3">MP3</a> · <a href="examples/a-braid-of-three-roads/setting-4/arrangement.pdf">楽譜</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/a-braid-of-three-roads.mp3">原曲</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/e635d653-9bfd-4716-b5e2-32b6190ac4dc"><img src="docs/images/the-haystack-beacons.jpg" alt="The Haystack Beacons：弾いている小節に印を付けた楽譜"></a><br><b><a href="https://github.com/user-attachments/assets/e635d653-9bfd-4716-b5e2-32b6190ac4dc">The Haystack Beacons</a></b><br>フルオーケストラの予告編音楽、段階 5<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/the-haystack-beacons-5.mp3">MP3</a> · <a href="examples/the-haystack-beacons/setting-5/arrangement.pdf">楽譜</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-haystack-beacons.mp3">原曲</a></sub></td>
</tr>
</table>

どの版も、コマンド一つが書いたままです。プランの行も音も、人の手では一つも直していません。ピアノは music-skill が、Alexander Holm の [Salamander Grand Piano](https://rytmenpinne.wordpress.com/sounds-and-such/salamander-grandpiano/) で演奏しています。5 曲とも [music-skill](https://github.com/owoevan-dev/music-skill) の作例です。曲、すべてのピアノ版、録音は [CC0](https://creativecommons.org/publicdomain/zero/1.0/) です。楽譜、MIDI ファイル、プラン、レポートは [examples](examples) にあります。

## できること

- **読むもの**：リードシート、MusicXML、MIDI、[music-skill](https://github.com/owoevan-dev/music-skill) のプロジェクト。音符のデータが必要なので、録音した音声は読めません。
- **書くもの**：強弱、ペダル、スラー、コード記号、指使いの付いた楽譜（MuseScore などの楽譜ソフトで開けます）と、両手の MIDI ファイル。
- **弾く人に合わせる**：選んだ段階の手に収まらない音は、重要でない音から順に省きます。旋律とコードのバスは必ず残します。
- **バンドもピアノに**：原曲のベースの線、旋律と一緒に歌うパート、旋律が休むあいだにほかの楽器が受ける一節も、ピアノに取り入れます。段階が高いほど多くなります。残りは省き、レポートに書きます。
- **希望に応える**：二番のヴァースは静かに、クライマックスの前で一度止まる、クライマックスはオクターブで、サビの左手はロック風に。気に入ったフレーズは固定しておけます。
- **自分で検査**：旋律がそのまま前に出ているか、手が届くか、低音域が濁らないか、旋律とぶつからないか、ペダルが濁らないか。誤りは小節と直し方とともに示します。
- **動かし方**：エージェントのスキルとして、自分でコマンドを実行して、または music-skill のプラグインとして。

## クイックスタート

1. **インストールします。** Claude Code では：

   ```
   /plugin marketplace add owoevan-dev/piano-paraphrase
   /plugin install piano-paraphrase@piano-paraphrase
   ```

   Codex CLI では `codex plugin marketplace add owoevan-dev/piano-paraphrase`、続けて `codex plugin add piano-paraphrase@piano-paraphrase`。ほかのエージェントでは `npx skills add owoevan-dev/piano-paraphrase`。必要なのは Python 3.10 以上だけです。[ほかの方法](#install)。
2. **曲のファイルを添えて、ふつうの言葉で頼みます**：

   > song.mid をピアノ独奏に編曲して。中級者向けに。

   > 二番のヴァースは静かに。最後のサビは今のまま残して。

   > クライマックスの前で一度止めて。左手はセクションの種類ごとに変えて。
3. **楽譜** `arrangement.musicxml` を MuseScore などの楽譜ソフトで開きます。MIDI ファイルは DAW で開けます。

## しくみ

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline.ja-dark.svg">
    <img src="docs/images/pipeline.ja.svg" alt="読む, プラン, 弾く, 検査, 書き出す" width="900">
  </picture>
</p>

<details>
<summary><b>各ステップの詳細</b></summary>

- **まず設計、それからプラン。** 上の四つの問いに答えてから、一つのフレーズに一行のプランを書きます：旋律の弾き方（単音、オクターブ、和音）、左手の動き、アイデアが戻る場所、次の行へのつなぎ、音量、テンポ、ペダル、そして選んだ理由を言葉で。
- **ピアニストが弾ける音。** 手のモデル（手の届く範囲、動く速さ、鍵盤を押さえておく時間）が、選んだ段階で何が収まるかを決めます。収まらないものは、重要でない音から順に省きます。旋律とコードのバスは決して省きません。その段階の手には速すぎる旋律自体の跳躍も残し、レポートに数を示します。
- **検査。** 旋律がそのまま聞こえる、手が届く、一つの鍵に一つの音、意図しない無音がない、低音域が濁らない、旋律とぶつからない、各コードの特徴音（ジャズのコードでは書かれたテンションもすべて）、旋律が前に出る、ペダルが濁らない。誤りは小節と直し方とともに示されます。
- **81 の技法**、それぞれに一枚のカード：向いている拍子・段階・テンポ、出典、そして最終的な音の中にそのパターンがなければ数えないという条件。

</details>

## さらに詳しく

<a id="install"></a>

<details>
<summary><b>インストール</b></summary>

エージェントが Python 3.10 以上を実行できる場所なら動きます。ほかに必要なものはありません。

**Claude Code**（推奨）：

```
/plugin marketplace add owoevan-dev/piano-paraphrase
/plugin install piano-paraphrase@piano-paraphrase
```

更新：`/plugin` の Installed タブで開いて **Update now** を選ぶか、シェルで `claude plugin update piano-paraphrase@piano-paraphrase` を実行します。

**Codex CLI**：

```
codex plugin marketplace add owoevan-dev/piano-paraphrase
codex plugin add piano-paraphrase@piano-paraphrase
```

更新：`codex plugin marketplace upgrade piano-paraphrase` のあと、もう一度 `codex plugin add piano-paraphrase@piano-paraphrase` を実行します。

**ほかのエージェント**：`npx skills add owoevan-dev/piano-paraphrase`（更新は `npx skills update`）、または `skills/piano-paraphrase` フォルダをエージェントのスキルフォルダにコピーします（Claude Code は `~/.claude/skills/`、Codex は `~/.codex/skills/`）。

**music-skill のプラグインとして**（0.18 以上）、music-skill のプロジェクトにそのまま使えます。この種のプラグインはあなたの権限で動くため、music-skill は `--code` を付けたときだけ有効にします：

```
python <music-skill>/scripts/studio.py plugin add https://github.com/owoevan-dev/piano-paraphrase@<commit id> --config config.json --output config2.json --yes
python <music-skill>/scripts/studio.py plugin enable piano-paraphrase --code --config config2.json --output config3.json
python <music-skill>/scripts/studio.py run piano-paraphrase arrange --project song.json --setting=3 --config config3.json --output out1
```

版は `out1/version` に書き出されます。`arrange` は下の `auto` のオプションを受け取ります。プロジェクトがないときは `--song=` を使います。`build` には `--plan=` で、書き換えたプランを渡します。プラグインは自分のフォルダで動くので、ファイルはすべてフルパスで指定してください。

**手作業で**：コマンドは `python <スキルのフォルダ>/scripts/piano.py` です（macOS と Linux の多くでは `python3`）。曲と出力フォルダのある自分のフォルダで実行します。`python <スキルのフォルダ>/scripts/piano.py doctor` でインストールを確認できます。Python のバージョンを表示し、すべてのファイルを `MANIFEST.sha256` と照合し、付属の例を一曲編曲します。

指定されたファイルを読み、書くのは指定されたフォルダの中だけで（`doctor` は一時フォルダを使い、終わると消します）、そこにあるファイルを上書きすることはなく、ネットワークに接続するコードもありません：[PRIVACY.md](PRIVACY.md)。

</details>

<details>
<summary><b>使い方</b></summary>

ふつうは**まず自動、それから調整**です。パッケージに付いている例で：

```text
python <スキルのフォルダ>/scripts/piano.py auto  <スキルのフォルダ>/examples/ink.lead.txt 3 out1
        設計、プラン、音、ファイル、レポート（out1/report.txt を読み、次に out1/plan.json）
python <スキルのフォルダ>/scripts/piano.py auto  <曲> 3 out2 --arrival=stop --left=sections
        選んだものはそのとおりに、残りは曲が決める
python <スキルのフォルダ>/scripts/piano.py build <曲> out1/plan.json out3
        書き換えたプランを、どの行も書いたとおりに弾き直す（その箇所で手が弾ききれない技法は別のものに替わり、レポートに記されます）
python <スキルのフォルダ>/scripts/piano.py auto  <曲> 3 out4 --plan=out1/plan.json
        "lock": true を付けた行を残して、新しく自動でプランを作る
```

四つの問いの答えは次のとおりです：

- `--idea=`（アイデア）：`returning` いちばんよく戻ってくるフレーズの出だし、たいていはサビ；`first` 旋律の最初の数音；`rhythm` 多くの小節に共通するリズム。
- `--left=`（左手）：`grow` 同じ伴奏がだんだん厚くなる；`sections` セクションの種類ごとに一つ；`bass` 原曲のベース、和音はバックビートに。
- `--shape=`（強さ）：`rise` だんだん強く；`full` 最初から強く；`two` 手前に一度山、静かになって、それから頂点；`thin` 後半だんだん弱く。
- `--arrival=`（いちばん強いところへの入り方）：`stop` 一度止まる；`push` 駆け上がる；`hush` その前でほとんど音がなくなる。

その曲に合わない答えは拒否され、使える答えが示されます。別の編曲を聴きたいときは `--seed=2`、`--seed=3` を付けると、その曲の次の答えの組に順に替わります。

各行が求められるのは、その技法のカードが、プランの段階（plan.json の先頭にある `floridness`、1 から 5）と、その行の拍子とテンポで認めているものだけです。それ以外は一音も弾く前に拒否され、その行で代わりに使えるものが示されます。上の段階の技法を使うには `floridness` と `settings.floridness` を一緒に上げます。手の速さと届く幅を決めるのは `settings.difficulty`、小節を加える部分（前奏、途中の一節、エンディング）を決めるのは `settings.freedom` です。

自動のプランは曲の形も決めます。パートが旋律だけで 75 秒未満の曲は、二回か三回弾かれ、強さは上の答えに従います。いちばん強いところで終わる曲には、3 からエンディングが付きます。旋律だけの曲には、4 から前奏も、5 からは旋律を繰り返すたびにその直前の間奏も付きます。新しい小節はすべて、その曲のアイデアから作られます。レポートの `form:` の行は、曲の小節を弾く順に示します。plan.json では行を削ること（その場所ではその小節を弾かず、どの行も弾かなくなった小節はレポートに示されます）も、加えることもできます。

数小節を自分で書くには：`piano.py bars out1 5 6 --as=write` が 5、6 小節を、書き換えやすい短い形で表示します。直したものをプランのその行の `write` に入れ、`build` で弾きます。

どの版も新しいフォルダに入ります。すでに版の入っているフォルダが上書きされることはありません。`auto --plan` は前のプランから始めます。四つの答えと各行の強さは、今回選び直したものと、`--seed` を付けたとき（選んでいない答えが次の組に替わる）を除いて、そのまま残ります。`lock` は `auto --plan` のためのものです。ロックした行は、その小節と、その小節が何回目に来るかで見つけ直されます（二度弾く曲には、同じ小節の行が二つあります）。新しいプランに置き場所のないロック行は、どの行かを示して拒否されます。ほかのパートがある曲では、ロックした行は使ったパートをそのまま保ちます。`build` で弾くときも同じです。

自動のプランの前に、望みを小さなファイルで伝えることもできます（`--wishes=wishes.json`）：

```json
{"wishes": [{"where": "peak", "tune": "octaves"}, {"where": "section:verse", "quiet": true}, {"where": "bars:6-9", "left": "rock"}]}
```

- `where`：`all`、`peak`（クライマックスのすべての行）、`section:<名前>`（その名前のすべてのセクションが、弾かれるたび。後ろの番号の有無は問わず、`section:chorus` は chorus1 も chorus2 も指します。曲の中で同じ名前の二つ目のセクションは `<名前> 2`、三つ目は `<名前> 3` で、番号まで書くとその一つだけを指します）、または `bars:<最初>-<最後>`（曲の小節。弾く順に数えます。アウフタクトは 1 小節目で、MusicXML の楽譜の反復は弾くたびに数えます。レポートの各行の横に示され、印刷された小節番号と違うときはその対応も書かれます）。
- 望めるもの：`tune`（旋律の扱い）、`left`（左手の型）、`quiet`（true）、`strong`（true：予定より強く。行どうしの強さの順は保つ）、`energy`（0 から 1）。同じ行に二つの望みがあるときは、後のほうが採用されます。
- 当てはまる行のない望み、未知のキーや名前、0 から 1 の範囲外の `energy` は、選べるものを示して拒否されます。ある行で叶えられない望みは、レポートで行ごとに理由とともに伝えます。

出力フォルダの中身：
- `report.txt`：平易な英語のレポート（読み取ったもの、各検査と直し方、望みとロックの結果、途中の修正、曲の形、各行）。`report.json` には同じ内容とさらに詳しい情報があります。
- `plan.json`：プラン、一つのフレーズに一行。
- `arrangement.mid`：両手の MIDI。
- `arrangement.musicxml`：楽譜。MuseScore などの楽譜作成ソフトで開けます。大譜表に調号と休符、片手につき声部は二つまで。強弱、ペダル、スラー、コードネーム、原曲のセクション名を記し、必要なところに指番号を付けます（`--fingering=all` で装飾音を除く全部の音に、`--fingering=none` で付けない。`auto` と `build` の両方で使えます）。版のすべての音が、読む人の予想する位置に書かれ、実際に弾かれる時刻との差は最大で八分の一拍です（アルペジオの和音は記号を付けてまとめて、装飾音は飾る音の直前に、スウィングする八分音符は均等に、0.58 以上なら Swing の指示を付けて書きます）。
- `arrangement.json`：すべての音のデータ（中の `row` は 0 から数えます。plan.json とレポートは 1 から）。
- `song.json`：ピアノ版の music-production プロジェクト。

聴くには、[music-skill](https://github.com/owoevan-dev/music-skill) 0.18 以上を入れておきます（そのスキルもプロジェクトの形式も music-production という名前です）：

```text
python <スキルのフォルダ>/scripts/piano.py render out1 --studio=<music-production>/scripts/studio.py --config=<その config.json> [--draft]
```

音は `out1/render/preview.mp3` に入り、隣に `master.wav` と `master.flac` があります（`--draft` のときは FLAC はありません）。music スキルが `out1` に `cache` フォルダを残すこともあります。

</details>

<details>
<summary><b>リードシートの書き方</b></summary>

テキストファイルです。数行の見出しのあと、一小節に一行、コードと音を書きます。`examples/ink.lead.txt` のように：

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

- `meter:` は `4/4`、`6/8`、`7/8 = 2+2+3`（拍のまとまり方）など。`tempo:` は一分間の四分音符の数。どちらも小節の間に書くことができ、次の小節から効きます。
- `swing: 0.67` は八分音符を長短に弾かせます。二つ一組の最初の音がその 0.67 を占めます（0.5 で均等、最大 0.8）。音符は均等に書きます。`swing: 0.6 16ths` は十六分音符をスウィングさせます（6/8 と 12/8 でスウィングできるのは十六分音符だけです）。小節の間にも書けます。`swing: 0.5` の後は均等に戻り、最初の行をもう一度書くと再びスウィングします（一曲のスウィングは一種類です）。
- `section: <名前> <小節数>` は、続く小節に名前を付けます。
- 一小節：コード、`|`、音の順に書きます。小節の途中のコードは、四分音符単位で 1 から数えた拍を付けます：`C G7@3`（6/8 では `@2.5` が四つ目の八分音符）。音は音高と四分音符単位の長さ（`C5/1.5`、三分の一なら `C5/1/3`）、`r/1` は休符です。小節の拍が拍子より少ないのはかまいません（終わりが休みになります）。最後の音は小節線を越えて鳴らしてよく、その間、次の小節は休符にします。ただし小節の終わりより後に始まる音や休符は、その行を示して拒否されます。

</details>

<details>
<summary><b>MusicXML と MIDI</b></summary>

- 旋律：`--tune=<パート>` で指定したパート（MusicXML では `--tune=P1:2` のように、その中の一声部だけも指定できます）。指定がなければ、MusicXML では歌詞のある声部。それもなければ、音がいちばん旋律らしいパートを一小節ずつ探します（Melody、Vocal、Lead、メロディなどの名前も手がかりにします）。旋律がパートからパートへ移り、また戻ってもかまいません。パートの少ない曲ではたいてい当たりますが、旋律が多くの楽器を渡り歩く大きな編曲では、違うパートから取られる箇所が出ます。どこからどこまでがどのパートかはレポートに書かれます。一つのトラックに入ったピアノのように和音も弾くパートからは、伴奏ではないいちばん上の音を取ります。歌詞がなく、パートが一つか二つの楽譜では、最初のパートの中で、いちばん上になる小節が最も多い声部を取り、それが休むところでは別の声部を取ります。和音だけのファイルは、ふつうはパート名を示して拒否されます。ただし、和音の最上音や、和音が鳴り続けるあいだに動くパート（ベースなど）が旋律として取られることもあり、そのときはどのパートを取ったかがレポートに書かれます。
- コード：MusicXML のコード記号（`<harmony>`）。MIDI では `--chords=<トラック:種類>` で指定したテキストイベント（種類：`markers`、`lyrics`、`text`、`cues`（キューポイント））、なければ `chords` か `harmony` という名前のトラック、なければコードを含むただ一つのテキストイベントの列。どれもなければ音からコードを認識します。コードが二つの列のどちらからも取れるファイルは、その二つを示して拒否されます。コードともセクション名とも読める列（C F G7 C のような短い名前）は自動では取りません。ほかにコードを含む列がなければ、その列を示してファイルを拒否するので、`--chords=0:cues` のように指定して確かめてください。
- music-production のプロジェクト（`song.json`）は、その旋律とコードを渡します。`--tune` で別のパートを指定できます。
- スウィング：楽譜では Swing や Shuffle の語（そこから Straight の語まで）、プロジェクトではパートの `performance.swing`、MIDI ファイルでは裏拍（十二以上）が全体を通して遅れていることで分かります。編曲した版も両手でスウィングします。

</details>

<details>
<summary><b>設定</b></summary>

- **1、いちばんやさしい**：旋律は単音。左手は各コードを三つに分けて弾きます。それでも左手は十度以上動くので、習い始めの人にはやさしくありません。
- **2、中級の入り口**：旋律は単音で、ところどころ下に一音を添えます。左手は各コードを四つに分けて弾きます。
- **3、上手なアマチュア**：旋律の強いところはオクターブ、左手は続けて動く八分音符。
- **4、上級者**：左手はいちばん厚いところで十六分音符（速い曲では八分音符）、およそ三オクターブにわたります。
- **5、いちばん難しい**：静かなところを除いて、右手は旋律の音のあいだも弾き続けます（いちばん速くて十六分音符）。いちばん強いところの旋律は和音、左手のバスもオクターブ。

自動で編曲するときの弾き方は以上です。ほかの技法は、希望で指定するか、プランの行を書き換えて使います。旋律の扱い 18、左手の型 29、走句 12、つなぎ 11、独立した見せ場 11 で、単純に伸ばす和音から、ロックト・ハンズ奏法、ストライド、カデンツァまであります。どの段階から使うかは、各技法のカードに書いてあります。

**原曲のほかのパート、そして一つではなく四つの設定**

旋律以外のパートがある曲（music-production のプロジェクト、バンド編成の MusicXML や MIDI）は、既定でそれらも使って編曲します。セクションごと、行ごとに各パートが何をしているかを読み取り（旋律の重ね、第二声部、リズムのある和音、伸ばした和音、分散音型、リフ、独立した旋律、ベース、ドラムのキック・スネア・フィル・キメ）、両手に余裕のある分を取り込みます。左手がベースに沿うときは、原曲のベースラインを弾き、和音をスネアの位置に置きます。2 からは、旋律を重ねるパートがある所でオクターブを足します。3 からは、旋律が休むあいだにほかの楽器が弾く一節を、アイデアの代わりに弾きます。残りは省き、レポートに書きます。使いたいものは、プランのその行の `parts.set` で指定できます。パートから来た音はすべて、arrangement.json にパート名を記録し（ドラム全体は `drums`）、そのパートの特定の音に当たるものはその音も記録します。`--parts=none` ではこれらのパートを取り込まず、原曲のベースとドラムは左手の手がかりになるだけです。`--parts=double,comp,drums,bass,counter`（いずれでも）で指定したものだけを使います。演奏して録った MIDI や人間らしい揺れを加えた MIDI は、意図された拍の位置で編曲します。各音は近くの十六分音符か八分三連符の位置に置き、大きく外れた音は元の時刻のままにします。

```text
python <スキルのフォルダ>/scripts/piano.py auto  <曲> out5                        すべての設定を曲から推定、それぞれ理由つき
python <スキルのフォルダ>/scripts/piano.py auto  <曲> 3 out6 --difficulty=2       すべて 3、ただし難度だけ 2 にして手を楽に
python <スキルのフォルダ>/scripts/piano.py auto  <曲> out7 --preset=5 --form=own  いちばん豊かに、原曲の形式どおり（何も足さない）
```

四つとも 1.0 から 5.0 までです：

- `--difficulty`（難しさ）：手の負担、つまり手のモデルが動ける速さと、片手で届く音の幅。
- `--floridness`（華やかさ）：両手で弾く音の厚み。左手の伴奏がどこまで豊かになるか、旋律が単音か、オクターブか、和音か、4 を超えると右手が旋律の音のあいだをどれだけ弾くか。
- `--freedom`（自由度）：新しい小節をどれだけ足すか。3 からはエンディングが付くことがあり、旋律だけの曲なら 4 からは前奏も、5 からは旋律を繰り返すたびにその直前の間奏も付くことがあります。
- `--arc`（起伏）：音量の幅。

`--preset=3` で四つすべてが 3 になります。`3` と書くだけでも同じです。個別に指定した設定が優先されます。段階も `--preset` も指定しないとき、指定のないものは曲から推定します。ほかに `--hand=octave|ninth|tenth`（片手でつかむ最も広い和音）、`--form=own`（原曲の形式どおり一度：何も足さず、短い曲も繰り返さない）、`--colour=on`（行数の最も多いセクションが再び現れるとき、その終止を最大二つ、旋律が合う所だけ裏コードかサブドミナントマイナー（iv）に；既定はオフ）。レポートには各設定とその理由、セクションごと・行ごとに各パートがそこで何をしているか、片手ではまだ弾ききれない箇所が書かれます。同じ手の二つの和音の間には、選んだ難しさで腕の移動に要る時間を取ります。その難しさの手が行の中で弾けないものは、もっと簡単なものに替わり、レポートのその行に書かれます。

**0.1 のやり方**：`--design=off` を付けると、四つの問いは使わず、行ごとにすべての技法から選びます。バンドの入った曲では 30 秒から数分、ときには 10 分以上かかります。0.1 が作ったプランは、今も `build` で弾けます。

</details>

<details>
<summary><b>制限</b></summary>

- 旋律は一音ずつそのまま残します。新しい旋律は作りません。楽器自身の装飾音は旋律の音に数えず、省きます：楽譜の装飾音符と、MIDI ファイルや music-skill のプロジェクトで、吹く・弓で弾く・歌うパート（ホイッスルやフィドルなど）が次の音の直前に入れる 60 ミリ秒未満の音です。ピアノ自身の速い音は残します。同じくらい短いほかの音は、百音につき一音までなら省かれることがあります。どちらもレポートが数を示します。
- 版が美しいかどうかは判断できません。検査が見つけるのは、ピアニストが弾けないところや、聴く人に間違いだと感じられるところです。それ以外は、ご自分で聴いて判断してください。
- ファイルには旋律と、コードを取れるもの（コード記号、コードのトラック、コードを認識できる音）が必要です。なければ理由を添えて拒否します。
- 音符から旋律を探すとき、とくに大きな編曲では、ところどころで違うパートを取ることがあり、レポートに書かれないこともあります。レポートが旋律として挙げるパートを確かめ、違っていれば `--tune` で正しいパートを指定してください。分かっているのは次の場合で、今後の版で直します。
  - 旋律と伴奏が一つのトラックにあり、伴奏が旋律とほぼ同じ強さか長さのとき：伴奏の一部が旋律に入ることがあります。
  - ピアノの旋律が一フレーズだけ左手に移り、右手がその上で和音を弾くとき：その和音のいちばん上の音が旋律として読まれます。
  - 一小節の中で旋律が二回以上楽器を替えるとき：そこで一音落ちることがあります。
  - 曲のいちばん初めか終わりの数拍を別の人が歌うとき、または別の声部が歌詞を歌い始める前に一つの声部だけで歌うとき：その部分が抜けることがあります。
  - 一拍ほどしか続かないテンポの変化や、短い変化とその戻りは、楽譜に書かれないことがあります。フレーズ全体がだんだん遅く（速く）なるときは、一つのテンポで書かれることがあります。MIDI ファイルは原曲どおりのテンポで再生します。
- 手で弾けない望みやロック行は、拒否されるか、理由とともにレポートされます。頼まれたことが黙って捨てられることはありません。
- MusicXML の楽譜では、反復記号とその括弧（1 番括弧、2 番括弧など）はそのとおりに弾きます。D.C.、D.S.、コーダへの移動には従いません。楽譜を書かれた順に最後まで読み、レポートにそう書きます。反復の中に別の反復がある楽譜は、ソフトによって弾く順序が違うため受け付けません。先に楽譜で反復を展開するか、書き出した MIDI ファイルを使ってください。
- MusicXML の楽譜で、プランを作ったときの `--tune` がパートの一つの声部（`P1:2` など）を指していたか、今の `--tune` が一つの声部を指していて、新しい `--tune` で古いプランを使い続けると（`build` または `auto --plan`）、ロック行や `tune` でパートを指定した行が、もとの音ではなく、そのパートを読み直した音を弾くことがあります。また、そのように変えたあとに保存したプランは、もう一度 `--tune` を変えるときに拒否されることがあります。後の版で直します。それまでは、古いプランを使わずに、新しい `--tune` を付けた `auto` でその版を作り直してください。
- 楽譜は片手につき声部が二つまでで、和音の音は一つの音価を共有します。MIDI ファイルが鍵をもっと長く押さえているところ（押さえたままの分散和音、同じ手の音型の下で
  保たれる低音、ペダルがもう一度とらえる音）では、楽譜はその音を短く書きます。小節の中で和音の一音だけを早く離すところでは、楽譜はそれをほかの音と同じ長さに書くことがあります。
  また、どの音も、実際に鳴るより最大で半拍長く書くことがあります。
- これ自体は音を出しません。版のレンダリングは music-skill が行います。
- 旋律だけなら 1〜2 秒です。バンドの入った 4〜5 分の曲は数秒から 30 秒ほどで、遅いパソコンではもっとかかります。
- 拍子：技法は 58 の拍子で検証済みです（8 分音符 5〜12 個を 2 と 3 で分けるすべての分け方、すべての分け方の 5/4 と 7/4、そして 2/4、3/4、4/4、
  6/4、2/2、3/8）。それ以外の拍子（13/8 など）では、旋律だけを持続する和音の上で弾きます。
- エラーは `ERROR: ...` と表示され、終了コードは 2 です。必須の検査に通らなかった版も書き出してレポートし、終了コードは 1 です。`doctor` は、パッケージがビルドしたときのままでなければ終了コード 1 を返します。フォルダをもう一度コピーしてください。どのコマンドの後でも `--help` で使い方が表示されます。

</details>

## 参加するには

不具合の報告や、聴いて気づいたことは [issue](https://github.com/owoevan-dev/piano-paraphrase/issues) へどうぞ。どの言語でもかまいません。書き方は [CONTRIBUTING.md](CONTRIBUTING.md) にあります。

## ライセンス

コードは [MIT](LICENSE) ライセンスです。技法は私たち自身のピアノ曲と文献（各カードに出典）から来ています。検査に使うしきい値のいくつか（つなぎで旋律がどれだけ待ってよいか、ぶつかりがどれだけ鳴ってよいか、二つの編曲がどれだけ似てよいか）、曲のアイデアが戻ってくる間隔、ピアノのパートの中で旋律と伴奏を見分ける基準は、パブリックドメインの楽譜（CC BY 4.0 の版、[CREDITS.md](skills/piano-paraphrase/CREDITS.md) に記載）で測ったものです。編曲にそれらの楽譜の音や型は一つも使っていません。piano-paraphrase が、これで作った音楽にクレジットやライセンスの条件を付けることはありません。ほかの人の曲は、編曲したあとも元の曲の条件に従います。
