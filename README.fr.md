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

En bref : piano-paraphrase est une [Agent Skill](https://agentskills.io) qui arrange votre chanson pour piano seul. Donnez-lui une mélodie avec ses accords et un niveau, de 1, le plus facile, à 5, pour les mains d'un concertiste. Toute la chanson est arrangée pour deux mains, avec une partition, un fichier MIDI et un rapport en mots simples.

Chaque note vient de règles lisibles : aucun modèle audio, aucun réseau de neurones, et la même chanson avec les mêmes réglages et la même graine donne les mêmes notes. Derrière les notes, il y a un plan, une ligne par phrase. Un passage ne vous plaît pas ? Changez sa ligne et faites-le rejouer.

Elle fonctionne seule ou comme plugin de [music-skill](https://github.com/owoevan-dev/music-skill), qui n'est nécessaire que pour transformer une version en son. Elle n'arrange pas aussi bien que Claude Opus quand il écrit lui-même les notes, mais elle est rapide : chaque chanson de cette page a pris moins d'une minute.

> **Expérimental jusqu'à la 1.0.** Les options, le format du plan et les notes que donne un niveau peuvent encore changer : gardez les fichiers d'une version qui vous plaît. Les vérifications s'appuient sur des limites mesurées de la main, mais ne remplacent pas un pianiste : essayez la partition au piano avant de l'enseigner, de la jouer en public ou de l'imprimer.

https://github.com/user-attachments/assets/5cadb875-a290-4b72-96e5-8a15ac5b5638

<p align="center">Noon Comes Down the Canyon en entier, rock indé et folk-pop pour un groupe, au niveau 5<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/noon-comes-down-the-canyon-5.mp3">MP3</a> · <a href="examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf">partition</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/noon-comes-down-the-canyon.mp3">l'original</a></sub></p>

## Un niveau, ou quatre réglages

Un niveau de 1 à 5 est la voie rapide. Quatre mesures de la même chanson aux niveaux 1, 3 et 5 :

https://github.com/user-attachments/assets/0655cb86-ad98-4aaf-8183-e696b66f4a27

<p align="center"><sub>Versions entières (MP3) : <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/noon-comes-down-the-canyon-1.mp3">1</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/noon-comes-down-the-canyon-3.mp3">3</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/noon-comes-down-the-canyon-5.mp3">5</a> &nbsp;|&nbsp; Partitions : <a href="examples/noon-comes-down-the-canyon/setting-1/arrangement.pdf">1</a> · <a href="examples/noon-comes-down-the-canyon/setting-3/arrangement.pdf">3</a> · <a href="examples/noon-comes-down-the-canyon/setting-5/arrangement.pdf">5</a></sub></p>

Derrière le niveau, il y a quatre réglages, et chacun peut aussi se régler seul, de 1 à 5 :

- **Difficulté** : ce que les mains ont à faire, jusqu'où elles s'écartent et à quelle vitesse elles courent.
- **Ornementation** : à quel point la texture est fournie et ornée.
- **Liberté** : ce qui s'ajoute à la chanson : une introduction, un trait ou une cadence vers le sommet, une fin.
- **Nuances** : l'écart entre le doux et le fort.

## Écouter

Chaque image mène à une vidéo de la version entière, où la partition avance avec la musique.

<table>
<tr>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/db0d086f-8393-4c84-a139-24ae590b57ad"><img src="docs/images/while-the-ink-is-still-wet.jpg" alt="While the Ink Is Still Wet : une mesure de sa partition, marquée pendant qu'elle est jouée"></a><br><b><a href="https://github.com/user-attachments/assets/db0d086f-8393-4c84-a139-24ae590b57ad">While the Ink Is Still Wet</a></b><br>le dernier refrain d'une chanson de style chinois, à partir de sa mélodie et de ses accords, au niveau 3<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/while-the-ink-is-still-wet-3.mp3">MP3</a> · <a href="examples/while-the-ink-is-still-wet/setting-3/arrangement.pdf">partition</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3">l'original</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/82c4d1d9-7b34-42c8-8780-0f5d18b38373"><img src="docs/images/neon-cloverleaf.jpg" alt="Neon Cloverleaf : une mesure de sa partition, marquée pendant qu'elle est jouée"></a><br><b><a href="https://github.com/user-attachments/assets/82c4d1d9-7b34-42c8-8780-0f5d18b38373">Neon Cloverleaf</a></b><br>synthwave, au niveau 3<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/neon-cloverleaf-3.mp3">MP3</a> · <a href="examples/neon-cloverleaf/setting-3/arrangement.pdf">partition</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/neon-cloverleaf.mp3">l'original</a></sub></td>
</tr>
<tr>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/6b540c83-4a01-4bd3-8038-69837fc79e97"><img src="docs/images/a-braid-of-three-roads.jpg" alt="A Braid of Three Roads : une mesure de sa partition, marquée pendant qu'elle est jouée"></a><br><b><a href="https://github.com/user-attachments/assets/6b540c83-4a01-4bd3-8038-69837fc79e97">A Braid of Three Roads</a></b><br>un thème de fantasy aux couleurs celtiques, au niveau 4<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/a-braid-of-three-roads-4.mp3">MP3</a> · <a href="examples/a-braid-of-three-roads/setting-4/arrangement.pdf">partition</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/a-braid-of-three-roads.mp3">l'original</a></sub></td>
<td width="50%" valign="top"><a href="https://github.com/user-attachments/assets/caabe207-1e23-4c37-abf7-d0d0dc9a369a"><img src="docs/images/the-haystack-beacons.jpg" alt="The Haystack Beacons : une mesure de sa partition, marquée pendant qu'elle est jouée"></a><br><b><a href="https://github.com/user-attachments/assets/caabe207-1e23-4c37-abf7-d0d0dc9a369a">The Haystack Beacons</a></b><br>une musique de bande-annonce pour grand orchestre, au niveau 5<br><sub><a href="https://github.com/owoevan-dev/piano-paraphrase/releases/download/v0.1.0/the-haystack-beacons-5.mp3">MP3</a> · <a href="examples/the-haystack-beacons/setting-5/arrangement.pdf">partition</a> · <a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-haystack-beacons.mp3">l'original</a></sub></td>
</tr>
</table>

Chaque version est ce qu'une seule commande a écrit : aucune ligne du plan et aucune note n'a été changée à la main. music-skill les joue sur le [Salamander Grand Piano](https://rytmenpinne.wordpress.com/sounds-and-such/salamander-grandpiano/) d'Alexander Holm. Les cinq chansons sont des exemples de [music-skill](https://github.com/owoevan-dev/music-skill). Les chansons, toutes les versions pour piano et les enregistrements sont [CC0](https://creativecommons.org/publicdomain/zero/1.0/). Les partitions, fichiers MIDI, plans et rapports sont dans [examples](examples).

## Ce qu'il sait faire

- **Lit** des lead sheets, du MusicXML, du MIDI et des projets [music-skill](https://github.com/owoevan-dev/music-skill) : des notes, pas des enregistrements.
- **Écrit** une partition avec nuances, pédale, liaisons, accords chiffrés et doigtés, pour MuseScore ou un autre logiciel de notation, et un fichier MIDI des deux mains.
- **S'adapte à qui joue** : ce qui ne tient pas dans les mains du niveau choisi est retiré, la note la moins importante d'abord ; la mélodie et la basse d'un accord restent.
- **Intègre le groupe** : la batterie, la basse, les accords rythmés et les secondes voix de la chanson passent aussi au piano, d'autant plus que le niveau est élevé.
- **Suit vos souhaits** : le deuxième couplet plus doux, des octaves au sommet, une main gauche rock dans le refrain. Une phrase qui vous plaît peut être verrouillée.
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

- **D'abord un plan.** Une ligne par phrase : le traitement de la mélodie (notes seules, sixtes, octaves, accords, locked hands...), ce que fait la
  main gauche (un accord tenu, une basse d'Alberti, une walking bass, le stride...), les traits entre les notes, la façon dont la ligne mène à la
  suivante, les nuances, le tempo et la pédale, et en mots la raison de chaque choix.
- **Des notes qu'un pianiste peut jouer.** Un modèle de la main (écart, vitesse, durée pendant laquelle une touche doit rester enfoncée) décide de ce
  qui tient au niveau choisi ; ce qui ne tient pas est retiré, la note la moins importante d'abord. La mélodie et la basse d'un accord ne partent
  jamais ; un saut de la mélodie trop rapide pour la main de ce niveau reste aussi, et le rapport le compte.
- **Vérifications.** La mélodie gardée et entendue, l'écart, une touche une note, pas de silence non voulu, un grave clair, aucun frottement avec la
  mélodie, les notes qui définissent chaque accord (et, pour les accords de jazz, chaque tension écrite), la mélodie devant, une pédale propre. Une
  faute est indiquée avec ses mesures et ce qu'il faut changer.
- **70 techniques**, chacune avec sa fiche : les mesures, niveaux et tempos pour lesquels elle est faite, sa source, et le motif qui doit se trouver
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

**Codex CLI** :

```
codex plugin marketplace add owoevan-dev/piano-paraphrase
codex plugin add piano-paraphrase@piano-paraphrase
```

**Autres agents** : `npx skills add owoevan-dev/piano-paraphrase`, ou copiez le dossier `skills/piano-paraphrase` dans le dossier des skills de votre agent (celui de Claude Code est `~/.claude/skills/`, celui de Codex `~/.codex/skills/`).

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
        un plan, ses notes, les fichiers et le rapport (lisez out1/report.txt, puis out1/plan.json)
python <dossier de la skill>/scripts/piano.py build <chanson> out1/plan.json out2
        le plan tel que vous l'avez changé, rejoué, chaque ligne comme elle est écrite (une technique que les mains ne peuvent pas tenir là cède la place, et le rapport le dit)
python <dossier de la skill>/scripts/piano.py auto  <chanson> 3 out3 --plan=out1/plan.json --seed=2
        un nouveau plan automatique qui garde les lignes marquées "lock": true
```

Une ligne ne peut demander que ce que la fiche de sa technique permet au niveau du plan (`floridness`, de 1 à 5, en tête de plan.json), dans la
mesure de la ligne et à son tempo ; tout le reste est refusé avant qu'une note soit jouée, avec ce que la ligne permet à la place. Pour une technique
d'un niveau plus haut, montez `floridness`. Si le plan a aussi `settings` (un morceau avec d'autres parties, ou l'un des quatre réglages plus bas), montez `settings.floridness` avec lui ; les mains
sont alors celles de `settings.difficulty`, et un passage qui ajoute des mesures (une introduction, une cadence, une fin) dépend de `settings.freedom`.

Le plan automatique choisit aussi la forme : une mélodie qui vient seule (une partie) et dure moins de 75 secondes est jouée deux ou trois fois,
simple d'abord et plus forte à la fin, et un plan peut ajouter une ouverture, un trait ou une cadence vers le point culminant, et une fin ; la ligne
`form:` du rapport donne les mesures de la chanson dans l'ordre où elles sont jouées. Dans plan.json, vous pouvez retirer une ligne (ses mesures ne
sont alors pas jouées à cet endroit ; le rapport nomme celles qu'aucune ligne ne joue plus) ou en ajouter une.

Chaque version va dans un nouveau dossier : un dossier qui contient déjà une version n'est jamais écrasé. `lock` sert à `auto --plan` ;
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

- **1, le plus facile** : une note ou deux à la fois, des déplacements lents, par endroits du trois pour deux. La mélodie seule ou avec des tierces, sixtes ou octaves, un accord tenu ou doucement arpégé dessous.
- **2, début du niveau intermédiaire** : tierces et sixtes, accords brisés simples, quelques traits courts.
- **3, bon amateur** : octaves et accords dans la mélodie, basses d'Alberti, de nocturne et walking bass, traits et enchaînements.
- **4, avancé** : locked hands, traits en octaves, mains qui se relaient sur le clavier, une cadence.
- **5, concertiste** : plans sonores superposés et accords martelés, la mélodie dans une voix intérieure, grands passages de virtuosité.

La fiche de chaque technique dit à partir de quel niveau elle est jouée ; certaines commencent plus bas que la ligne où elles sont nommées ici
(accords martelés à 4, la mélodie au milieu dès 2, locked hands dès 3).

**Les autres parties du morceau, et quatre réglages au lieu d'un**

Un morceau qui a d'autres parties que la mélodie (un projet music-production, un MusicXML ou un MIDI avec un groupe) est arrangé avec elles par défaut. Il lit chaque partie dans chaque section et chaque ligne (un doublement de la mélodie, une seconde voix, des accords rythmés, des accords tenus, une figuration, un riff, une ligne indépendante, la basse, les coups de grosse caisse et de caisse claire, les breaks et les accents de la batterie) et le piano les reprend, chacun à partir de son niveau : la main gauche garde la figure que le plan a choisie et la remplit avec la batterie, la basse, la figuration ou les accords tenus du morceau ; la main droite double la mélodie à l'octave là où une partie la double, plaque des accords au rythme de la guitare sous la mélodie, joue la seconde voix ou le contrechant, et les accents et breaks de la batterie. Chaque note prise d'une partie la nomme dans arrangement.json (la batterie entière comme `drums`) et, quand elle correspond à l'une de ses notes, cette note aussi. `--parts=none` ne reprend aucune de ces parties : la basse et la batterie du morceau ne font plus que guider la main gauche (les basses des accords, et les figures `line` et `kit`) ; `--parts=double,comp,drums,bass,counter` (n'importe lesquelles) ne prend que celles-là. Un fichier MIDI joué en direct ou humanisé est arrangé tel qu'il était pensé : chaque note sur la double croche ou le triolet de croches voisin, une note plus libre à son propre moment.

```text
python <dossier de la skill>/scripts/piano.py auto  <chanson> out4                        chaque réglage estimé d'après le morceau, avec sa raison
python <dossier de la skill>/scripts/piano.py auto  <chanson> 3 out5 --difficulty=2       tout à 3, seule la difficulté à 2, plus facile pour les mains
python <dossier de la skill>/scripts/piano.py auto  <chanson> out6 --preset=5 --form=own  le plus riche, dans la forme propre du morceau (rien d’ajouté)
```

Chacun des quatre va de 1.0 à 5.0 :

- `--difficulty` : le travail des mains : la vitesse et l'écart du modèle de la main, la vitesse des traits.
- `--floridness` : la texture : quelles fiches et textures, quel éclat.
- `--freedom` : ce qui est ajouté : une introduction, un trait ou une cadence vers le sommet, une reprise de la dernière phrase, une fin, le motif de la mélodie de nouveau.
- `--arc` : les nuances : l'étendue des nuances, et le passage calme.

`--preset=3` fixe les quatre, de même qu'un simple `3` dans un morceau qui a d'autres parties. Une mélodie seule (ou un morceau avec `--parts=none`) est arrangée par un simple `3` comme un seul niveau, sauf si une option de cette section l'accompagne ; pour une mélodie seule, un plan antérieur avec `settings` fait de même. Un curseur nommé seul l'emporte ; sans niveau ni `--preset`, un curseur non nommé est estimé d'après le morceau. Aussi `--hand=octave|ninth|tenth` (l'accord le plus large qu'une main frappe), `--form=own` (la forme propre du morceau une fois : rien d'ajouté, une mélodie courte non rejouée) et `--colour=on` (quand revient la section qui a le plus de lignes, au plus deux de ses cadences avec une substitution tritonique ou la sous-dominante mineure (iv), là où la mélodie convient ; désactivé par défaut). Le rapport donne chaque réglage et sa raison, une ligne par section et une par ligne de ce que fait chaque partie à cet endroit, et tout endroit qui reste de trop pour une seule main. Entre deux accords d'une même main, il reste le temps dont le bras a besoin à la difficulté choisie. Si `--floridness` demande plus que ce que des mains à cette `--difficulty` peuvent tenir dans ce morceau, ou si une valeur plus basse donne plus de notes à ces mains, le curseur cède par demi-points, au plus jusqu'à la valeur de la difficulté (d'un demi-point au plus s'il est au-dessous de la difficulté). Le rapport dit avec quelle valeur il a été joué et pourquoi.

</details>

<details>
<summary><b>Limites</b></summary>

- Il garde la mélodie, note pour note ; il n'en compose pas de nouvelle. (Les notes de moins de 60 ms, trop courtes pour être voulues, peuvent être omises, au plus une pour cent notes de la mélodie ; le rapport les compte.)
- Il ne peut pas dire si une version est belle. Les vérifications trouvent ce qu'un pianiste ne pourrait pas jouer ou ce qu'un auditeur entendrait
  comme une erreur ; l'écoute décide du reste.
- Un fichier a besoin d'une mélodie et de quelque chose d'où tirer les accords (des chiffrages, une piste d'accords, ou des notes où les reconnaître) ;
  sinon il est refusé, et la raison est donnée.
- Quand il cherche la mélodie dans les notes, il peut prendre par endroits une mauvaise partie, surtout dans un grand arrangement, parfois sans que le rapport le dise : regardez la partie que le
  rapport donne pour la mélodie et, là où elle est fausse, nommez la bonne avec `--tune`. Ces cas sont connus, et une version suivante les corrigera :
  - mélodie et accompagnement sur une seule piste, l'accompagnement presque aussi fort ou aussi long que la mélodie : une partie de l'accompagnement peut entrer dans la mélodie ;
  - une mélodie qui passe d'un instrument à l'autre plus d'une fois dans une mesure peut y perdre une note ;
  - quelques temps chantés par une autre personne tout au début ou à la fin, ou une voix qui chante seule avant qu'une autre ne prenne les paroles, peuvent manquer ;
  - un changement de tempo qui dure environ un temps, ou un bref changement et son retour, peut ne pas être noté sur la partition, et une phrase qui ralentit ou accélère
    d'un bout à l'autre peut y être notée à un seul tempo ; le fichier MIDI les joue comme le morceau.
- Un souhait ou une ligne verrouillée que les mains ne peuvent pas jouer est refusé ou signalé avec la raison ; rien de ce qui est demandé ne
  disparaît en silence.
- Dans une partition MusicXML, les reprises et leurs fins (première fois, deuxième fois) sont jouées ; les sauts d'un D.C., d'un D.S. ou d'une coda ne sont pas suivis : la
  partition est lue jusqu'au bout telle qu'elle est écrite, et le rapport le dit.
- Dans une partition MusicXML, si le plan a été fait avec un `--tune` qui nommait une seule voix d'une partie (comme `P1:2`), ou si `--tune` en nomme une maintenant, et que l'ancien plan est gardé avec le nouveau `--tune` (`build` ou `auto --plan`) : une ligne verrouillée ou une ligne dont le `tune` nomme une partie peut jouer les notes que cette partie a selon la nouvelle lecture au lieu de celles qu'elle avait, et un plan enregistré après un tel changement peut être refusé quand `--tune` change de nouveau. Ce sera corrigé dans une version ultérieure ; d'ici là, refaites cette version avec `auto` et le nouveau `--tune`, sans l'ancien plan.
- La partition a deux voix au plus par main, et les notes d'un accord partagent une même valeur : là où le fichier MIDI tient une touche plus
  longtemps (un accord brisé tenu, une basse tenue sous la figure de la même main, une note que la pédale reprend), la partition écrit la note plus courte ; là
  où il lâche plus tôt une note d'un accord à l'intérieur d'une mesure, la partition peut l'écrire aussi longue que les autres ; et toute
  note peut y être écrite jusqu'à un demi-temps plus longue qu'elle ne sonne.
- Il ne produit aucun son lui-même : music-skill fait le rendu de ses versions.
- Une mélodie seule prend quelques secondes. Une chanson de quatre ou cinq minutes avec un groupe prend d'une demi-minute à plusieurs minutes, et parfois dix ou plus.
- Mesures : ses techniques sont vérifiées dans 58 types de mesure (chaque groupement de cinq à douze croches en deux et en trois, 5/4 et 7/4 dans chaque
  groupement, ainsi que 2/4, 3/4, 4/4, 6/4, 2/2 et 3/8) ; dans une autre mesure, comme 13/8, la mélodie est jouée seule sur des accords tenus.
- Les erreurs s'affichent comme `ERROR: ...` avec le code de sortie 2 ; une version qui échoue à une vérification obligatoire est tout de même écrite et signalée, avec le
  code 1. `doctor` sort avec 1 quand le paquet n'est pas tel qu'il a été construit : copiez de nouveau le dossier. `--help` après n'importe quelle
  commande en affiche l'usage.

</details>

## Contribuer

Les rapports de bogue et les remarques d'écoute sont bienvenus sous forme d'[issues](https://github.com/owoevan-dev/piano-paraphrase/issues), dans toutes les langues ; [CONTRIBUTING.md](CONTRIBUTING.md) dit comment faire.

## Licence

Le code est sous licence [MIT](LICENSE). Les techniques viennent de nos propres pièces pour piano et de la littérature (citée sur chaque fiche). Certaines limites des vérifications (combien de temps la mélodie peut attendre à un enchaînement, combien de temps un frottement peut sonner, à quel point deux arrangements peuvent se ressembler) et ce qui distingue la mélodie de son accompagnement dans une partie de piano ont été mesurés sur des partitions du domaine public (éditions CC BY 4.0, créditées dans [CREDITS.md](skills/piano-paraphrase/CREDITS.md)) ; aucune note ni figure de celles-ci n'est utilisée dans un arrangement. piano-paraphrase n'ajoute aucune condition de crédit ni de licence à la musique que vous faites avec lui. Un morceau de quelqu'un d'autre garde ses propres conditions, dans l'arrangement aussi.
