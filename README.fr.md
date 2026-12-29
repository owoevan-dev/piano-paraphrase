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
  <strong>Français</strong> ·
  <a href="README.pt-BR.md">Português (Brasil)</a>
</p>

<p align="center">
  <a href="https://github.com/owoevan-dev/piano-paraphrase/actions/workflows/tests.yml"><img src="https://github.com/owoevan-dev/piano-paraphrase/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-111111" alt="Licence: MIT"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-111111" alt="Python 3.10 or newer">
</p>

<p align="center"><strong>Votre chanson pour piano seul, de la plus sobre à la plus ornée.</strong></p>

piano-paraphrase arrange votre chanson pour piano seul. C'est un plugin de [music-skill](https://github.com/owoevan-dev/music-skill), et il fonctionne aussi seul, comme [agent skill](https://agentskills.io) ; music-skill n'est nécessaire que pour transformer une version en son.

Donnez-lui une mélodie avec ses accords et un niveau, de 1, le plus facile, à 5, le plus difficile. Toute la chanson est arrangée pour deux mains, avec une partition, un fichier MIDI et un rapport en mots simples. C'est rapide : chaque chanson de cette page a pris moins de dix secondes sur notre ordinateur.

Chaque note vient de règles que l'on peut lire, sans modèle audio ni réseau de neurones. La même chanson avec les mêmes réglages et la même graine donne les mêmes notes. Un plan est d'abord écrit, une ligne par phrase, et la version est jouée d'après ce plan. Si un passage ne vous plaît pas, changez sa ligne et faites-le rejouer.

> **Expérimental jusqu'à la 1.0.** Les options, le format du plan et les notes que donne un niveau peuvent encore changer : gardez les fichiers d'une version qui vous plaît. Les vérifications s'appuient sur des limites mesurées de la main, mais ne remplacent pas un pianiste : essayez la partition au piano avant de l'enseigner, de la jouer en public ou de l'imprimer.

https://github.com/user-attachments/assets/292e7509-c865-43c6-911a-1569b7e3efc1

<p align="center">Noon Comes Down the Canyon en entier, rock indé et folk-pop pour un groupe, au niveau 5<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-5.mp3">MP3</a> · <a href="examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf">partition</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/noon-comes-down-the-canyon.mp3">l'original</a></sub></p>

## Un niveau, ou quatre réglages

Un niveau de 1 à 5 est la voie rapide. Quatre mesures de la même chanson aux niveaux 1, 3 et 5 :

https://github.com/user-attachments/assets/2fdecf15-ffd2-4dad-af3d-6a1fd4c24226

<p align="center"><sub>Versions entières (MP3) : <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-1.mp3">1</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-3.mp3">3</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/noon-comes-down-the-canyon-5.mp3">5</a> &nbsp;|&nbsp; Partitions : <a href="examples/noon-comes-down-the-canyon/setting-1/arrangement.pdf">1</a> · <a href="examples/noon-comes-down-the-canyon/setting-3/arrangement.pdf">3</a> · <a href="examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf">5</a></sub></p>

Derrière le niveau, il y a quatre réglages, et chacun peut aussi se régler seul, de 1 à 5 :

- **Difficulté** : ce que les mains ont à faire, jusqu'où elles s'écartent et à quelle vitesse elles courent.
- **Ornementation** : la densité du jeu des deux mains. Elle détermine à quel point l'accompagnement de la main gauche s'enrichit, si la mélodie, là où elle est la plus forte, vient en notes seules, en octaves ou en accords et, au-delà de 4, combien la main droite joue entre ses notes.
- **Liberté** : combien de mesures nouvelles s'ajoutent. Dès 3, une fin est possible ; pour une mélodie seule, dès 4 une introduction aussi, et à 5 un passage intermédiaire.
- **Nuances** : l'écart entre le doux et le fort.

## Une conception pour chaque chanson

Avant d'arranger, il répond à quatre questions sur votre chanson et s'en tient aux réponses du début à la fin ; le rapport les donne avec leurs raisons. Si vous voulez autre chose, dites-le, ou fixez vous-même une réponse :

- **L'idée** : quelques notes de la mélodie qui reviennent de temps en temps. Ce peut être le début de la phrase qui revient le plus, les premières notes de la mélodie ou un rythme que toute la chanson partage.
- **La main gauche** : une figure de plus en plus fournie, une pour chaque type de section, ou la basse même de la chanson.
- **La force** : de plus en plus jusqu'à la fin, forte dès le début, un premier sommet avant le plus haut, ou de moins en moins à partir du milieu.
- **L'arrivée au passage le plus fort** : un arrêt, un élan vers le haut ou, soudain, presque plus de son.

## Écouter

Chaque image mène à une vidéo de la version entière, où la partition avance avec la musique.

