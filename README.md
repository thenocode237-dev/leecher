# Bot Telegram de téléchargement (Torrent / ytdl)

Bot Telegram qui télécharge des torrents, des liens magnet, des liens directs ou
des vidéos (ytdl), puis envoie le résultat sur Telegram ou sur un cloud via rclone.

## Fonctionnalités

- ✓ Téléchargement de fichiers et envoi vers le cloud, avec décompression (unzip, unrar, untar)
- ✓ Prise en charge des Drive / Teamdrive et de tous les services cloud gérés par rclone
- ✓ Décompression : unzip, unrar, untar
- ✓ Nom de fichier personnalisé
- ✓ Commandes personnalisables
- ✓ Suppression automatique des fichiers téléchargés après l'envoi
- ✓ Vérification de l'espace disque : si l'espace libre est inférieur à la taille
  du fichier, ou s'il resterait moins de 500 Mo, le téléchargement est annulé,
  un message est envoyé et le fichier est supprimé

## Commandes disponibles

- `/ytdl` : à utiliser en réponse à un lien de vidéo pris en charge.

- `/leech2file` : à utiliser en réponse à un lien magnet, un lien torrent ou un
  lien direct. Le ou les fichiers téléchargés sont envoyés séparément dans le chat.

- `/leech2file archive` : crée une archive `.tar.gz` du dossier téléchargé et
  l'envoie dans le chat, découpée en parties de 1024 Mio chacune (limite Telegram).

- `/leech2file unzip` : décompresse le fichier `.zip` puis l'envoie sur Telegram.

- `/leech2file unrar` : décompresse le fichier `.rar` puis l'envoie sur Telegram.

- `/leech2file untar` : décompresse le fichier `.tar` puis l'envoie sur Telegram.

- `/gleech` : comme `/leech2file`, mais envoie le résultat vers le cloud (rclone).

- `/tleech` : à utiliser en réponse à un média Telegram pour l'envoyer vers le cloud.

- `/status` : affiche les téléchargements en cours.

- `/cancel <gid>` : annule un téléchargement.

- `/savethumb`, `/clearthumb` : gèrent la miniature personnalisée.

> Les noms de commandes sont configurables via les variables d'environnement
> (`LEECH_COMMAND`, `YTDL_COMMAND`, `GLEECH_COMMAND`, etc.).

## Installation

1. Installer les dépendances système : `aria2`, `rclone`, `ffmpeg` (et `unrar`
   pour les archives RAR).
2. Installer les dépendances Python : `pip3 install -r requirements.txt`.
3. Renseigner la configuration (voir `tobrot/config.py` ou les variables
   d'environnement) : `TG_BOT_TOKEN`, `APP_ID`, `API_HASH`, `AUTH_CHANNEL`.
4. Lancer le bot : `python3 -m tobrot`.
