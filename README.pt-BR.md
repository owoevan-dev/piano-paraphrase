<p align="center">
  <img src="assets/brand/icon-512.png" alt="" width="104">
</p>

<h1 align="center">piano-paraphrase</h1>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md">한국어</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.fr.md">Français</a> ·
  <strong>Português (Brasil)</strong>
</p>

<p align="center">
  <a href="https://github.com/owoevan-dev/piano-paraphrase/actions/workflows/tests.yml"><img src="https://github.com/owoevan-dev/piano-paraphrase/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-111111" alt="Licence: MIT"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-111111" alt="Python 3.10 or newer">
</p>

<p align="center"><strong>Sua música para piano solo, do simples ao floreado.</strong></p>

O piano-paraphrase faz o arranjo da sua música para piano solo. É um plugin do [music-skill](https://github.com/owoevan-dev/music-skill) e também funciona sozinho, como [agent skill](https://agentskills.io); o music-skill só é necessário para transformar uma versão em som.

Dê a ele uma melodia com os acordes e um nível, de 1, o mais fácil, a 5, o mais difícil. Ele faz o arranjo da música inteira para duas mãos e escreve uma partitura, um arquivo MIDI e um relatório em palavras simples. É rápido: cada música desta página levou menos de dez segundos no nosso computador.

Cada nota vem de regras que podem ser lidas, sem modelo de áudio nem rede neural. A mesma música com os mesmos ajustes e a mesma semente dá as mesmas notas. Primeiro ele escreve um plano, uma linha por frase, e toca a partir dele. Se você não gostar de um trecho, mude a linha dele e toque de novo.

> **Experimental até a 1.0.** As opções, o formato do plano e as notas que um nível dá ainda podem mudar, então guarde os arquivos de uma versão de que você gostar. As verificações seguem limites medidos da mão, mas não substituem um pianista: experimente a partitura ao piano antes de ensiná-la, apresentá-la ou imprimi-la.

https://github.com/user-attachments/assets/292e7509-c865-43c6-911a-1569b7e3efc1

<p align="center">Noon Comes Down the Canyon inteira, indie rock e folk-pop para banda, no nível 5<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-5.mp3">MP3</a> · <a href="examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf">partitura</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/noon-comes-down-the-canyon.mp3">o original</a></sub></p>

## Um nível ou quatro ajustes

Um nível de 1 a 5 é o caminho rápido. Os mesmos quatro compassos dessa música nos níveis 1, 3 e 5:

https://github.com/user-attachments/assets/2fdecf15-ffd2-4dad-af3d-6a1fd4c24226

<p align="center"><sub>Versões inteiras (MP3): <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-1.mp3">1</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-3.mp3">3</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-5.mp3">5</a> &nbsp;|&nbsp; Partituras: <a href="examples/noon-comes-down-the-canyon/setting-1/arrangement.pdf">1</a> · <a href="examples/noon-comes-down-the-canyon/setting-3/arrangement.pdf">3</a> · <a href="examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf">5</a></sub></p>

Por trás do nível há quatro ajustes, e cada um também pode ser definido sozinho, de 1 a 5:

- **Dificuldade**: quanto as mãos têm que fazer, até onde alcançam e com que velocidade correm.
- **Ornamentação**: quanto cada mão toca. Ela define o quanto o acompanhamento da mão esquerda se enriquece, se a melodia, no ponto mais forte, vem em notas soltas, em oitavas ou em acordes e, acima de 4, quanto a mão direita toca entre as notas dela.
- **Liberdade**: quantos compassos novos se acrescentam. A partir de 3 pode haver um final; numa melodia sozinha, a partir de 4 também uma introdução e, em 5, um trecho intermediário.
- **Dinâmica**: a distância entre o suave e o forte.

## Um projeto para cada música

Antes do arranjo, ele responde a quatro perguntas sobre a sua música e segue as respostas do começo ao fim; o relatório as mostra com os motivos. Se quiser outra coisa, diga, ou decida você mesmo uma delas:

- **A ideia**: algumas notas da melodia que voltam de vez em quando. Podem ser o começo da frase que mais volta, as primeiras notas da melodia ou um ritmo que a música toda compartilha.
- **A mão esquerda**: uma figura que vai ficando mais cheia, uma para cada tipo de seção ou o próprio baixo da música.
- **A força**: cada vez mais até o fim, forte desde o começo, um ponto alto antes do mais alto ou cada vez menos a partir do meio.
- **A chegada ao ponto mais forte**: uma parada, uma subida corrida até ele ou, de repente, quase nenhum som.

## Ouvir

Cada imagem leva a um vídeo da versão inteira, com a partitura acompanhando a música.

<table>
<tr>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/72de82bf-2dc1-483d-90d3-29a3f5ade4a3"><img src="docs/images/while-the-ink-is-still-wet.jpg" alt="While the Ink Is Still Wet: um compasso da partitura, marcado enquanto é tocado"></a><br><b><a href="https://github.com/user-attachments/assets/72de82bf-2dc1-483d-90d3-29a3f5ade4a3">While the Ink Is Still Wet</a></b><br>o último refrão de uma música em estilo chinês, a partir da melodia e dos acordes, no nível 3<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/while-the-ink-is-still-wet-3.mp3">MP3</a> · <a href="examples/while-the-ink-is-still-wet/setting-3/arrangement.pdf">partitura</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3">o original</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/6dc26ded-1bd2-4e2c-ae20-5c177b072555"><img src="docs/images/neon-cloverleaf.jpg" alt="Neon Cloverleaf: um compasso da partitura, marcado enquanto é tocado"></a><br><b><a href="https://github.com/user-attachments/assets/6dc26ded-1bd2-4e2c-ae20-5c177b072555">Neon Cloverleaf</a></b><br>synthwave, no nível 3<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/neon-cloverleaf-3.mp3">MP3</a> · <a href="examples/neon-cloverleaf/setting-3/arrangement.pdf">partitura</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/neon-cloverleaf.mp3">o original</a></sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/af0325c7-230d-4ab2-9ae4-06f50eebfaeb"><img src="docs/images/a-braid-of-three-roads.jpg" alt="A Braid of Three Roads: um compasso da partitura, marcado enquanto é tocado"></a><br><b><a href="https://github.com/user-attachments/assets/af0325c7-230d-4ab2-9ae4-06f50eebfaeb">A Braid of Three Roads</a></b><br>um tema de fantasia de cor celta, no nível 4<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/a-braid-of-three-roads-4.mp3">MP3</a> · <a href="examples/a-braid-of-three-roads/setting-4/arrangement.pdf">partitura</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/a-braid-of-three-roads.mp3">o original</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/e635d653-9bfd-4716-b5e2-32b6190ac4dc"><img src="docs/images/the-haystack-beacons.jpg" alt="The Haystack Beacons: um compasso da partitura, marcado enquanto é tocado"></a><br><b><a href="https://github.com/user-attachments/assets/e635d653-9bfd-4716-b5e2-32b6190ac4dc">The Haystack Beacons</a></b><br>música de trailer para grande orquestra, no nível 5<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/the-haystack-beacons-5.mp3">MP3</a> · <a href="examples/the-haystack-beacons/setting-5/arrangement.pdf">partitura</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-haystack-beacons.mp3">o original</a></sub></td>
</tr>
</table>

Cada versão foi gerada com um único comando, e ninguém mudou à mão nenhuma linha do plano nem nenhuma nota. O music-skill as toca no [Salamander Grand Piano](https://rytmenpinne.wordpress.com/sounds-and-such/salamander-grandpiano/) de Alexander Holm. As cinco músicas são exemplos do [music-skill](https://github.com/owoevan-dev/music-skill). As músicas, todas as versões para piano e as gravações são [CC0](https://creativecommons.org/publicdomain/zero/1.0/). As partituras, os arquivos MIDI, os planos e os relatórios estão em [examples](examples).

## O que ele sabe fazer

- **Lê** lead sheets, MusicXML, MIDI e projetos do [music-skill](https://github.com/owoevan-dev/music-skill). Como precisa das notas, ele não lê gravações de áudio.
- **Escreve** uma partitura com dinâmicas, pedal, ligaduras, cifras e dedilhado, para o MuseScore ou outro programa de notação, e um arquivo MIDI das duas mãos.
- **Adapta-se a quem toca**: o que não cabe nas mãos do nível escolhido sai, a nota menos importante primeiro; a melodia e o baixo de um acorde ficam.
- **Leva a banda junto**: a linha do baixo da música, as partes que cantam com a melodia e o que outro instrumento toca enquanto a melodia descansa também vão para o piano, em maior número quanto mais alto o nível. As outras ficam de fora, e o relatório diz isso.
- **Segue os seus pedidos**: a segunda estrofe mais suave, uma parada antes do clímax, oitavas no clímax, uma mão esquerda de rock no refrão. Uma frase de que você goste pode ser travada.
- **Verifica o próprio trabalho**: a melodia mantida e à frente, o alcance, um grave limpo, nada que se choque com a melodia, um pedal limpo. Uma falha aparece com os compassos e o que mudar.
- **Roda** como skill de um agente, à mão ou como plugin do music-skill.

## Início rápido

1. **Instale.** No Claude Code:

   ```
   /plugin marketplace add owoevan-dev/piano-paraphrase
   /plugin install piano-paraphrase@piano-paraphrase
   ```

   Na Codex CLI: `codex plugin marketplace add owoevan-dev/piano-paraphrase` e depois `codex plugin add piano-paraphrase@piano-paraphrase`. Outros agentes: `npx skills add owoevan-dev/piano-paraphrase`. Só precisa de Python 3.10 ou mais recente. [Outras formas](#install).
2. **Peça uma versão** em palavras simples, com o arquivo da sua música:

   > Faça um arranjo de song.mid para piano solo, para alguém de nível intermediário.

   > Deixe a segunda estrofe mais suave e mantenha o último refrão como está.

   > Faça uma parada antes do clímax e use um acompanhamento diferente na mão esquerda para cada tipo de seção.
3. **Abra a partitura**, `arrangement.musicxml`, no MuseScore ou em outro programa de notação, ou o arquivo MIDI em uma DAW.

## Como funciona

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline.pt-BR-dark.svg">
    <img src="docs/images/pipeline.pt-BR.svg" alt="Ler, Planejar, Tocar, Verificar, Escrever" width="900">
  </picture>
</p>

<details>
<summary><b>Os passos em detalhe</b></summary>

- **Um projeto e depois um plano.** Ele responde às quatro perguntas acima e então escreve o plano, uma linha por frase: como a melodia é tratada (notas soltas, oitavas, acordes),
  o que a mão esquerda faz, onde a ideia volta, como a linha leva à seguinte, dinâmica, andamento e pedal, e o motivo de cada escolha em palavras.
- **Notas que um pianista consegue tocar.** Um modelo da mão (alcance, velocidade, quanto tempo uma tecla precisa ficar abaixada) decide o que cabe no
  nível escolhido; o que não cabe sai, a nota menos importante primeiro. A melodia e o baixo de um acorde nunca saem; um salto
  da melodia rápido demais para a mão desse nível também fica, e o relatório o conta.
- **Verificações.** A melodia mantida e audível, o alcance, uma tecla uma nota, nenhum silêncio indesejado, um grave limpo, nada que se choque com a
  melodia, as notas que definem cada acorde (e, nos acordes de jazz, cada tensão escrita), a melodia à frente, um pedal limpo. Uma falha aparece com
  os compassos e o que mudar.
- **81 técnicas**, cada uma com sua ficha: os compassos, níveis e andamentos para os quais foi feita, de onde vem e o padrão que precisa estar nas
  notas finais para contar.

</details>

## Mais

<a id="install"></a>

<details>
<summary><b>Instalação</b></summary>

Ele roda onde o seu agente puder executar Python 3.10 ou mais recente, e não precisa de mais nada.

**Claude Code** (recomendado):

```
/plugin marketplace add owoevan-dev/piano-paraphrase
/plugin install piano-paraphrase@piano-paraphrase
```

Para atualizar: em `/plugin`, abra-o na aba Installed e escolha **Update now**, ou execute `claude plugin update piano-paraphrase@piano-paraphrase` num terminal.

**Codex CLI**:

```
codex plugin marketplace add owoevan-dev/piano-paraphrase
codex plugin add piano-paraphrase@piano-paraphrase
```

Para atualizar: `codex plugin marketplace upgrade piano-paraphrase` e depois de novo `codex plugin add piano-paraphrase@piano-paraphrase`.

**Outros agentes**: `npx skills add owoevan-dev/piano-paraphrase` (para atualizar, `npx skills update`), ou copie a pasta `skills/piano-paraphrase` para a pasta de skills do seu agente (a do Claude Code é `~/.claude/skills/`, a do Codex `~/.codex/skills/`).

**Como plugin do music-skill** (0.18 ou mais recente), para usá-lo em um projeto do music-skill. Um plugin desse tipo roda com as suas próprias permissões, por isso o music-skill só o ativa com `--code`:

```
python <music-skill>/scripts/studio.py plugin add https://github.com/owoevan-dev/piano-paraphrase@<commit id> --config config.json --output config2.json --yes
python <music-skill>/scripts/studio.py plugin enable piano-paraphrase --code --config config2.json --output config3.json
python <music-skill>/scripts/studio.py run piano-paraphrase arrange --project song.json --setting=3 --config config3.json --output out1
```

A versão fica em `out1/version`. `arrange` aceita as opções de `auto` (abaixo) e, quando não há projeto, `--song=`; `build` aceita `--plan=`, um plano que você mudou. Um plugin roda na própria pasta: informe cada arquivo com o caminho completo.

**À mão**: o comando é `python <pasta da skill>/scripts/piano.py` (`python3` na maioria dos sistemas macOS e Linux); execute-o a partir da sua própria pasta, onde estão suas músicas e pastas de saída. Confira a instalação com `python <pasta da skill>/scripts/piano.py doctor`: ele mostra a versão do Python, confere cada arquivo com `MANIFEST.sha256` e faz o arranjo do exemplo.

Ele lê os arquivos que você indicar, escreve apenas na pasta que você indicar (o `doctor`, numa temporária que ele apaga), nunca por cima de um arquivo que já esteja lá, e não tem código de rede: [PRIVACY.md](PRIVACY.md).

</details>

<details>
<summary><b>Uso</b></summary>

O caminho de sempre é **primeiro automático, depois ajustar**. Com o exemplo que vem no pacote:

```text
python <pasta da skill>/scripts/piano.py auto  <pasta da skill>/examples/ink.lead.txt 3 out1
        um projeto, um plano, suas notas, os arquivos e o relatório (leia out1/report.txt e depois out1/plan.json)
python <pasta da skill>/scripts/piano.py auto  <canção> 3 out2 --arrival=stop --left=sections
        o que você decide vale; o resto a música responde
python <pasta da skill>/scripts/piano.py build <canção> out1/plan.json out3
        o plano como você o mudou, tocado de novo, cada linha como está escrita (uma técnica que as mãos não conseguem sustentar ali dá lugar a outra, e o relatório diz)
python <pasta da skill>/scripts/piano.py auto  <canção> 3 out4 --plan=out1/plan.json
        um novo plano automático que mantém as linhas marcadas com "lock": true
```

As quatro perguntas têm estas respostas:

- `--idea=` (a ideia): `returning`, o começo da frase que mais volta, muitas vezes o refrão; `first`, as primeiras notas da melodia; `rhythm`, o ritmo que muitos dos seus compassos compartilham.
- `--left=` (a mão esquerda): `grow`, uma figura que vai ficando mais cheia; `sections`, uma para cada tipo de seção; `bass`, o próprio baixo da música, com acordes nos tempos fracos.
- `--shape=` (a força): `rise`, cada vez mais até o fim; `full`, forte desde o começo; `two`, um primeiro ponto alto, um trecho calmo e depois o mais alto; `thin`, cada vez menos a partir do meio.
- `--arrival=` (a chegada ao ponto mais forte): `stop`, a música para por um momento; `push`, ela sobe correndo até ele; `hush`, antes ela cai quase a nada.

Uma resposta que não serve para a sua música é recusada, e as que servem são mostradas. Para ouvir a música com outro arranjo, acrescente `--seed=2`, `--seed=3` e assim por diante: cada vez vem o próximo conjunto de respostas da música.

Uma linha só pode pedir o que a ficha da sua técnica permite no nível do plano (`floridness`, de 1 a 5, no topo do plan.json), no compasso da
linha e no seu andamento; qualquer outra coisa é recusada antes de se tocar uma nota, mostrando o que a linha permite no lugar. Para uma técnica de
um nível mais alto, aumente juntos `floridness` e `settings.floridness`; as mãos são as de `settings.difficulty`, e uma peça que acrescenta compassos (uma introdução, um trecho
intermediário, um final) segue `settings.freedom`.

O plano automático também escolhe a forma: uma melodia que vem sozinha (uma parte) e dura menos de 75 segundos é tocada duas ou três vezes, com a força conforme a resposta acima.
Uma música que para no ponto mais forte ganha um final a partir de 3; uma melodia sozinha ganha também uma introdução a partir de 4 e, a partir de 5, um trecho antes de cada repetição da melodia. Todos esses compassos novos
são feitos da ideia da música. A linha `form:` do relatório dá os compassos da canção na ordem em que são tocados. No plan.json você pode tirar uma linha (seus compassos deixam de
ser tocados ali; o relatório nomeia os que nenhuma linha toca mais) ou acrescentar uma.

Para escrever você mesmo alguns compassos: `piano.py bars out1 5 6 --as=write` mostra os compassos 5 e 6 numa forma curta que você pode mudar; ponha-a em `write`, naquela linha do plano, e toque-o com `build`.

Cada versão vai para uma pasta nova: uma pasta que já tem uma versão nunca é sobrescrita. `auto --plan` parte do plano anterior: as quatro respostas e a força de cada linha ficam, a não ser que você decida uma resposta de novo ou acrescente `--seed` (então as que ninguém havia decidido passam para o próximo conjunto). `lock` serve para `auto --plan`; uma linha travada é
encontrada de novo pelos compassos e por quantas vezes eles já apareceram (uma canção tocada duas vezes tem duas linhas com os mesmos compassos).
Uma linha travada para a qual o novo plano não tem lugar é recusada, com a linha nomeada. Numa música com outras partes, uma linha travada
mantém as que usou, também com `build`.

Você pode dizer o que quer antes do plano automático, num arquivo pequeno (`--wishes=wishes.json`):

```json
{"wishes": [{"where": "peak", "tune": "octaves"}, {"where": "section:verse", "quiet": true}, {"where": "bars:6-9", "left": "rock"}]}
```

- `where`: `all`, `peak` (cada linha do ponto culminante), `section:<nome>` (todas as seções com esse nome, toda vez que são tocadas, com ou sem número depois dele: `section:chorus` abrange chorus1 e chorus2; uma segunda seção com o mesmo nome na canção é `<nome> 2`, uma terceira `<nome> 3`, e um nome com o seu número indica só aquela) ou `bars:<primeiro>-<último>` (os compassos da canção, contados como são tocados: uma anacruse é o compasso 1, e as repetições de uma partitura MusicXML contam a cada vez; o relatório os mostra ao lado de cada linha, e dá os números impressos onde eles diferem).
- O que um desejo pede: `tune` (um tratamento da melodia), `left` (uma figura da mão esquerda), `quiet` (true), `strong` (true: mais forte que o planejado, com as linhas na ordem de força que tinham) ou `energy` (de 0 a 1). De dois desejos para a mesma linha vale o último.
- Um desejo que não nomeia nenhuma linha, uma chave ou um nome desconhecidos, ou uma `energy` fora de 0 a 1 são recusados, mostrando o que existe.
  Os desejos que não puderam ser atendidos aparecem no relatório, linha por linha, com o motivo.

A pasta de saída contém:
- `report.txt`: o relatório em inglês simples (o que foi lido, as verificações com o que mudar, os desejos e travas, os reparos feitos no caminho,
  a forma, as linhas); `report.json` tem o mesmo e mais.
- `plan.json`: o plano, uma linha por frase.
- `arrangement.mid`: as duas mãos em MIDI.
- `arrangement.musicxml`: a partitura, para o MuseScore ou outro programa de notação: duas pautas com armadura de clave, pausas e no máximo duas vozes
  por mão; dinâmica, pedal, ligaduras, as cifras e os nomes das seções da música; e dedilhado onde um pianista precisa (`--fingering=all` imprime o de
  cada nota, menos os ornamentos; `--fingering=none` nenhum, em `auto` e `build`). Todas as notas da versão estão nela, no lugar que quem lê espera, no máximo a um oitavo
  de tempo de onde são tocadas (um acorde arpejado fica junto sob o seu sinal, os ornamentos antes da sua nota, e as colcheias com swing são escritas
  iguais, a partir de 0.58 sob a palavra Swing).
- `arrangement.json`: cada nota, como dados (seus campos `row` contam a partir de 0; plan.json e o relatório, a partir de 1).
- `song.json`: um projeto do music-production da versão para piano.

Para ouvir, com o [music-skill](https://github.com/owoevan-dev/music-skill) 0.18 ou mais recente instalado (a skill dele e o formato de projeto se chamam music-production):

```text
python <pasta da skill>/scripts/piano.py render out1 --studio=<music-production>/scripts/studio.py --config=<o config.json dela> [--draft]
```

O áudio fica em `out1/render/preview.mp3`, com `master.wav` e `master.flac` ao lado (com `--draft`, sem FLAC); a skill de música pode deixar também uma pasta `cache` em
`out1`.

</details>

<details>
<summary><b>Lead sheets</b></summary>

Um arquivo de texto: algumas linhas de cabeçalho e depois uma linha por compasso, com seus acordes e suas notas. Como em
`examples/ink.lead.txt`:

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

- `meter:` como `4/4`, `6/8` ou `7/8 = 2+2+3` (o agrupamento dos tempos); `tempo:` semínimas por minuto. Os dois também podem vir entre
  compassos: valem a partir do compasso seguinte.
- `swing: 0.67` alterna uma colcheia longa e uma curta: a primeira de cada par ocupa 0,67 da duração dele (0.5 é igual, 0.8 o máximo). As notas são escritas iguais.
  `swing: 0.6 16ths` dá swing às semicolcheias, as únicas que podem tê-lo em 6/8 e 12/8. Também pode ficar entre compassos: depois de `swing: 0.5` as notas voltam a ser iguais, e a primeira linha repetida devolve o swing (uma música tem um só swing).
- `section: <nome> <compassos>` dá nome aos compassos seguintes.
- Um compasso: seus acordes, depois `|`, depois suas notas. Um acorde no meio do compasso leva a sua posição, contada em semínimas a partir de 1: `C G7@3` (em 6/8, `@2.5` é a quarta colcheia). Uma nota é
  sua altura e sua duração em semínimas (`C5/1.5`, um terço `C5/1/3`); `r/1` é uma pausa. Um compasso pode ter menos semínimas do que indica `meter:` (termina em
  pausa). A sua última nota pode soar além da barra de compasso, enquanto o compasso seguinte pausa; uma nota ou pausa que começaria depois do fim
  do compasso é recusada, com a sua linha.

</details>

<details>
<summary><b>MusicXML e MIDI</b></summary>

- A melodia: a parte que você nomear com `--tune=<parte>` (em MusicXML, `--tune=P1:2` nomeia uma só das suas vozes); senão, em MusicXML, a voz com letra; senão, a parte cujas notas mais parecem uma melodia, compasso a compasso
  (nomes como Melody, Vocal ou Lead contam), de modo que ela pode passar de uma parte a outra e voltar. Numa música de poucas partes costuma acertar; num arranjo grande cuja melodia passa por muitos instrumentos, alguns trechos sairão de uma parte errada. O relatório diz qual parte a tem e de onde até onde. De uma parte que também
  toca acordes, como um piano numa única faixa, valem as notas mais altas que não são do acompanhamento. De uma partitura de uma ou duas partes sem letra, vale a voz da primeira que fica por cima na maioria dos compassos, e outra onde essa pausa. Um arquivo só com acordes costuma ser recusado,
  com o nome das suas partes; mas as notas mais altas dos acordes, ou uma parte que se move enquanto eles soam (um baixo, por exemplo), podem ser tomadas como melodia, e o relatório diz qual parte tomou.
- Os acordes: as cifras do MusicXML (`<harmony>`); em MIDI, os eventos de texto do fluxo que você nomear com `--chords=<faixa:tipo>` (tipo:
  `markers`, `lyrics`, `text` ou `cues`, os cue points), senão os de uma faixa chamada `chords` ou `harmony`, senão os do único fluxo que tenha acordes. Sem nenhum, eles
  são reconhecidos a partir das notas. Um arquivo cujos acordes poderiam vir de dois fluxos é recusado, com os fluxos nomeados. Um fluxo que poderia conter tanto acordes quanto nomes de seção (nomes curtos como C F G7 C) não é tomado por si só: se nenhum outro fluxo contém acordes, o arquivo é recusado com esse fluxo nomeado, e você o confirma, por exemplo com `--chords=0:cues`.
- Um projeto do music-production (`song.json`) dá a sua melodia e os seus acordes; `--tune` nomeia outra parte.
- Swing: uma partitura o indica com a palavra Swing ou Shuffle (dali até a palavra Straight), um projeto com o `performance.swing` das suas partes, e um arquivo MIDI com contratempos
  (doze no mínimo) atrasados do começo ao fim. A versão tem swing nas duas mãos.

</details>

<details>
<summary><b>Ajustes</b></summary>

- **1, o mais fácil**: a melodia em notas soltas; a mão esquerda divide cada acorde em três toques. Mesmo assim ela se move mais de uma décima, então não é fácil para quem está começando.
- **2, intermediário inicial**: a melodia em notas soltas, em alguns trechos com mais uma nota embaixo; a mão esquerda divide cada acorde em quatro toques.
- **3, bom amador**: oitavas onde a melodia é forte, colcheias seguidas na mão esquerda.
- **4, avançado**: semicolcheias na mão esquerda onde ela está mais cheia (colcheias numa música rápida), por cerca de três oitavas.
- **5, o mais difícil**: menos nos trechos calmos, a mão direita continua tocando também entre as notas da melodia, até em semicolcheias; a melodia em acordes no ponto mais forte, e oitavas no baixo.

É assim que ele faz o arranjo sozinho. As outras técnicas vêm por um pedido ou mudando uma linha do plano: 18 modos de tratar a melodia, 29 figuras da mão esquerda, 12 passagens rápidas, 11 ligações e 11 trechos de virtuosismo,
de um simples acorde sustentado a locked hands, stride e uma cadência. A ficha de cada técnica diz a partir de qual nível ela é tocada.

**As outras partes da música, e quatro ajustes em vez de um**

Uma música com outras partes além da melodia (um projeto music-production, um MusicXML ou um MIDI com banda) é arranjada com elas por padrão. Ele lê cada parte em cada seção e em cada linha (uma dobra da melodia, uma segunda voz, acordes num ritmo, acordes sustentados, uma figuração, um riff, uma linha própria, o baixo, as batidas de bumbo e caixa, as viradas e os acentos da bateria) e incorpora aquilo para que as duas mãos têm espaço: quando a mão esquerda acompanha o baixo, ela toca a linha de baixo da música, com os acordes onde cai a caixa; a partir de 2, oitavas onde uma parte dobra a melodia; a partir de 3, o que outro instrumento toca enquanto a melodia descansa, no lugar da ideia. As outras ficam de fora, e o relatório diz isso; com `parts.set`, numa linha do plano, você pode pedir qualquer uma delas. Cada nota tirada de uma parte a nomeia em arrangement.json (a bateria inteira como `drums`) e, quando corresponde a uma das notas dela, essa nota também. `--parts=none` não incorpora nenhuma dessas partes: o baixo e a bateria da música só guiam então a mão esquerda; `--parts=double,comp,drums,bass,counter` (qualquer uma delas) toma só essas. Um arquivo MIDI tocado ao vivo ou humanizado é arranjado como foi pensado: as notas próximas de uma semicolcheia ou de uma tercina de colcheias ficam exatamente ali, e as mais livres mantêm o seu momento.

```text
python <pasta da skill>/scripts/piano.py auto  <canção> out5                        cada ajuste estimado a partir da música, com sua razão
python <pasta da skill>/scripts/piano.py auto  <canção> 3 out6 --difficulty=2       tudo em 3, só a dificuldade em 2, mais fácil para as mãos
python <pasta da skill>/scripts/piano.py auto  <canção> out7 --preset=5 --form=own  o mais cheio, na forma própria da música (nada acrescentado)
```

Cada um dos quatro vai de 1.0 a 5.0:

- `--difficulty`: com que velocidade o modelo da mão consegue se mover e até onde alcança.
- `--floridness`: quanto cada mão toca. A opção define o quanto o acompanhamento da mão esquerda se enriquece, se a melodia vem em notas soltas, em oitavas ou em acordes e, acima de 4, quanto a mão direita toca entre as notas dela.
- `--freedom`: quantos compassos novos se acrescentam. A partir de 3 pode haver um final; numa melodia sozinha, também uma introdução a partir de 4 e, a partir de 5, um trecho antes de cada repetição da melodia.
- `--arc`: a amplitude da dinâmica.

`--preset=3` põe os quatro em 3, assim como um simples `3`. Os que você define têm prioridade; sem nível e sem `--preset`, os que você não define são estimados a partir da música. Também `--hand=octave|ninth|tenth` (o acorde mais largo que uma mão toca), `--form=own` (a forma própria da música uma vez: nada acrescentado, uma melodia curta não repetida) e `--colour=on` (quando volta a seção com mais linhas, no máximo duas das suas cadências com uma substituição de trítono ou a subdominante menor (iv), onde a melodia cabe; desligado por padrão). O relatório diz cada ajuste e sua razão, uma linha por seção e uma por linha do que cada parte faz ali, e qualquer lugar que ainda seja demais para uma mão só. Entre dois acordes de uma mesma mão sobra o tempo de que o braço precisa na dificuldade escolhida. O que mãos dessa dificuldade não conseguem tocar numa linha dá lugar a algo mais simples, e o relatório diz isso naquela linha.

**O modo da 0.1**: `--design=off` não faz perguntas e escolhe as técnicas de cada linha entre todas as que existem; uma música com banda leva então de meio minuto a vários minutos, e às vezes dez ou mais. Um plano feito pela 0.1 ainda pode ser tocado com `build`.

</details>

<details>
<summary><b>Limites</b></summary>

- Ele mantém a melodia, nota por nota; não compõe uma nova. Os ornamentos próprios de um instrumento não contam como notas da melodia e são omitidos: as notas ornamentais de uma partitura e, num arquivo MIDI ou num projeto do music-skill, as notas de menos de 60 ms que uma parte de sopro, de arco ou cantada (um whistle, um fiddle) toca logo antes de outra; as notas rápidas próprias de um piano ficam. De outras notas igualmente curtas, omite-se no máximo uma em cada cem. O relatório conta as duas.
- Ele não sabe dizer se uma versão é bonita. As verificações encontram o que um pianista não conseguiria tocar ou o que um ouvinte ouviria como erro;
  o resto você precisa julgar ouvindo.
- Um arquivo precisa de uma melodia e de algo de onde tirar os acordes (cifras, uma faixa de acordes ou notas em que reconhecê-los); senão é recusado,
  e o motivo é dado.
- Quando procura a melodia nas notas, pode tomar em alguns lugares uma parte errada, sobretudo num arranjo grande, às vezes sem que o relatório diga: veja a parte que o relatório dá
  como melodia e, onde estiver errada, indique a certa com `--tune`. Estes casos são conhecidos e serão corrigidos numa versão posterior:
  - melodia e acompanhamento numa só faixa, com o acompanhamento quase tão forte ou tão longo quanto a melodia: parte do acompanhamento pode entrar na melodia;
  - uma frase da melodia que a mão esquerda de um piano toca sob os acordes da direita: as notas mais altas desses acordes são tomadas como melodia;
  - uma melodia que passa de um instrumento a outro mais de uma vez dentro de um compasso pode perder uma nota ali;
  - alguns tempos cantados por outra pessoa bem no começo ou no fim, ou uma voz que canta sozinha antes de outra assumir a letra, podem ficar de fora;
  - uma mudança de andamento que dura cerca de um tempo, ou uma mudança curta e sua volta, pode não ser marcada na partitura, e uma frase que desacelera ou acelera
    do começo ao fim pode ser marcada num só andamento; o arquivo MIDI as toca como a música.
- Um desejo ou uma linha travada que as mãos não conseguem tocar é recusado ou relatado com o motivo; nada do que foi pedido some em silêncio.
- Numa partitura MusicXML, as repetições e suas casas (primeira vez, segunda vez) são tocadas; os saltos de um D.C., um D.S. ou uma coda não são seguidos: a partitura é
  lida até o fim como está escrita, e o relatório diz isso. Uma repetição dentro de outra é recusada, porque cada programa a toca do seu jeito: escreva as
  repetições por extenso na partitura ou use um arquivo MIDI exportado dela.
- Numa partitura MusicXML, se o plano foi feito com um `--tune` que nomeava uma só voz de uma parte (como `P1:2`), ou se `--tune` nomeia uma agora, e o plano antigo é mantido com o novo `--tune` (`build` ou `auto --plan`): uma linha travada ou uma linha cujo `tune` nomeia uma parte pode tocar as notas que essa parte tem na nova leitura em vez das que tinha, e um plano salvo depois dessa troca pode ser recusado quando `--tune` troca de novo. Será corrigido numa versão posterior; até lá, refaça essa versão com `auto` e o novo `--tune`, sem o plano antigo.
- A partitura tem no máximo duas vozes por mão, e as notas de um acorde dividem uma mesma figura: onde o arquivo MIDI segura uma tecla por mais
  tempo (um acorde quebrado mantido, um baixo sustentado sob a figura da mesma mão, uma nota que o pedal pega de novo), a partitura escreve a nota mais curta;
  onde ele solta antes uma nota de um acorde dentro de um compasso, a partitura pode escrevê-la tão longa quanto as outras; e qualquer
  nota pode estar escrita até meio tempo mais longa do que soa.
- Ele não faz som por si só: o music-skill renderiza as versões.
- Uma melodia sozinha leva um ou dois segundos; uma música de quatro ou cinco minutos com banda leva de alguns segundos a meio minuto, mais num computador lento.
- Compassos: as técnicas são verificadas em 58 tipos de compasso (todo agrupamento de cinco a doze colcheias em dois e três, 5/4 e 7/4 em todo agrupamento,
  e 2/4, 3/4, 4/4, 6/4, 2/2 e 3/8); em outro compasso, como 13/8, a melodia é tocada sozinha sobre acordes sustentados.
- Os erros aparecem como `ERROR: ...` com código de saída 2; uma versão que não passa numa verificação obrigatória ainda é escrita e relatada, com código 1. `doctor` sai
  com 1 quando o pacote não está como foi construído: copie a pasta de novo. `--help` depois de qualquer comando mostra como usá-lo.

</details>

## Como contribuir

Relatos de erros e impressões de escuta são bem-vindos como [issues](https://github.com/owoevan-dev/piano-paraphrase/issues), em qualquer idioma; [CONTRIBUTING.md](CONTRIBUTING.md) explica como.

## Licença

O código é [MIT](LICENSE). As técnicas vêm das nossas próprias peças para piano e da literatura (citada em cada ficha). Alguns limites das verificações (quanto tempo a melodia pode esperar numa ligação, quanto tempo um choque pode soar, quanto dois arranjos podem se parecer), com que frequência volta a ideia de uma música e o que distingue a melodia do seu acompanhamento numa parte de piano foram medidos em partituras de domínio público (edições CC BY 4.0, creditadas em [CREDITS.md](skills/piano-paraphrase/CREDITS.md)); nenhuma nota ou figura delas é usada num arranjo. piano-paraphrase não acrescenta nenhuma condição de crédito ou de licença à música que você fizer com ele. Uma música de outra pessoa mantém as próprias condições, também no arranjo.
