# Base légère : Debian slim avec Python déjà installé
FROM python:3.11-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
    TZ=Asia/Kolkata \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Dépendances système, en un seul layer, sans paquets recommandés, cache nettoyé.
#   aria2  : téléchargement torrent / magnet / lien direct (indispensable)
#   rclone : envoi vers le cloud (/gleech, /tleech)
#   unzip  : décompression .zip
# Note : ffmpeg n'est pas installé -> pas de miniatures vidéo ni de découpage par durée.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        aria2 \
        rclone \
        unzip \
    && rm -rf /var/lib/apt/lists/*

# Installer les dépendances Python d'abord : ce layer reste en cache
# tant que requirements.txt ne change pas.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENTRYPOINT ["python3", "-m", "tobrot"]