<table>
<tr>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/72de82bf-2dc1-483d-90d3-29a3f5ade4a3"><img src="docs/images/while-the-ink-is-still-wet.jpg" alt="While the Ink Is Still Wet : une mesure de sa partition, marquée pendant qu'elle est jouée"></a><br><b><a href="https://github.com/user-attachments/assets/72de82bf-2dc1-483d-90d3-29a3f5ade4a3">While the Ink Is Still Wet</a></b><br>le dernier refrain d'une chanson de style chinois, à partir de sa mélodie et de ses accords, au niveau 3<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/while-the-ink-is-still-wet-3.mp3">MP3</a> · <a href="examples/while-the-ink-is-still-wet/setting-3/arrangement.pdf">partition</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3">l'original</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/6dc26ded-1bd2-4e2c-ae20-5c177b072555"><img src="docs/images/neon-cloverleaf.jpg" alt="Neon Cloverleaf : une mesure de sa partition, marquée pendant qu'elle est jouée"></a><br><b><a href="https://github.com/user-attachments/assets/6dc26ded-1bd2-4e2c-ae20-5c177b072555">Neon Cloverleaf</a></b><br>synthwave, au niveau 3<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/neon-cloverleaf-3.mp3">MP3</a> · <a href="examples/neon-cloverleaf/setting-3/arrangement.pdf">partition</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/neon-cloverleaf.mp3">l'original</a></sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/af0325c7-230d-4ab2-9ae4-06f50eebfaeb"><img src="docs/images/a-braid-of-three-roads.jpg" alt="A Braid of Three Roads : une mesure de sa partition, marquée pendant qu'elle est jouée"></a><br><b><a href="https://github.com/user-attachments/assets/af0325c7-230d-4ab2-9ae4-06f50eebfaeb">A Braid of Three Roads</a></b><br>un thème de fantasy aux couleurs celtiques, au niveau 4<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/a-braid-of-three-roads-4.mp3">MP3</a> · <a href="examples/a-braid-of-three-roads/setting-4/arrangement.pdf">partition</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/a-braid-of-three-roads.mp3">l'original</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/e635d653-9bfd-4716-b5e2-32b6190ac4dc"><img src="docs/images/the-haystack-beacons.jpg" alt="The Haystack Beacons : une mesure de sa partition, marquée pendant qu'elle est jouée"></a><br><b><a href="https://github.com/user-attachments/assets/e635d653-9bfd-4716-b5e2-32b6190ac4dc">The Haystack Beacons</a></b><br>une musique de bande-annonce pour grand orchestre, au niveau 5<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.2.0/the-haystack-beacons-5.mp3">MP3</a> · <a href="examples/the-haystack-beacons/setting-5/arrangement.pdf">partition</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-haystack-beacons.mp3">l'original</a></sub></td>
</tr>
</table>

