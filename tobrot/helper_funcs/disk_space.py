#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# the logging things
import logging
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logging.getLogger("pyrogram").setLevel(logging.WARNING)
LOGGER = logging.getLogger(__name__)

import os
import shutil

from tobrot.helper_funcs.display_progress import humanbytes

# espace minimal qui doit toujours rester libre sur le disque (500 Mo)
MIN_FREE_SPACE = 500 * 1024 * 1024


def get_path_size(path):
    """Taille totale d'un fichier ou d'un dossier (récursif), en octets."""
    if os.path.isfile(path):
        return os.path.getsize(path)
    total_size = 0
    for root, dirs, files in os.walk(path):
        for one_file in files:
            file_path = os.path.join(root, one_file)
            try:
                total_size += os.path.getsize(file_path)
            except OSError:
                pass
    return total_size


def get_free_space(path):
    """Espace libre, en octets, sur le disque qui contient `path`."""
    directory = path
    # remonter jusqu'au premier dossier existant
    while directory and not os.path.isdir(directory):
        directory = os.path.dirname(directory)
    if not directory:
        directory = "."
    return shutil.disk_usage(directory).free


def check_disk_space(file_path, extra_needed=None):
    """
    Vérifie qu'il reste assez d'espace disque pour traiter `file_path`.

    Refuse si l'espace libre est inférieur à la taille du fichier téléchargé,
    ou s'il resterait moins de MIN_FREE_SPACE (500 Mo) une fois cette taille
    consommée.

    Retourne un couple (ok, message).
    """
    needed = extra_needed if extra_needed is not None else get_path_size(file_path)
    free = get_free_space(file_path)
    if free < needed or (free - needed) < MIN_FREE_SPACE:
        message = (
            "<b>❌ Espace disque insuffisant</b>\n\n"
            f"Taille nécessaire : <code>{humanbytes(needed)}</code>\n"
            f"Espace libre : <code>{humanbytes(free)}</code>\n"
            f"Minimum à conserver : <code>{humanbytes(MIN_FREE_SPACE)}</code>\n\n"
            "Le fichier a été supprimé pour libérer de l'espace.\n\n#espace_insuffisant"
        )
        LOGGER.info(message)
        return False, message
    return True, ""


def delete_path(path):
    """Supprime un fichier ou un dossier, sans jamais lever d'erreur."""
    try:
        if os.path.isdir(path):
            shutil.rmtree(path)
        elif os.path.exists(path):
            os.remove(path)
    except Exception as e:
        LOGGER.info("delete_path(%s): %s", path, str(e))
