import yt_dlp
import os
import re
import tempfile
import logging

logger = logging.getLogger(__name__)

URL_PATTERN = re.compile(
    r'(https?://(www\.)?(youtube\.com/watch\?v=|youtu\.be/|instagram\.com/(p|reel|tv)/|tiktok\.com/)[^\s]+)',
    re.IGNORECASE
)

def extract_url(text: str) -> str | None:
    match = URL_PATTERN.search(text)
    return match.group(0) if match else None

def download_video(url: str) -> tuple[str | None, str | None]:
    tmpdir = tempfile.mkdtemp()
    output_template = os.path.join(tmpdir, "%(title)s.%(ext)s")

    ydl_opts = {
        "outtmpl": output_template,
        "format": "best[filesize<50M]/best[height<=720]/best",
        "quiet": True,
        "no_warnings": True,
        "max_filesize": 50 * 1024 * 1024,
        "socket_timeout": 30,
        "retries": 3,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            title = info.get("title", "video")

            for fname in os.listdir(tmpdir):
                fpath = os.path.join(tmpdir, fname)
                size = os.path.getsize(fpath)
                if size > 50 * 1024 * 1024:
                    os.remove(fpath)
                    return None, f"Видео слишком большое ({size // 1024 // 1024} МБ). Максимум 50 МБ."
                return fpath, title

    except yt_dlp.utils.DownloadError as e:
        err_str = str(e)
        if "Private video" in err_str or "login" in err_str.lower():
            return None, "Видео приватное или требует авторизацию."
        if "not available" in err_str.lower():
            return None, "Видео недоступно."
        logger.error(f"Download error for {url}: {e}")
        return None, f"Ошибка загрузки."
    except Exception as e:
        logger.error(f"Unexpected error for {url}: {e}")
        return None, "Произошла ошибка при загрузке видео."

    return None, "Файл не найден после скачивания."
