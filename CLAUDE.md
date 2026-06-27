# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

`tobrot` is a Telegram bot (Pyrogram-based) that leeches torrents / magnet links / direct URLs / `youtube-dl` links and uploads the result either back to Telegram or to a cloud remote via `rclone`. It is designed to run as a single long-lived worker process (Heroku worker dyno or a Docker container), not as a web service.

There is no test suite, no linter config, and no build step — it is a plain Python 3.8 app run as a module.

## Running

```bash
python3 -m tobrot          # entrypoint (see Procfile / Dockerfile ENTRYPOINT)
```

The process requires the `aria2c` daemon binary and (for cloud uploads) the `rclone` binary on PATH. The Dockerfile (`ubuntu:22.04`) installs `aria2` via apt; `ffmpeg`, `rclone`, and `rarlab` come from Heroku buildpacks listed in `app.json`. Locally you must install these yourself.

Dependencies: `pip3 install -r requirements.txt`.

## Configuration

Config is centralized in [tobrot/config.py](tobrot/config.py) as the `Config` class, re-exported as module-level names in [tobrot/__init__.py](tobrot/__init__.py). All tunables come from environment variables with defaults.

- If env var `ENV` is set to anything truthy, config is loaded from `tobrot/sample_config.py` instead of `tobrot/config.py` (see `__init__.py` lines 8-11). This is the Heroku/"env mode" path.
- Required vars: `TG_BOT_TOKEN`, `APP_ID`, `API_HASH`, `AUTH_CHANNEL`.
- Command names are themselves configurable (`LEECH_COMMAND`, `YTDL_COMMAND`, `GLEECH_COMMAND`, `STATUS_COMMAND`, etc.), so the actual bot command strings are not hardcoded in handlers.

Note: [tobrot/config.py](tobrot/config.py) currently contains real-looking hardcoded bot token / API hash as defaults. Treat these as committed secrets — do not propagate them and rotate if deploying.

## Architecture

The flow is: **handler registration → link extraction → aria2 download → optional archive/extract → upload → cloud/Telegram link reply**.

### Handler registration ([tobrot/__main__.py](tobrot/__main__.py))
All Pyrogram `MessageHandler` / `CallbackQueryHandler` instances are wired up manually here against a single `Client("LeechBot", ...)`. Each command maps to a function in `tobrot/plugins/`. The `& filters.chat(chats=AUTH_CHANNEL)` restriction is commented out on every handler — commands currently work in any chat. To add a command: write the handler in `plugins/`, import it here, register a handler.

### Command surface
- `/leech2file` (`LEECH_COMMAND`) → `incoming_message_f`: download a link, upload result **to Telegram**.
- `/gleech` (`GLEECH_COMMAND`) → `incoming_gdrive_message_f`: download a link, upload **to cloud via rclone**.
- `/tleech` (`TELEGRAM_LEECH_COMMAND_G`) → `down_load_media_f`: download a replied-to **Telegram media file**, then upload to cloud.
- `/ytdl` (`YTDL_COMMAND`) → `incoming_youtube_dl_f`: list `youtube-dl` formats as inline buttons; selection handled by the callback flow.
- `/status`, `/cancel <gid>`, `/purge`, `/getsize`, `/savethumb`, `/clearthumb`, `/rename`, `/upload`, `/exec`, `/help`.

Each leech command accepts an optional sub-argument: `archive`, `unzip`, `unrar`, `untar` (parsed from `message.command[1]`).

### Link extraction ([helper_funcs/extract_link_from_message.py](tobrot/helper_funcs/extract_link_from_message.py))
`extract_link(message, type_o_request)` parses the **replied-to** message and returns `(url, custom_file_name, ytdl_user, ytdl_pass)`. It understands magnet text, `url|name` and `url|name|user|pass` pipe syntax, message entities, `.torrent` document attachments, and captions. If `TG_OFFENSIVE_API` is set, the URL is validated against that external API (a 200 means allowed; anything else nulls the URL).

### Download core ([helper_funcs/download_aria_p_n.py](tobrot/helper_funcs/download_aria_p_n.py))
This is the heart of the leech flow.
- `aria_start()` spawns the `aria2c` daemon (`--daemon=true`, RPC on `ARIA_TWO_STARTED_PORT`, fixed `--dir=/app/DOWNLOADS`) and returns an `aria2p.API` client.
- `add_magnet` / `add_torrent` / `add_url` dispatch by URL shape and return `(success, gid_or_error)`.
- `call_apropriate_function(...)` (Telegram target) and `call_apropriate_function_g(...)` (cloud target) are near-duplicate orchestrators: add download → `check_progress_for_dl` (recursive self-editing progress message) → for magnets `check_metadata` resolves the followed gid → apply archive/extract → rename per `CUSTOM_FILE_NAME` / custom name → upload. `call_apropriate_function_t(...)` is the cloud path for already-downloaded Telegram media.
- `check_progress_for_dl` recurses on itself with `asyncio.sleep(EDIT_SLEEP_TIME_OUT)` between edits; it handles "not found" (cancelled) and "depth exceeded" (dead torrent) specially.

When editing the leech pipeline, keep the `_g` (gdrive) and Telegram variants in sync — they intentionally mirror each other.

### Upload ([helper_funcs/upload_to_tg.py](tobrot/helper_funcs/upload_to_tg.py))
- `upload_to_tg(...)` **recurses into directories** (uploads every file) and recurses over split parts. Files over `TG_MAX_FILE_SIZE` are split via `split_large_files` before upload. `upload_single_file` chooses video/audio/document by extension, generates thumbnails (custom per-user thumb in `DOWNLOAD_LOCATION/thumbnails/<user_id>.jpg`, else ffmpeg screenshot via `help_Nekmo_ffmpeg.take_screen_shot`), and **deletes the local file after upload**.
- `upload_to_gdrive(...)` writes a `rclone.conf` from the `RCLONE_CONFIG` env var on the fly, shells out to `rclone copy` then `rclone lsf` to recover the drive file/folder id, builds cloud + optional `INDEX_LINK` inline buttons, and removes the local file/dir after.

### youtube-dl flow
`incoming_youtube_dl_f` → `youtube_dl_extractor.extract_youtube_dl_formats` builds inline buttons whose callback data is pipe-delimited. `call_back_button_handler.button` dispatches any callback containing `|` to `youtube_dl_button.youtube_dl_call_back`, which downloads the chosen format and uploads it.

## Conventions & gotchas

- Every module re-declares the same `logging.basicConfig(level=DEBUG)` boilerplate at import time. Match this pattern when adding modules.
- Many download paths are hardcoded to `/app/DOWNLOADS` (aria2 `--dir`, `mv` to `/app/`) even though `DOWNLOAD_LOCATION` is `/app/DOWNLOADS` in config — this assumes the container layout. Be careful changing one without the other.
- `upload_to_tg` builds Telegram private links via `channel_id = str(AUTH_CHANNEL)[4:]`, a brittle string slice off the auth channel id.
- `AUTH_CHANNEL` always has `539295917` force-appended in `__init__.py`.
- Cloud upload shells out heavily (`subprocess.Popen` with `touch`, `mv`, `rclone`) — these are POSIX-only and assume a Linux deploy, not the Windows dev host.
- `/exec` runs arbitrary shell via `asyncio.create_subprocess_shell`, gated only by `AdminCheck`. `/eval` exists but is commented out.
