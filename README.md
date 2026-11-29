# toolbox_pb

Boite a outils Python pour automatiser des traitements multimedia, principalement autour de la video et de l'image.

Le projet fournit une interface graphique NiceGUI prioritaire et une interface CLI complète. Elles lisent les fichiers depuis `data/input`, écrivent les résultats dans `data/output`, et s'appuient sur `FFmpeg`/`FFprobe` pour les opérations de traitement.

## Fonctionnalites

Fonctionnalites disponibles dans l'interface :
`-- VIDEO --`
- `Video_encodor` : reencode chaque video du dossier d'entree avec les codecs configures. Une barre de progression, les comparaisons de taille et un bilan global sont affiches. Il ne copie pas les images : elles sont reservees a `Image_reductor`. Le MP4 de sortie contient un commentaire de suivi de traitement.
- `Video_assemblor` : assemble plusieurs videos en un seul fichier. Si `data/segment/segments.csv` existe, il definit l'ordre des clips et leurs points de debut/fin ; sinon, les videos sont assemblees dans l'ordre des noms de fichiers. Chaque clip est affiche avec la meme orientation que dans VLC : les metadonnees de rotation sont appliquees a ses pixels pendant la normalisation, puis supprimees. Ainsi, une rotation d'une source ne se propage jamais aux clips suivants. Chaque clip est ensuite redimensionne sans deformation pour remplir toute la hauteur de la trame commune ; les formats portrait et paysage peuvent donc etre assembles sans bandes en haut ou en bas. Les sous-titres deja integres aux sources sont conserves et leurs timings sont recalcules ; une piste de dates est ajoutee si le flag correspondant est active. Le MP4 assemble contient un commentaire de suivi de traitement.
- `Video_audio_decalator` : avance ou retarde la piste audio d'une video sans reencoder le flux video.
- `Video_volume_adjust` : applique des variations de volume audio sur des plages temporelles definies dans `data/segment/boosts.csv`, sans reencoder le flux video.
- `Video_resizor` : redimensionne les vidéos sans déformation, du HD à la 4K UHD ou avec des dimensions paires personnalisées. NiceGUI affiche un aperçu du gain estimé et le journal indique le gain réel. Les sorties conservent les sous-dossiers, la date de modification et l’historique des traitements.
- `Video_srt_extractor` : extrait la piste de sous-titres deja integree a chaque video du dossier d'entree vers un fichier `.srt` independant place a cote de la video, et produit une copie de la video sans cette piste, sans reencoder l'audio ou la video. Les videos sans piste de sous-titres sont ignorees : rien n'est ecrit dans `data/output` pour elles.
- `Video_srt_integrator` : integre `data/segment/sous_titre.srt` comme piste de sous-titres MP4 aux videos du dossier d'entree, sans reencoder l'audio ou la video.
- `Video_srt_date_filtrator` : filtre les fichiers SRT (`.srt` ou `.txt`) : seule la premiere occurrence de chaque date est conservee. Les bilans avant/apres indiquent le nombre de dates distinctes, d'occurrences et de sous-titres detectes.
- `Video_ass_hard_integrator` : convertit automatiquement les fichiers `.srt` en ASS avec le modele, puis les incruste de facon permanente dans les videos en reencodant la sortie avec les codecs configures globalement.
`-- IMAGE --`
- `Image_defilor` : genere une video verticale defilante pour chaque image source et, pour les PDF, une video par image extraite de chaque page. La hauteur, la vitesse, le FPS, les temps d'arret et le codec sont parametrables.
- `Image_reductor` : reduit les photos JPEG/PNG sans changer leur format ni leurs dimensions. Une barre de progression, la comparaison de poids globale et un bilan des images compressees, intactes et deja traitees sont affiches. Les JPEG sont reencodes a la qualite configuree (75 par defaut), les PNG sont optimises sans perte ; orientation EXIF, profil colorimetrique et transparence sont conserves. Les images non allegeables et les documents non-video sont copies intacts ; les videos compatibles sont reservees a `Video_encodor`. Les copies JPEG incluent un commentaire de suivi de traitement.
- `Image_diapo_video_creator` : assemble toutes les photos du dossier d'entree dans une seule video avec une duree configurable par photo. Les images sont redimensionnees sans deformation, a leur orientation EXIF reelle, et leur ratio est conserve. Une piste audio unique du dossier d'entree peut etre ajoutee ; les noms des photos et leurs timings sont integres comme piste de sous-titres dans le MP4.
- `Image_withoutbg` : supprime l'arriere-plan de chaque image source et genere un PNG transparent. Le traitement utilise le modele local de `withoutbg` et conserve l'arborescence des sous-dossiers.
`-- AUDIO --`
- `Audio_compressor` : convertit les fichiers audio acceptes en MP3 au debit configure. Les MP3 deja a un debit inferieur ou egal au reglage sont copies intacts, sans reencodage ni modification de leurs metadonnees. Les jaquettes JPEG des dossiers audio peuvent etre copiees en option.
`-- PDF --`
- `PDF_filigranor` : ajoute a chaque PDF un filigrane textuel diagonal repete. Le menu demande le destinataire et ajoute automatiquement le prefixe configure `document exclusivement destine a`.
- `PDF_page_alternator` : alterne les pages de `impaire.pdf` et `paire.pdf` places dans le dossier d’entree, en commencant par `impaire.pdf`. Les pages de chaque fichier doivent etre dans leur ordre de lecture.
- `PDF_assemblor` : fusionne tous les PDF du dossier d'entree (et de ses sous-dossiers) dans un unique fichier, dans l'ordre alphabetique de leurs chemins relatifs.
`-- FILE --`
- `File_timeline_sorter` : copie les fichiers du dossier d'entree vers le dossier de sortie avec leur date de derniere modification (`AAAA-MM-JJ_HH-MM-SS__nom-original.ext`) afin que le tri alphabetique corresponde a l'ordre chronologique. Les fichiers source restent intacts.
- `File_str_remover` : copie les fichiers du dossier d'entree vers le dossier de sortie en supprimant la chaîne demandée de leurs noms. Les fichiers source restent intacts.
- `Folder_date_renammer` : copie les dossiers directement presents dans `data/input` et, lorsqu'un nom contient une date francaise valide, le renomme en `AAMMJJ-titre`. Les mois avec ou sans accent et une faute de frappe non ambiguë sont reconnus ; les dossiers sans date sont copies sans renommage.
- `Cache_nettoyor` : affiche l'espace occupe avant et apres nettoyage, puis vide les caches locaux connus de Poetry, npm, Windows, Office, Chrome, Teams et Firefox lorsqu'ils existent. Il utilise aussi les commandes officielles de nettoyage des caches `pip` et `uv` lorsqu'elles sont disponibles.
`-- WEB --`
- `YouTube Downloader` : télécharge localement une vidéo YouTube autorisée, en MP3 (audio) ou MP4 (vidéo), depuis une URL. Le débit MP3 et la définition maximale MP4 sont sélectionnables. Dans NiceGUI, les sous-titres SRT peuvent être récupérés pour les vidéos et le MP4 est analysé puis envoyé automatiquement vers `Video_encodor` uniquement lorsqu'une réduction de taille H.265 est estimée utile. Les fichiers restent directement dans `data/output`, avec les suffixes `_download` et, le cas échéant, `_processed`.