Chaque version a été générée avec une seule commande, et personne n'a changé à la main une ligne du plan ni une note. music-skill les joue sur le [Salamander Grand Piano](https://rytmenpinne.wordpress.com/sounds-and-such/salamander-grandpiano/) d'Alexander Holm. Les cinq chansons sont des exemples de [music-skill](https://github.com/owoevan-dev/music-skill). Les chansons, toutes les versions pour piano et les enregistrements sont [CC0](https://creativecommons.org/publicdomain/zero/1.0/). Les partitions, fichiers MIDI, plans et rapports sont dans [examples](examples).

## Ce qu'il sait faire

- **Lit** des lead sheets, du MusicXML, du MIDI et des projets [music-skill](https://github.com/owoevan-dev/music-skill). Comme il lui faut des notes, il ne peut pas lire un enregistrement audio.
- **Écrit** une partition avec nuances, pédale, liaisons, accords chiffrés et doigtés, pour MuseScore ou un autre logiciel de notation, et un fichier MIDI des deux mains.
- **S'adapte à qui joue** : ce qui ne tient pas dans les mains du niveau choisi est retiré, la note la moins importante d'abord ; la mélodie et la basse d'un accord restent.
- **Intègre le groupe** : la ligne de basse de la chanson, les parties qui chantent avec la mélodie et ce que joue un autre instrument pendant que la mélodie se repose passent aussi au piano, d'autant plus que le niveau est élevé. Les autres sont laissées de côté, et le rapport le dit.
- **Suit vos souhaits** : le deuxième couplet plus doux, un arrêt avant le sommet, des octaves au sommet, une main gauche rock dans le refrain. Une phrase qui vous plaît peut être verrouillée.
- **Vérifie son travail** : la mélodie gardée et devant, l'écart, un grave clair, aucun frottement avec la mélodie, une pédale propre. Une faute est indiquée avec ses mesures et ce qu'il faut changer.
- **Se lance** comme skill d'un agent, à la main, ou comme plugin de music-skill.

## Démarrage rapide

1. **Installez-le.** Dans Claude Code :

   ```
   /plugin marketplace add owoevan-dev/piano-paraphrase
   /plugin install piano-paraphrase@piano-paraphrase
   ```

   Dans la Codex CLI : `codex plugin marketplace add owoevan-dev/piano-paraphrase`, puis `codex plugin add piano-paraphrase@piano-paraphrase`. Autres agents : `npx skills add owoevan-dev/piano-paraphrase`. Il ne demande que Python 3.10 ou plus récent. [Autres façons](#install).
2. **Demandez une version** en mots simples, avec le fichier de votre chanson :

   > Arrange song.mid pour piano seul, pour quelqu'un de niveau intermédiaire.

   > Rends le deuxième couplet plus doux et garde le dernier refrain tel quel.

   > Fais un arrêt avant le sommet et utilise un accompagnement de main gauche différent pour chaque type de section.
3. **Ouvrez la partition**, `arrangement.musicxml`, dans MuseScore ou un autre logiciel de notation, ou le fichier MIDI dans une station de travail audionumérique (DAW).

## Comment il fonctionne

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline.fr-dark.svg">
    <img src="docs/images/pipeline.fr.svg" alt="Lire, Planifier, Jouer, Vérifier, Écrire" width="900">
  </picture>
</p>

<details>
<summary><b>Les étapes en détail</b></summary>

- **Une conception, puis un plan.** Il répond aux quatre questions ci-dessus, puis écrit le plan, une ligne par phrase : le traitement de la mélodie (notes seules, octaves, accords),
  ce que fait la main gauche, où l'idée revient, la façon dont la ligne mène à la suivante, les nuances, le tempo et la pédale, et en mots la raison de chaque choix.
- **Des notes qu'un pianiste peut jouer.** Un modèle de la main (écart, vitesse, durée pendant laquelle une touche doit rester enfoncée) décide de ce
  qui tient au niveau choisi ; ce qui ne tient pas est retiré, la note la moins importante d'abord. La mélodie et la basse d'un accord ne partent
  jamais ; un saut de la mélodie trop rapide pour la main de ce niveau reste aussi, et le rapport le compte.
- **Vérifications.** La mélodie gardée et entendue, l'écart, une touche une note, pas de silence non voulu, un grave clair, aucun frottement avec la
  mélodie, les notes qui définissent chaque accord (et, pour les accords de jazz, chaque tension écrite), la mélodie devant, une pédale propre. Une
  faute est indiquée avec ses mesures et ce qu'il faut changer.
- **81 techniques**, chacune avec sa fiche : les mesures, niveaux et tempos pour lesquels elle est faite, sa source, et le motif qui doit se trouver
  dans les notes finales pour qu'elle compte.

</details>

## En savoir plus

<a id="install"></a>

<details>
<summary><b>Installation</b></summary>

Il fonctionne partout où votre agent peut lancer Python 3.10 ou plus récent, et ne demande rien d'autre.

**Claude Code** (recommandé) :

```
/plugin marketplace add owoevan-dev/piano-paraphrase
/plugin install piano-paraphrase@piano-paraphrase
```

Pour mettre à jour : dans `/plugin`, ouvrez-le sous l'onglet Installed et choisissez **Update now**, ou lancez `claude plugin update piano-paraphrase@piano-paraphrase` dans un terminal.

**Codex CLI** :

```
codex plugin marketplace add owoevan-dev/piano-paraphrase
codex plugin add piano-paraphrase@piano-paraphrase
```

Pour mettre à jour : `codex plugin marketplace upgrade piano-paraphrase`, puis de nouveau `codex plugin add piano-paraphrase@piano-paraphrase`.

**Autres agents** : `npx skills add owoevan-dev/piano-paraphrase` (pour mettre à jour, `npx skills update`), ou copiez le dossier `skills/piano-paraphrase` dans le dossier des skills de votre agent (celui de Claude Code est `~/.claude/skills/`, celui de Codex `~/.codex/skills/`).

**Comme plugin de music-skill** (0.18 ou plus récent), pour l'appliquer à un projet music-skill. Un plugin de ce genre s'exécute avec vos propres droits ; music-skill ne l'active donc qu'avec `--code` :

```
python <music-skill>/scripts/studio.py plugin add https://github.com/owoevan-dev/piano-paraphrase@<commit id> --config config.json --output config2.json --yes
python <music-skill>/scripts/studio.py plugin enable piano-paraphrase --code --config config2.json --output config3.json
python <music-skill>/scripts/studio.py run piano-paraphrase arrange --project song.json --setting=3 --config config3.json --output out1
```

La version est écrite dans `out1/version`. `arrange` prend les options de `auto` (plus bas) et, sans projet, `--song=` ; `build` prend `--plan=`, un plan que vous avez changé. Un plugin s'exécute dans son propre dossier : donnez chaque fichier par son chemin complet.

**À la main** : la commande est `python <dossier de la skill>/scripts/piano.py` (`python3` sur la plupart des systèmes macOS et Linux) ; lancez-la depuis votre propre dossier, là où sont vos chansons et vos dossiers de sortie. Vérifiez l'installation avec `python <dossier de la skill>/scripts/piano.py doctor` : il affiche la version de Python, contrôle chaque fichier avec `MANIFEST.sha256` et arrange l'exemple.

Il lit les fichiers que vous nommez, n'écrit que dans le dossier que vous nommez (`doctor`, dans un dossier temporaire qu'il supprime), jamais par-dessus un fichier qui s'y trouve, et n'a aucun code réseau : [PRIVACY.md](PRIVACY.md).

</details>

<details>
<summary><b>Utilisation</b></summary>

La voie habituelle est **d'abord l'automatique, ensuite les réglages**. Avec l'exemple fourni dans le paquet :

```text
python <dossier de la skill>/scripts/piano.py auto  <dossier de la skill>/examples/ink.lead.txt 3 out1
        une conception, un plan, ses notes, les fichiers et le rapport (lisez out1/report.txt, puis out1/plan.json)
python <dossier de la skill>/scripts/piano.py auto  <chanson> 3 out2 --arrival=stop --left=sections
        ce que vous fixez est respecté, la chanson répond au reste
python <dossier de la skill>/scripts/piano.py build <chanson> out1/plan.json out3
        le plan tel que vous l'avez changé, rejoué, chaque ligne comme elle est écrite (une technique que les mains ne peuvent pas tenir là cède la place, et le rapport le dit)
python <dossier de la skill>/scripts/piano.py auto  <chanson> 3 out4 --plan=out1/plan.json
        un nouveau plan automatique qui garde les lignes marquées "lock": true
```

Les quatre questions ont ces réponses :

- `--idea=` (l'idée) : `returning`, le début de la phrase qui revient le plus, souvent le refrain ; `first`, les premières notes de la mélodie ; `rhythm`, le rythme que partagent beaucoup de ses mesures.
- `--left=` (la main gauche) : `grow`, une figure de plus en plus fournie ; `sections`, une pour chaque type de section ; `bass`, la basse même de la chanson, avec des accords sur les temps faibles.
- `--shape=` (la force) : `rise`, de plus en plus jusqu'à la fin ; `full`, forte dès le début ; `two`, un premier sommet, un moment calme, puis le plus haut ; `thin`, de moins en moins à partir du milieu.
- `--arrival=` (l'arrivée au passage le plus fort) : `stop`, la musique s'arrête un instant ; `push`, elle s'élance vers le haut ; `hush`, elle tombe d'abord presque à rien.

Une réponse qui ne convient pas à votre chanson est refusée, et celles qui conviennent sont indiquées. Pour entendre la chanson arrangée autrement, ajoutez `--seed=2`, `--seed=3`, etc. : chaque fois vient la série de réponses suivante de la chanson.

Une ligne ne peut demander que ce que la fiche de sa technique permet au niveau du plan (`floridness`, de 1 à 5, en tête de plan.json), dans la
mesure de la ligne et à son tempo ; tout le reste est refusé avant qu'une note soit jouée, avec ce que la ligne permet à la place. Pour une technique
d'un niveau plus haut, montez ensemble `floridness` et `settings.floridness` ; les mains sont celles de `settings.difficulty`, et un passage qui ajoute des mesures
(une introduction, un passage intermédiaire, une fin) dépend de `settings.freedom`.

Le plan automatique choisit aussi la forme : une mélodie qui vient seule (une partie) et dure moins de 75 secondes est jouée deux ou trois fois, sa force selon la réponse ci-dessus.
Une chanson qui s'arrête à son plus fort reçoit une fin dès 3 ; une mélodie seule reçoit aussi une introduction dès 4 et, dès 5, un passage avant chaque reprise de la mélodie. Toutes ces mesures nouvelles sont faites
de l'idée de la chanson. La ligne `form:` du rapport donne les mesures de la chanson dans l'ordre où elles sont jouées. Dans plan.json, vous pouvez retirer une ligne (ses mesures ne
sont alors pas jouées à cet endroit ; le rapport nomme celles qu'aucune ligne ne joue plus) ou en ajouter une.

Pour écrire vous-même quelques mesures : `piano.py bars out1 5 6 --as=write` affiche les mesures 5 et 6 sous une forme courte que vous pouvez changer ; mettez-la dans `write`, à cette ligne du plan, et jouez-le avec `build`.

Chaque version va dans un nouveau dossier : un dossier qui contient déjà une version n'est jamais écrasé. `auto --plan` part du plan antérieur : ses quatre réponses et la force de chaque ligne restent, sauf si vous fixez une réponse à nouveau ou ajoutez `--seed` (alors celles que personne n'avait fixées passent à la série suivante). `lock` sert à `auto --plan` ;
une ligne verrouillée est retrouvée par ses mesures et par la fois où ces mesures reviennent (une chanson jouée deux fois a deux lignes aux mêmes
mesures). Une ligne verrouillée pour laquelle le nouveau plan n'a pas de place est refusée, la ligne étant nommée. Si le morceau a
d'autres parties, une ligne verrouillée garde celles qu'elle a prises, avec `build` aussi.

Vous pouvez dire ce que vous voulez avant le plan automatique, dans un petit fichier (`--wishes=wishes.json`) :

```json
{"wishes": [{"where": "peak", "tune": "octaves"}, {"where": "section:verse", "quiet": true}, {"where": "bars:6-9", "left": "rock"}]}
```

- `where` : `all`, `peak` (chaque ligne du point culminant), `section:<nom>` (toutes les sections de ce nom, chaque fois qu'elles sont jouées, avec ou sans numéro à la suite : `section:chorus` désigne à la fois chorus1 et chorus2 ; une deuxième section du même nom dans la chanson est `<nom> 2`, une troisième `<nom> 3`, et un nom suivi de son numéro ne désigne que celle-là), ou `bars:<première>-<dernière>` (les mesures de la chanson, comptées comme elles sont jouées : une levée est la mesure 1, et les reprises d'une partition MusicXML comptent à chaque fois ; le rapport les montre à
  côté de chaque ligne, et donne les numéros imprimés là où ils diffèrent).
- Ce qu'un souhait demande : `tune` (un traitement de la mélodie), `left` (une figure de main gauche), `quiet` (true), `strong` (true : plus fort que prévu, les lignes gardant leur ordre d'intensité) ou `energy` (de 0 à 1). De deux souhaits pour la même ligne, le dernier l'emporte.
- Un souhait qui ne nomme aucune ligne, une clé ou un nom inconnus, ou une `energy` hors de 0 à 1 sont refusés, avec ce qui existe. Un souhait
  qu'une ligne ne peut pas tenir est signalé dans le rapport, ligne par ligne, avec la raison.

Le dossier de sortie contient :
- `report.txt` : le rapport, en anglais simple (ce qui a été lu, les vérifications avec ce qu'il faut changer, les souhaits et les verrous, les
  réparations faites en chemin, la forme, les lignes) ; `report.json` contient la même chose et davantage.
- `plan.json` : le plan, une ligne par phrase.
- `arrangement.mid` : les deux mains en MIDI.
- `arrangement.musicxml` : la partition, pour MuseScore ou un autre logiciel de notation : deux portées avec armure, silences et deux voix au plus
  par main ; les nuances, la pédale, les liaisons, les chiffrages d’accords et les noms des sections du morceau ; et des doigtés là où un pianiste en a
  besoin (`--fingering=all` imprime celui de chaque note sauf des ornements, `--fingering=none` aucun, dans `auto` et `build`). Chaque note de la version s’y trouve à la
  place où on l’attend en lisant, à un huitième de temps au plus de là où elle est jouée (un accord arpégé est écrit d'un bloc sous son signe, les ornements avant
  leur note, et les croches swinguées sont écrites égales, à partir de 0.58 sous le mot Swing).
- `arrangement.json` : chaque note, en données (ses champs `row` comptent depuis 0 ; plan.json et le rapport, depuis 1).
- `song.json` : un projet music-production de la version pour piano.

Pour l'entendre, avec [music-skill](https://github.com/owoevan-dev/music-skill) 0.18 ou plus récent installé (sa skill et son format de projet s'appellent music-production) :

```text
python <dossier de la skill>/scripts/piano.py render out1 --studio=<music-production>/scripts/studio.py --config=<son config.json> [--draft]
```

L'audio arrive dans `out1/render/preview.mp3`, avec `master.wav` et `master.flac` à côté (avec `--draft`, sans FLAC) ; la skill de musique peut aussi laisser un dossier `cache`
dans `out1`.

</details>

<details>
<summary><b>Partitions mélodie-accords (lead sheets)</b></summary>

Un fichier texte : quelques lignes d'en-tête, puis une ligne par mesure, avec ses accords et ses notes. Comme dans `examples/ink.lead.txt` :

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

- `meter:` par exemple `4/4`, `6/8` ou `7/8 = 2+2+3` (le groupement des temps) ; `tempo:` noires par minute. L'une et l'autre peuvent aussi se
  trouver entre deux mesures : elles valent à partir de la mesure suivante.
- `swing: 0.67` fait alterner une croche longue et une brève : la première de chaque paire prend 0,67 de sa durée (0.5 est égal, 0.8 le maximum). Les notes sont écrites
  égales. `swing: 0.6 16ths` fait swinguer les doubles croches, les seules qui le peuvent en 6/8 et 12/8. La ligne peut aussi se placer entre deux mesures : après `swing: 0.5`, les notes redeviennent égales, et la première ligne répétée les fait swinguer de nouveau (un morceau n'a qu'un seul swing).
- `section: <nom> <mesures>` nomme les mesures qui suivent.
- Une mesure : ses accords, puis `|`, puis ses notes. Un accord en cours de mesure porte sa position, comptée en noires à partir de 1 : `C G7@3` (en 6/8, `@2.5` est la quatrième croche). Une note est sa
  hauteur et sa durée en noires (`C5/1.5`, un tiers `C5/1/3`) ; `r/1` est un silence. Une mesure peut compter moins de temps que son chiffrage (elle finit sur un
  silence). Sa dernière note peut sonner au-delà de la barre de mesure, la mesure suivante se taisant pendant ce temps ; une note ou un silence qui
  commencerait après la fin de la mesure est refusé, avec sa ligne.

</details>

<details>
<summary><b>MusicXML et MIDI</b></summary>

- La mélodie : la partie que vous nommez avec `--tune=<partie>` (en MusicXML, `--tune=P1:2` nomme une seule de ses voix) ; sinon, en MusicXML, la voix avec des paroles ; sinon la partie dont les notes ressemblent le plus à une
  mélodie, mesure par mesure (des noms comme Melody, Vocal ou Lead comptent), si bien qu'elle peut passer d'une partie à l'autre et revenir. Dans un morceau de peu de parties, c'est le plus souvent juste ; dans un grand arrangement dont la mélodie passe par de nombreux instruments, quelques passages viendront d'une mauvaise partie. Le rapport dit quelle partie l'a, et de quelle mesure à quelle mesure. D'une partie qui joue aussi des accords, comme un piano sur une seule piste, on prend les notes les plus hautes qui ne sont pas de l'accompagnement. D'une partition d'une ou deux parties sans paroles, c'est la voix de la première qui est la plus haute dans le plus grand nombre de mesures, et une autre là où celle-ci se tait. Un fichier qui n'a que des accords est le plus souvent refusé, avec le nom de ses parties ; mais les notes les plus hautes des accords, ou une partie qui bouge pendant qu'ils tiennent (une basse, par exemple), peuvent être prises pour la mélodie, et le rapport dit quelle partie a été prise.
- Les accords : les chiffrages de MusicXML (`<harmony>`) ; en MIDI, les événements texte du flux que vous nommez avec `--chords=<piste:sorte>`
  (sorte : `markers`, `lyrics`, `text` ou `cues`, les points de repère), sinon ceux d'une piste nommée `chords` ou `harmony`, sinon ceux du seul flux qui porte des accords.
  Sans aucun, ils sont reconnus à partir des notes. Un fichier dont les accords pourraient venir de deux flux est refusé, les flux étant nommés. Un flux qui pourrait porter aussi bien des accords que des noms de section (des noms courts comme C F G7 C) n'est pas pris de lui-même : si aucun autre flux ne porte d'accords, le fichier est refusé et ce flux est nommé, et vous le confirmez, par exemple avec `--chords=0:cues`.
- Un projet music-production (`song.json`) donne sa mélodie et ses accords ; `--tune` en nomme une autre partie.
- Swing : une partition le dit par le mot Swing ou Shuffle (de là jusqu'au mot Straight), un projet par le `performance.swing` de ses parties, un fichier MIDI par des contretemps (douze au moins) en
  retard d'un bout à l'autre. La version swingue alors aux deux mains.

</details>

<details>
<summary><b>Réglages</b></summary>

- **1, le plus facile** : la mélodie en notes seules ; la main gauche répartit chaque accord en trois frappes. Elle se déplace tout de même de plus d'une dixième : ce n'est pas facile pour un débutant.
- **2, début du niveau intermédiaire** : la mélodie en notes seules, par endroits avec une note de plus dessous ; la main gauche répartit chaque accord en quatre frappes.
- **3, bon amateur** : des octaves là où la mélodie est forte, des croches continues à la main gauche.
- **4, avancé** : des doubles croches à la main gauche là où elle est la plus fournie (des croches dans une chanson rapide), sur environ trois octaves.
- **5, le plus difficile** : sauf dans les passages calmes, la main droite continue aussi de jouer entre les notes de la mélodie, jusqu'en doubles croches ; la mélodie en accords au passage le plus fort, et des octaves à la basse.

Voilà ce qu'il arrange de lui-même. Les autres techniques viennent par un souhait ou en changeant une ligne du plan : 18 traitements de la mélodie, 29 figures de main gauche, 12 traits, 11 enchaînements et 11 passages de bravoure,
d'un simple accord tenu aux locked hands, au stride et à une cadence. La fiche de chaque technique dit à partir de quel niveau elle est jouée.

**Les autres parties du morceau, et quatre réglages au lieu d'un**

Un morceau qui a d'autres parties que la mélodie (un projet music-production, un MusicXML ou un MIDI avec un groupe) est arrangé avec elles par défaut. Il lit chaque partie dans chaque section et chaque ligne (un doublement de la mélodie, une seconde voix, des accords rythmés, des accords tenus, une figuration, un riff, une ligne indépendante, la basse, les coups de grosse caisse et de caisse claire, les breaks et les accents de la batterie) et reprend ce pour quoi les deux mains ont de la place : là où la main gauche suit la basse, elle joue la ligne de basse du morceau, ses accords là où tombe la caisse claire ; dès 2, des octaves là où une partie double la mélodie ; dès 3, ce que joue un autre instrument pendant que la mélodie se repose, à la place de l'idée. Les autres sont laissées de côté, et le rapport le dit ; `parts.set`, dans une ligne du plan, permet de demander n'importe laquelle. Chaque note prise d'une partie la nomme dans arrangement.json (la batterie entière comme `drums`) et, quand elle correspond à l'une de ses notes, cette note aussi. `--parts=none` ne reprend aucune de ces parties : la basse et la batterie du morceau ne font plus que guider la main gauche ; `--parts=double,comp,drums,bass,counter` (n'importe lesquelles) ne prend que celles-là. Un fichier MIDI joué en direct ou humanisé est arrangé tel qu'il était pensé : chaque note sur la double croche ou le triolet de croches voisin, une note plus libre à son propre moment.

```text
python <dossier de la skill>/scripts/piano.py auto  <chanson> out5                        chaque réglage estimé d'après le morceau, avec sa raison
python <dossier de la skill>/scripts/piano.py auto  <chanson> 3 out6 --difficulty=2       tout à 3, seule la difficulté à 2, plus facile pour les mains
python <dossier de la skill>/scripts/piano.py auto  <chanson> out7 --preset=5 --form=own  le plus riche, dans la forme propre du morceau (rien d’ajouté)
```

Chacun des quatre va de 1.0 à 5.0 :

- `--difficulty` : à quelle vitesse le modèle de la main peut se déplacer et jusqu'où il peut s'écarter.
- `--floridness` : la densité du jeu des deux mains. L'option détermine à quel point l'accompagnement de la main gauche s'enrichit, si la mélodie vient en notes seules, en octaves ou en accords et, au-delà de 4, combien la main droite joue entre ses notes.
- `--freedom` : combien de mesures nouvelles s'ajoutent. Dès 3, une fin est possible ; pour une mélodie seule, une introduction aussi dès 4 et, dès 5, un passage avant chaque reprise de la mélodie.
- `--arc` : l'étendue des nuances.

`--preset=3` met les quatre à 3, de même qu'un simple `3`. Ceux que vous réglez vous-même ont la priorité ; sans niveau ni `--preset`, ceux que vous ne réglez pas sont estimés d'après le morceau. Aussi `--hand=octave|ninth|tenth` (l'accord le plus large qu'une main frappe), `--form=own` (la forme propre du morceau une fois : rien d'ajouté, une mélodie courte non rejouée) et `--colour=on` (quand revient la section qui a le plus de lignes, au plus deux de ses cadences avec une substitution tritonique ou la sous-dominante mineure (iv), là où la mélodie convient ; désactivé par défaut). Le rapport donne chaque réglage et sa raison, une ligne par section et une par ligne de ce que fait chaque partie à cet endroit, et tout endroit qui reste de trop pour une seule main. Entre deux accords d'une même main, il reste le temps dont le bras a besoin à la difficulté choisie. Ce que des mains de cette difficulté ne peuvent pas jouer dans une ligne cède la place à quelque chose de plus simple, et le rapport le dit à cette ligne.

**La manière de 0.1** : `--design=off` ne pose aucune question et choisit les techniques de chaque ligne parmi toutes celles qui existent ; un morceau avec un groupe prend alors d'une demi-minute à plusieurs minutes, et parfois dix ou plus. Un plan fait par 0.1 peut toujours être joué avec `build`.

</details>

<details>
<summary><b>Limites</b></summary>

- Il garde la mélodie, note pour note ; il n'en compose pas de nouvelle. Les ornements propres à un instrument ne comptent pas comme notes de la mélodie et sont omis : les petites notes d'une partition et, dans un fichier MIDI ou un projet music-skill, les notes de moins de 60 ms qu'une partie à vent, à archet ou chantée (un whistle, un fiddle) joue juste avant une autre ; les notes rapides propres à un piano restent. Des autres notes aussi courtes, une sur cent au plus est omise. Le rapport compte les deux.
- Il ne peut pas dire si une version est belle. Les vérifications trouvent ce qu'un pianiste ne pourrait pas jouer ou ce qu'un auditeur entendrait
  comme une erreur ; pour le reste, c'est à vous de juger à l'oreille.
- Un fichier a besoin d'une mélodie et de quelque chose d'où tirer les accords (des chiffrages, une piste d'accords, ou des notes où les reconnaître) ;
  sinon il est refusé, et la raison est donnée.
- Quand il cherche la mélodie dans les notes, il peut prendre par endroits une mauvaise partie, surtout dans un grand arrangement, parfois sans que le rapport le dise : regardez la partie que le
  rapport donne pour la mélodie et, là où elle est fausse, nommez la bonne avec `--tune`. Ces cas sont connus, et une version suivante les corrigera :
  - mélodie et accompagnement sur une seule piste, l'accompagnement presque aussi fort ou aussi long que la mélodie : une partie de l'accompagnement peut entrer dans la mélodie ;
  - une phrase de la mélodie que la main gauche d'un piano joue sous les accords de la main droite : les notes les plus hautes de ces accords sont prises pour la mélodie ;
  - une mélodie qui passe d'un instrument à l'autre plus d'une fois dans une mesure peut y perdre une note ;
  - quelques temps chantés par une autre personne tout au début ou à la fin, ou une voix qui chante seule avant qu'une autre ne prenne les paroles, peuvent manquer ;
  - un changement de tempo qui dure environ un temps, ou un bref changement et son retour, peut ne pas être noté sur la partition, et une phrase qui ralentit ou accélère
    d'un bout à l'autre peut y être notée à un seul tempo ; le fichier MIDI les joue comme le morceau.
- Un souhait ou une ligne verrouillée que les mains ne peuvent pas jouer est refusé ou signalé avec la raison ; rien de ce qui est demandé ne
  disparaît en silence.
- Dans une partition MusicXML, les reprises et leurs fins (première fois, deuxième fois) sont jouées ; les sauts d'un D.C., d'un D.S. ou d'une coda ne sont pas suivis : la
  partition est lue jusqu'au bout telle qu'elle est écrite, et le rapport le dit. Une reprise à l'intérieur d'une autre est refusée, car chaque logiciel la joue à sa
  façon : écrivez les reprises en toutes notes dans la partition, ou prenez un fichier MIDI exporté.
- Dans une partition MusicXML, si le plan a été fait avec un `--tune` qui nommait une seule voix d'une partie (comme `P1:2`), ou si `--tune` en nomme une maintenant, et que l'ancien plan est gardé avec le nouveau `--tune` (`build` ou `auto --plan`) : une ligne verrouillée ou une ligne dont le `tune` nomme une partie peut jouer les notes que cette partie a selon la nouvelle lecture au lieu de celles qu'elle avait, et un plan enregistré après un tel changement peut être refusé quand `--tune` change de nouveau. Ce sera corrigé dans une version ultérieure ; d'ici là, refaites cette version avec `auto` et le nouveau `--tune`, sans l'ancien plan.
- La partition a deux voix au plus par main, et les notes d'un accord partagent une même valeur : là où le fichier MIDI tient une touche plus
  longtemps (un accord brisé tenu, une basse tenue sous la figure de la même main, une note que la pédale reprend), la partition écrit la note plus courte ; là
  où il lâche plus tôt une note d'un accord à l'intérieur d'une mesure, la partition peut l'écrire aussi longue que les autres ; et toute
  note peut y être écrite jusqu'à un demi-temps plus longue qu'elle ne sonne.
- Il ne produit aucun son lui-même : music-skill fait le rendu de ses versions.
- Une mélodie seule prend une ou deux secondes ; une chanson de quatre ou cinq minutes avec un groupe prend de quelques secondes à une demi-minute, davantage sur un ordinateur lent.
- Mesures : ses techniques sont vérifiées dans 58 types de mesure (chaque groupement de cinq à douze croches en deux et en trois, 5/4 et 7/4 dans chaque
  groupement, ainsi que 2/4, 3/4, 4/4, 6/4, 2/2 et 3/8) ; dans une autre mesure, comme 13/8, la mélodie est jouée seule sur des accords tenus.
- Les erreurs s'affichent comme `ERROR: ...` avec le code de sortie 2 ; une version qui échoue à une vérification obligatoire est tout de même écrite et signalée, avec le
  code 1. `doctor` sort avec 1 quand le paquet n'est pas tel qu'il a été construit : copiez de nouveau le dossier. `--help` après n'importe quelle
  commande en affiche l'usage.

</details>

## Contribuer

Les rapports de bogue et les remarques d'écoute sont bienvenus sous forme d'[issues](https://github.com/owoevan-dev/piano-paraphrase/issues), dans toutes les langues ; [CONTRIBUTING.md](CONTRIBUTING.md) dit comment faire.

## Licence

Le code est sous licence [MIT](LICENSE). Les techniques viennent de nos propres pièces pour piano et de la littérature (citée sur chaque fiche). Certaines limites des vérifications (combien de temps la mélodie peut attendre à un enchaînement, combien de temps un frottement peut sonner, à quel point deux arrangements peuvent se ressembler), la fréquence à laquelle revient l'idée d'une chanson et ce qui distingue la mélodie de son accompagnement dans une partie de piano ont été mesurés sur des partitions du domaine public (éditions CC BY 4.0, créditées dans [CREDITS.md](skills/piano-paraphrase/CREDITS.md)) ; aucune note ni figure de celles-ci n'est utilisée dans un arrangement. piano-paraphrase n'ajoute aucune condition de crédit ni de licence à la musique que vous faites avec lui. Un morceau de quelqu'un d'autre garde ses propres conditions, dans l'arrangement aussi.