## Prerequis

- Python `>= 3.12`
- [Poetry](https://python-poetry.org/)
- [FFmpeg](https://ffmpeg.org/download.html) installe et accessible dans le `PATH`
- [Deno](https://docs.deno.com/runtime/getting_started/installation/) 2.9.8 ou plus récent, installé dans le `PATH`, pour les téléchargements YouTube

Sans `FFmpeg` et `FFprobe`, les traitements video/image ne fonctionneront pas.
FFmpeg est également requis par le téléchargeur YouTube pour convertir l’audio en MP3 ou fusionner les flux vidéo et audio en MP4.
Le paquet `yt-dlp-ejs`, installé automatiquement par Poetry, fournit les scripts de résolution nécessaires à YouTube.

## Installation

```bash
poetry install
```

Pour verifier l'environnement :

```bash
poetry run pytest
```

## Lancement

Depuis la racine du projet :

```bash
poetry run python -m toolbox_pb.ui.nicegui_app
```

Puis ouvrir [http://localhost:8080](http://localhost:8080). NiceGUI est l’interface graphique de référence.
Par défaut, le serveur écoute sur `127.0.0.1` et se consulte depuis le PC
qui l’exécute.

Pour utiliser le menu historique dans le terminal :

```bash
poetry run python -m toolbox_pb.ui.cli
```

Sous Windows, un lanceur est aussi present :

```bat
execute_toolbox.bat
```

Avec ce lanceur, fermer tous les onglets de la toolbox arrête son serveur et
ferme la console peu après la déconnexion. Un rafraîchissement ou une très courte
déconnexion laisse le temps à la page de se reconnecter. Les traitements en
cours sont interrompus à la fermeture.

## Deploiement avec Docker (Windows 11)

Cette methode inclut Python, FFmpeg et FFprobe dans le conteneur : aucune
installation de Python, Poetry ou FFmpeg n'est necessaire sur le PC cible.

1. Installer [Docker Desktop](https://www.docker.com/products/docker-desktop/)
   sur le PC Windows 11 cible et verifier qu'il utilise les conteneurs Linux.
2. Copier tout le dossier du projet sur ce PC (ou le cloner depuis son depot Git).
3. Ouvrir PowerShell dans le dossier du projet et lancer :

   ```powershell
   docker compose run --service-ports --rm --build toolbox
   ```

   Au premier lancement, Docker construit l'image et telecharge les dependances.
   Les lancements suivants reutilisent l'image. Le fichier
   `run_toolbox_docker.bat` permet d'executer la meme commande par double-clic.

Les dossiers locaux `data/input`, `data/output`, `data/segment` et `log` sont
montes dans le conteneur. Deposez donc les fichiers sources dans `data/input`
sur Windows, ouvrez `http://localhost:8080`, puis recuperer les fichiers
generes dans `data/output` sur Windows.

Docker Compose publie le port 8080 sur `127.0.0.1` du PC hôte. Ouvrez
`http://localhost:8080` depuis ce PC. Aucune ouverture du port dans le
pare-feu Windows ni redirection sur la box Internet n’est nécessaire.

Pour reconstruire l'image apres une mise a jour du code :

```powershell
docker compose build --no-cache
```

### Transfert de l'image par Internet (Docker Hub)

Sur le PC de construction, apres avoir cree un compte Docker Hub, remplacez
`MON_COMPTE` par votre identifiant Docker Hub puis publiez l'image :

```powershell
docker login
docker compose build
docker tag toolbox-pb:1.0.0 MON_COMPTE/toolbox-pb:1.0.0
docker push MON_COMPTE/toolbox-pb:1.0.0
```

Sur le PC cible, dans PowerShell, telechargez et utilisez l'image publiee :

```powershell
docker login  # seulement si le depot Docker Hub est prive
$env:TOOLBOX_IMAGE = "MON_COMPTE/toolbox-pb:1.0.0"
docker compose pull
docker compose run --service-ports --rm toolbox
```

Le nom de l'image peut etre rendu permanent sur le PC cible en creant un
fichier `.env` a la racine du projet contenant :

```text
TOOLBOX_IMAGE=MON_COMPTE/toolbox-pb:1.0.0
```

### Verification des mises a jour avec un depot Docker Hub prive

Le bouton de verification de mises a jour peut aussi lire les tags d'un depot
prive. Creez dans Docker Hub un jeton d'acces personnel limite a la lecture du
depot, puis definissez ces variables sur le PC qui execute l'application :

```powershell
$env:TOOLBOX_DOCKER_HUB_USERNAME = "MON_COMPTE"
$env:TOOLBOX_DOCKER_HUB_TOKEN = "COLLEZ_ICI_LE_JETON"
docker compose run --service-ports --rm toolbox
```

Ne placez jamais le jeton dans Git. Il n'est pas ecrit par l'application : il
est uniquement transmis a Docker Hub pour obtenir un jeton de lecture
temporaire. Le lancement natif lit aussi les deux valeurs dans le fichier
`.env` a la racine du projet. Les variables d'environnement non vides ont priorite.

Pour conserver ce parametrage avec Docker Compose, vous pouvez aussi ajouter
ces deux variables au fichier `.env` local ; ce fichier est ignore par Git.

## Organisation du projet

```text
toolbox_pb/
├── toolbox_pb/
│   ├── core/                   # traitements, independants des interfaces
│   │   ├── config_global.py    # chemins, extensions, codecs et flags
│   │   ├── func_global.py      # fonctions communes a toute l'application
│   │   ├── events.py           # messages neutres emis par le coeur metier
│   │   ├── progress.py         # progression neutre rendue par chaque interface
│   │   ├── video/
│   │   │   ├── main_video.py   # options 1 à 10, ainsi que 13 pour le diaporama
│   │   │   └── func_video.py   # traitements FFmpeg et SRT
│   │   ├── image/
│   │   │   ├── main_image.py   # options 11, 12 et 14
│   │   │   └── func_image.py   # traitements et metadonnees image
│   │   ├── audio/
│   │   │   ├── main_audio.py   # option 15 : compression audio MP3
│   │   │   └── func_audio.py   # encodage et metadonnees MP3
│   │   ├── pdf/
│   │   │   ├── main_pdf.py     # options 16 à 18
│   │   │   └── func_pdf.py     # filigrane et fusion PDF
│   │   └── file/
│   │       ├── main_file.py    # options 19 à 22
│   │       └── func_file.py    # datation et copie des fichiers
│   └── ui/
│       ├── cli.py              # menu interactif historique
│       ├── nicegui_app.py      # interface graphique principale
│       └── reductor_workflow.py # interactions reservees au CLI
├── data/
│   ├── input/                  # fichiers sources a traiter
│   ├── output/                 # fichiers generes (jamais relus comme entree)
│   └── segment/                # fichiers de parametrage CSV et SRT
├── docs/                       # documents et diagrammes explicatifs
├── image/                      # icones et captures du projet
├── log/                        # journal process_log.txt si LOG_TO_FILE=True
├── tests/                      # tests unitaires pytest
├── Dockerfile / compose.yaml   # execution dans Docker
├── pyproject.toml              # dependances et configuration Poetry/pytest
└── README.md
```

## Flux d'utilisation

1. Deposer les fichiers sources dans `data/input`.
2. Ajouter si besoin les fichiers de parametrage dans `data/segment`.
3. Lancer la toolbox.
4. Choisir l'action dans le menu interactif.
5. Recuperer les resultats dans `data/output`.

Le projet conserve la structure des sous-dossiers de `data/input` vers `data/output` pour la plupart des traitements.

## Fichiers attendus

### Regles communes

Les sorties dérivées d’un seul fichier local reprennent sa date de
modification. Le résultat d’un assemblage de plusieurs fichiers prend la
date de sa génération.

- Deposez uniquement les sources dans `data/input` ; `data/output` est reserve
  aux resultats et n'est jamais traite comme une entree.
- Les sous-dossiers de `data/input` sont acceptes. Ils sont conserves dans
  `data/output` lorsque la fonctionnalite produit un fichier par source.
- Le fichier `.gitkeep`, les dossiers et les fichiers deja presents dans
  `data/output` sont exclus de tous les traitements.
- Extensions video acceptees : `.avi`, `.m4v`, `.mkv`, `.mod`, `.mov`, `.mp4`,
  `.mpg`, `.mts`, `.vob`, `.webm`.
- Extensions image acceptees : `.jpeg`, `.jpg`, `.png`. Extensions PDF :
  `.pdf`. Extensions audio du compresseur : `.aac`, `.flac`, `.m4a`, `.mp3`,
  `.ogg`, `.opus`, `.wav`, `.wma`. Le diaporama accepte `.aac`, `.flac`,
  `.m4a`, `.mp3`, `.ogg` et `.wav`.

### Par fonctionnalite

| Option | Fonctionnalite | Fichiers places dans `data/input` | Fichier supplementaire dans `data/segment` | Resultat dans `data/output` |
| --- | --- | --- | --- | --- |
| 1 | `Video_encodor` | Une ou plusieurs videos acceptees | Aucun | Une video reencodee par source, avec la structure des sous-dossiers conservee |
| 2 | `Video_assemblor` | Une ou plusieurs videos acceptees | `segments.csv` facultatif | Un seul MP4 `assembled_v-<codec>_a-<codec>.mp4` |
| 3 | `Video_audio_decalator` | Une ou plusieurs videos acceptees | Aucun : le decalage, positif ou negatif, est demande dans le terminal | Une video decalee par source |
| 4 | `Video_volume_adjust` | Une ou plusieurs videos acceptees | `boosts.csv` requis | Une video ajustee par source |
| 5 | `Video_srt_extractor` | Une ou plusieurs videos acceptees | Aucun | Pour chaque video contenant une piste de sous-titres : un fichier `.srt` et une copie de la video sans cette piste. Les videos sans sous-titres sont ignorees : rien n'est ecrit |
| 6 | `Video_srt_integrator` | Une ou plusieurs videos acceptees | `sous_titre.srt` requis | Une video avec piste de sous-titres par source |
| 7 | `Video_srt_date_filtrator` | Un ou plusieurs fichiers SRT au format `.srt` ou `.txt` | Aucun | Un fichier filtre par source, ne conservant que la premiere occurrence de chaque date |
| 8 | `Video_ass_hard_integrator` | Une ou plusieurs videos et un ou plusieurs fichiers `.srt` ou `.ass` | `template_sous_titre.ass` requis pour les SRT | Une video reencodee par source, avec les sous-titres incrustes |
| 9 | `Video_rotator` | Une ou plusieurs vidéos acceptées | Aucun : l'angle est demandé dans le terminal | Une vidéo tournée par source |
| 10 | `Video_resizor` | Une ou plusieurs vidéos acceptées | Résolution prédéfinie ou largeur et hauteur en pixels | Une vidéo redimensionnée par source, dans les mêmes sous-dossiers |
| 11 | `Image_defilor` | Images acceptees et/ou PDF | Aucun | Une video defilante par image ou page PDF |
| 12 | `Image_reductor` | Images, et eventuellement autres fichiers a copier | Aucun | Images reduites et copies intactes des fichiers non-video |
| 13 | `Image_diapo_video_creator` | Images acceptees ; un audio facultatif | Aucun | Un MP4 de diaporama avec piste de sous-titres |
| 14 | `Image_withoutbg` | Images acceptees | Aucun | Une image sans arriere-plan par source |
| 15 | `Audio_compressor` | Un ou plusieurs fichiers audio acceptes | Aucun | Un MP3 par source ; les MP3 deja au debit cible sont copies intacts |
| 16 | `PDF_filigranor` | Un ou plusieurs PDF | Aucun ; le destinataire est demande au menu | Un PDF filigrane par source |
| 17 | `PDF_assemblor` | Un ou plusieurs PDF | Aucun | Un seul PDF `pdf_assemblage.pdf` |
| 18 | `PDF_page_alternator` | `impaire.pdf` et `paire.pdf` dans le dossier d’entree | Aucun | `pdf_pages_alternees.pdf` |
| 19 | `File_timeline_sorter` | Tout fichier source sauf `.gitkeep` | Aucun | Une copie par fichier, prefixee par sa date de modification |
| 20 | `File_str_remover` | Tout fichier source sauf `.gitkeep` | La chaîne à supprimer, demandée au menu | Une copie par fichier avec la chaîne retirée du nom |
| 21 | `Folder_date_renammer` | Un ou plusieurs dossiers directement dans `data/input` | Aucun | Une copie complète de chaque dossier ; les noms contenant une date française valide sont préfixés par `AAMMJJ-` |
| 22 | `Cache_nettoyor` | Aucun fichier dans `data/input` | Aucun | Nettoyage des caches locaux connus et bilan de l'espace libéré |
| 23 | `YouTube Downloader` | Aucun : une URL YouTube est demandée | Aucun | Un MP3 ou MP4 dans `data/output`, avec des SRT éventuels pour le MP4 |
| 24 | Quitter | — | — | Ferme l'application |

`Video_assemblor` et `PDF_assemblor` classent leurs entrees par chemin relatif
dans `data/input` lorsqu'aucun ordre explicite n'est fourni. Pour les autres
fonctionnalites, l'ordre n'a d'importance que lorsqu'il est indique ci-dessous.

### YouTube Downloader

L'option `23` de l'interface CLI et la catégorie **Web** de NiceGUI
téléchargent une vidéo YouTube uniquement lorsque vous êtes autorisé à la
récupérer. L'URL doit appartenir à `youtube.com` ou `youtu.be`. Les fichiers
sont écrits directement dans `data/output` : `data/input` n'est pas utilisé.

- **MP3 audio** : choisissez `320`, `256`, `192`, `160` ou `128 kb/s` ; la
  valeur par défaut est `160 kb/s`. Le résultat final est uniquement un MP3
  nommé `titre [id]_download.mp3` ; les flux WebM/M4A temporaires sont
  supprimés.
- **MP4 vidéo** : choisissez une définition maximale parmi `2160p`, `1440p`,
  `1080p`, `720p`, `480p` et `360p` ; la valeur par défaut est `1080p`.
  YouTube peut ne pas proposer le niveau demandé : NiceGUI indique alors la
  définition réellement utilisée. Le fichier est nommé
  `titre [id]_download.mp4`.
- **Sous-titres SRT (NiceGUI, MP4)** : cette option est désactivée par
  défaut. Un sous-titre fourni en français est prioritaire et produit le seul
  fichier `titre [id]_download.srt`. À défaut, le sous-titre fourni en anglais
  (`.en.srt`) et/ou le sous-titre automatique français de YouTube
  (`.fr-auto.srt`) sont téléchargés lorsqu'ils existent. Un échec optionnel de
  sous-titres, y compris une limitation HTTP 429, ne supprime pas le média déjà
  téléchargé.
- **Post-traitement vidéo (NiceGUI, MP4)** : les caractéristiques du fichier
  téléchargé sont affichées. `Video_encodor` démarre immédiatement seulement
  si une réduction de taille en H.265 est estimée ; il est ignoré pour AV1,
  H.265/HEVC ou lorsqu'une augmentation de taille est probable. Le résultat
  éventuel est placé à côté de l'original avec le suffixe `_processed.mp4`.

### `data/segment/segments.csv`

Utilise par `Video_assemblor`.

Colonnes attendues :

- `filename`
- `start`
- `end`

Exemple :

```csv
filename,start,end
clip_01.mp4,00:00:05,00:00:15
clip_02.mp4,00:00:00,00:00:08
clip_01.mp4,00:00:20,00:00:30
```

Ce fichier est facultatif. Chaque ligne choisit une video, son ordre et la
plage a conserver. Un meme fichier peut etre present plusieurs fois. Les temps
acceptent `HH:MM:SS`, `MM:SS` ou un nombre de secondes.

Si ce fichier n'existe pas, toutes les videos de `data/input` et de ses
sous-dossiers sont assemblees par ordre alphabetique de leur chemin relatif.
Les sous-titres deja contenus dans les videos sont conserves et leurs timings
sont recalcules dans la nouvelle video.

L'orientation de chaque source est normalisee individuellement selon sa
metadonnee de rotation, comme lors de la lecture dans VLC. La rotation est
integree aux pixels du clip normalise puis retiree des metadonnees : elle ne
peut donc pas modifier l'orientation des clips suivants dans le fichier final.

### `data/segment/boosts.csv`

Utilise par `Video_volume_adjust`.

Colonnes attendues :

- `start`
- `end`
- `gain_db`

Exemple :

```csv
start,end,gain_db
00:00:10,00:00:20,4
00:01:05,00:01:12,-3
```

La valeur `gain_db` est volontairement limitee a `+/- 20 dB`.

Chaque ligne applique le gain indique entre `start` et `end`. Les temps
acceptent le meme format que `segments.csv`.

### `data/segment/sous_titre.srt`

Utilise par `Video_srt_integrator`.

Exemple :

```srt
1
00:00:01,000 --> 00:00:03,000
Bonjour

2
00:00:04,000 --> 00:00:06,000
Sous-titre de demonstration
```

Le meme fichier SRT est integre a chaque video source traitee par l'option 6.

### Aucun fichier de parametrage requis

- `Video_encodor`, `Video_audio_decalator`, `Video_srt_extractor`,
  `Image_reductor`, `Image_withoutbg`, `Audio_compressor`, `PDF_filigranor`,
  `PDF_assemblor`, `File_timeline_sorter`, `File_str_remover`,
  `Folder_date_renammer` et `Cache_nettoyor` ne demandent
  aucun fichier dans `data/segment`.
  `Video_srt_extractor` lit directement la piste de sous-titres deja
  presente dans chaque video source : aucun fichier externe n'est necessaire.
- `Image_defilor` se configure au lancement par les options affichees dans le
  menu ; voir la section suivante pour les parametres disponibles.
- `Image_diapo_video_creator` accepte un seul fichier audio facultatif dans
  `data/input`, en plus des images. S'il y a plusieurs fichiers audio, il faut
  n'en laisser qu'un pour obtenir un resultat non ambigu.

## Diaporama video (`Image_diapo_video_creator`)

L'option `13` cree `image_diapo_video_v-<codec_video>_a-<codec_audio>.mp4` dans
`data/output`.

- Toutes les images `.jpeg`, `.jpg` et `.png` de `data/input` et de ses sous-dossiers sont prises en compte dans un ordre deterministe.
- Une image reste affichee pendant `IMAGE_DIAPO_DURATION_SECONDS` secondes (5 s par defaut).
- La sortie conserve les proportions de chaque photo et applique son orientation EXIF. Toutes les images remplissent la hauteur de trame ; de possibles bandes laterales preservent les pixels sans recadrage ni etirement.
- La hauteur est plafonnee par `IMAGE_DIAPO_MAX_HEIGHT` (2160 px par defaut) pour eviter les echecs d'encodage sur les tres grandes photos.
- Un seul fichier audio parmi `.aac`, `.flac`, `.m4a`, `.mp3`, `.ogg` et `.wav` peut etre place dans `data/input`. Il est ajoute a la video.
- Les sous-titres sont integres directement au flux MP4 : chaque entree contient le timing et le nom de la photo, sans extension. Pour une date numerique complete ou annee-mois, seule la premiere annee valide a quatre chiffres est conservee ; les autres chiffres du nom (par exemple un age) sont conserves.
- L'encodage est realise photo par photo puis assemble, afin de limiter la consommation de memoire. Deux barres `tqdm` indiquent la photo en cours et la progression globale.

## Compression audio (`Audio_compressor`)

L'option `15` convertit les fichiers audio acceptes, y compris ceux des
sous-dossiers, en MP3 au debit defini par
`AUDIO_COMPRESSOR_MP3_BITRATE_KBPS` (`160` kb/s par defaut). La structure des
sous-dossiers est conservee dans `data/output`.

- Les sources sont conservees intactes dans `data/input`.
- Un MP3 dont le debit est inferieur ou egal au reglage est copie tel quel :
  aucun reencodage, remux, commentaire Toolbox ou autre metadonnee n'est
  ajoute.
- Les autres sources sont encodees avec `libmp3lame`. Leurs metadonnees usuelles
  sont reprises et un commentaire de suivi est ecrit dans le MP3 de sortie.
- Si `AUDIO_COMPRESSOR_COPY_JPEG_FILES=True`, une seule jaquette JPEG visible
  par dossier audio est copiee intacte. Les noms contenant `jaquette`, `cover`
  ou `front` sont prioritaires, puis `folder.jpg` et les autres JPEG.

## Gestion des fichiers et des caches

- `File_timeline_sorter` (option `19`) ajoute au nom de chaque copie la date de
  derniere modification sous la forme `AAAA-MM-JJ_HH-MM-SS__`. Un nom déjà
  préfixé de cette manière n'est pas préfixé une seconde fois.
- `File_str_remover` (option `20`) retire de chaque nom de fichier la chaîne
  saisie dans le menu. Les fichiers sont copiés, sans modification des sources.
- `Folder_date_renammer` (option `21`) traite uniquement les sous-dossiers
  immédiats de `data/input`. Une date française telle que `3 octobre 2026` ou
  `3 octobr 2026` est transformée en préfixe `261003-`; le reste du nom devient
  le titre. Un dossier sans date reconnue est simplement copié.
- `Cache_nettoyor` (option `22`) est la seule opération qui n'utilise pas
  `data/input` ou `data/output` : elle vide le contenu des caches détectés,
  mais conserve leurs dossiers. Les fichiers verrouillés sont ignorés et le
  bilan final indique l'espace réellement libéré.

## Parametres d'`Image_defilor`

Lors du lancement de l'option image, des arguments supplementaires peuvent etre saisis.

Options disponibles :

- `--height` : hauteur de sortie, par defaut `1080`
- `--speed` : vitesse de defilement en px/s, par defaut `35`
- `--fps` : images par seconde, par defaut `60`
- `--hold-start` : duree d'attente au debut, par defaut `5`
- `--hold-end` : duree d'attente a la fin, par defaut `5`
- `--codec` : codec video de sortie, par defaut `libx265`
- `--crf` : niveau de compression, par defaut `18`

Exemple de saisie :

```text
--height 720 --speed 50 --fps 30 --hold-start 2 --hold-end 2 --codec libx264 --crf 20
```

## Extraction et integration de sous-titres

`Video_srt_extractor` (option `5`) et `Video_srt_integrator` (option `6`) sont
symetriques et n'effectuent aucun reencodage audio/video (`-c copy`) : seul le
flux de sous-titres est ajoute, retire ou converti.

- `Video_srt_extractor` analyse chaque video avec `FFprobe`. Si aucune piste de
  sous-titres n'est detectee, la video est entierement ignoree : aucun fichier
  n'est ecrit dans `data/output` pour elle. Si une piste est detectee, la
  premiere piste de sous-titres est extraite vers `<nom>.srt`, et une copie de
  la video sans cette piste est ecrite a cote sous le meme nom.
- `Video_srt_integrator` fait l'inverse : il ajoute `sous_titre.srt` comme
  piste `mov_text` a chaque video du dossier d'entree.

Ces deux options ne modifient jamais les fichiers de `data/input`.

### Filtrage des dates de sous-titres

`Video_srt_date_filtrator` (option `7`) lit les fichiers SRT d'extension
`.srt` ou `.txt` depuis `data/input`, puis ecrit leur version filtree dans
`data/output`. Une date valide peut etre au format `JJ/MM/AAAA`, `AAAA-MM-JJ`
ou avec des separateurs `.` / `_` / espaces ; les formats equivalents compacts
sont aussi acceptes. La premiere occurrence est conservee, les suivantes sont
supprimees et les sous-titres restants sont renumerotes. Avant le traitement,
le programme affiche aussi chaque date en doublon et son nombre d'occurrences ;
les bilans avant/apres indiquent le nombre de dates distinctes, d'occurrences
et de sous-titres detectes. Le bilan final confirme aussi si aucun doublon ne
reste.

Apres l'option `5` (`Video_srt_extractor`), la toolbox propose automatiquement
de lancer `Video_srt_date_filtrator` sur les fichiers SRT qui viennent d'etre
extraits. La confirmation attend 10 secondes, puis lance le filtrage par
defaut si aucune reponse n'est saisie. Repondez `n` ou `non` pour le passer ;
le fichier SRT extrait est alors filtre directement dans `data/output`.

### Incrustation permanente d'un ASS

`Video_ass_hard_integrator` (option `8`) convertit d'abord les fichiers `.srt`
en ASS a l'aide de `data/template/template_sous_titre.ass`, puis les incruste
directement dans les pixels de la video. Si un seul fichier SRT ou ASS est
present dans `data/input`, il est applique a toutes les videos ; s'il y en a
plusieurs, chaque video doit avoir un fichier de sous-titres de meme nom. La
video de sortie utilise les codecs, le suffixe et l'option de nommage configures
dans `config_global.py`.

Dans un fichier SRT converti par cette option, une entrée sans date devient un
`TITRE` grand et centré à l'écran. Pour forcer cette entrée à rester un
sous-titre noir en bas, préfixez son texte par `>` ; le signe n'est pas affiché :

```text
> Cette légende apparaît en noir en bas
```

## Reducteurs image et video

Les options `Video_encodor` et `Image_reductor` traitent les fichiers de
maniere recursive et conservent les sous-dossiers de `data/input` dans
`data/output`.

- `Image_reductor` traite les `.jpeg`, `.jpg` et `.png`. Les JPEG sont
  reencodes a la qualite configuree (`75` par defaut) sans redimensionnement ; les PNG sont optimises
  sans perte. Une image qui ne deviendrait pas plus legere est copiee telle
  quelle. Les documents non-video (par exemple PDF et DOCX) sont aussi copies
  intacts. Les formats video acceptes ne sont pas copies afin d'eviter les
  doublons avec `Video_encodor`.
- `Video_encodor` traite uniquement les formats video acceptes et ne copie pas
  les images. Le filtre de mise a l'echelle force des dimensions paires lorsque
  necessaire, pour rester compatible avec `libx265`.
- Les deux traitements disposent d'une barre `tqdm` globale et d'un bilan en
  fin de traitement. `Image_reductor` affiche en plus une comparaison de taille
  cumulee des fichiers effectivement compresses.
- Si le dossier d'entree contient aussi des fichiers de l'autre type, la
  toolbox propose de lancer le reducteur complementaire. La reponse par defaut
  est oui apres un compte a rebours de 10 secondes ; entrer `n` ou `non` avant
  l'echeance annule ce second traitement. Le reducteur declenche ne demande pas
  a relancer le premier : aucune boucle ne peut se produire.

### Commentaires de suivi dans les metadonnees

Les fonctionnalites qui produisent une video (`Video_encodor`,
`Video_assemblor`, `Video_srt_extractor`, `Video_srt_integrator` et
`Video_ass_hard_integrator`) inscrivent un commentaire de suivi dans le
fichier genere. Avec le post-traitement automatique de l'assembleur, la video
remuxee indique egalement l'extraction et le filtrage des dates. Les filtres
SRT seuls ne produisent pas de video et ne possedent donc pas de metadonnees
video a completer. Les fichiers places dans `data/input` ne sont jamais
modifies.

`Video_encodor`, `Image_reductor` et `Audio_compressor` conservent la date de
derniere modification du fichier source. `Video_assemblor` conserve son
horodatage de creation, correspondant au moment de l'assemblage.

Le commentaire construit un historique multi-lignes, une ligne par
traitement subi par le fichier :

```text
toolbox_pb | 
traitement n°1 : video_assemblor | Vidéo : libx265 | Audio : aac
traitement n°2 : video_encodor | Vidéo : libx265 | Audio : aac
```

- Une nouvelle ligne `traitement n°N : ...` est ajoutee lorsqu'un fichier deja
  porteur de ce commentaire est utilise comme source par `Video_encodor` ou
  `Image_reductor` ; `N` reprend le dernier numero trouve dans l'historique,
  incremente de un.
- `Video_assemblor` lit l'historique du fichier source pour la comparaison de
  metadonnees mais initialise toujours le sien a `traitement n°1`, puisque le
  fichier assemble regroupe plusieurs sources distinctes.
- Pour les MP4, le commentaire est ajoute pendant la creation initiale du
  fichier par FFmpeg afin d'etre lisible dans la propriete
  **Commentaires** de l'Explorateur Windows.
- Pour les JPEG, la valeur est ecrite dans la metadonnee EXIF `XPComment`,
  utilisee par la propriete **Commentaires** de l'Explorateur Windows. Les PNG
  contiennent aussi un champ `Comment`, dont l'affichage depend du lecteur.
- Les autres fonctionnalites ne modifient pas cet historique.

### Noms de sortie

Les sorties conservent le nom de la source. `IMAGE_REDUCTOR_JPEG_QUALITY`
définit la qualité JPEG du réducteur ; sa
  valeur par défaut est `75`.

Ce réglage est regroupé avec les autres flags utilisateur en tête de
`toolbox_pb/config_global.py`.

## Configuration

La configuration globale est centralisee dans [toolbox_pb/config_global.py](/c:/Users/pierr/VSC_Projects/toolbox_pb/toolbox_pb/config_global.py).

Points importants :

- dossiers racine : `log`, `data/input`, `data/output`, `data/segment`
- codecs video supportes : `libx264`, `libx265`, `h264_amf`, `hevc_amf`
- codec audio par defaut : `aac`
- extensions video : `.avi`, `.m4v`, `.mkv`, `.mod`, `.mov`, `.mp4`, `.mpg`, `.mts`, `.vob`, `.webm`
- extensions image : `.jpeg`, `.jpg`, `.png`
- extensions audio pour le compresseur : `.aac`, `.flac`, `.m4a`, `.mp3`,
  `.ogg`, `.opus`, `.wav`, `.wma`
- extensions audio pour le diaporama : `.aac`, `.flac`, `.m4a`, `.mp3`, `.ogg`, `.wav`
- extensions pdf : `.pdf`

Parametres du diaporama :

- `IMAGE_DIAPO_DURATION_SECONDS` : duree d'affichage de chaque image, par defaut `5.0`
- `IMAGE_DIAPO_FPS` : cadence de sortie, par defaut `24`
- `IMAGE_DIAPO_MAX_HEIGHT` : hauteur maximale de la sortie, par defaut `2160`

Parametres des sous-titres ASS :

- `ASS_TITLE_DURATION_SECONDS` : duree d'un titre, par defaut `5.0`
- `ASS_SUBTITLE_DURATION_SECONDS` : duree d'une date en bas, par defaut `10.0`
- `ASS_TITLE_FADE_DURATION_MS` : fondu d'entree et de sortie du titre, par defaut `1000`
- `ASS_SUBTITLE_FADE_DURATION_MS` : fondu d'entree et de sortie de la date, par defaut `500`

Flags disponibles :

- `LOG_TO_FILE` : redirige les sorties console vers `log/process_log.txt`
- `IMAGE_REDUCTOR_JPEG_QUALITY` : règle la qualité JPEG du réducteur, de `0`
  à `100`
- `AUDIO_COMPRESSOR_MP3_BITRATE_KBPS` : debit cible MP3 du compresseur, par
  defaut `160` kb/s
- `AUDIO_COMPRESSOR_COPY_JPEG_FILES` : copie une jaquette JPEG par dossier
  audio lorsque sa valeur est `True`
- `VIDEO_ENCODOR_PRINT_ALL_KEYS_IN_METADATA_SUMMARY` : affiche toutes les metadonnees FFprobe
- `VIDEO_ASSEMBLOR_ADD_DATE_SUBTITLES` : ajoute une piste SRT de date au fichier
  assemble. Chaque date trouvee dans le nom d'une video source est affichee au
  debut de son clip pendant cinq secondes, au format `JJ/MM/AAAA`. Les pistes
  de sous-titres deja presentes dans les videos sources sont aussi conservees,
  recadrees si un segment est selectionne, puis decalees sur la nouvelle
  chronologie de l'assemblage.
- `VIDEO_ASSEMBLOR_EXTRACT_AND_FILTER_DATES` : lorsque `True`, lance apres
  l'assemblage l'extraction de la premiere piste de sous-titres, supprime ses
  dates en doublon et place le SRT filtre ainsi que la video sans piste de
  sous-titres dans `data/output`.

## Tests

La suite de tests couvre notamment :

- le routage du menu principal
- la configuration globale
- les utilitaires communs
- les traitements image
- les traitements video

Execution :

```bash
poetry run pytest
```

## Dépannage FFmpeg

- Vérifiez `ffmpeg -version` et `ffprobe -version` dans un nouveau terminal.
- Une vidéo indiquée comme ignorée reste intacte dans `data/input`. Le détail
  FFmpeg est inscrit dans `log/process_log.txt` lorsque `LOG_TO_FILE=True`.
- « fichier incomplet ou corrompu » indique généralement un téléchargement
  interrompu ou un fichier sans conteneur vidéo valide ; ouvrez-le dans VLC ou
  récupérez une nouvelle copie avant de le relancer.

## Notes

- Le projet est oriente usage local et interactif.
- Les operations reposent fortement sur `FFmpeg`, donc les performances et la compatibilite dependent de l'installation locale.
- L'encodage video peut exploiter plusieurs threads CPU.
