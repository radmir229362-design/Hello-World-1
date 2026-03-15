import re
import os
import tempfile
import logging

logger = logging.getLogger(__name__)


def clean_html(text: str) -> str:
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'https?://\S+', 'ссылка', text)
    text = text.strip()
    return text


def text_to_voice(text: str) -> str | None:
    """Convert text to an MP3 voice file. Returns file path or None on error."""
    try:
        from gtts import gTTS
        clean = clean_html(text)
        if not clean:
            return None
        if len(clean) > 1000:
            clean = clean[:1000] + "..."
        tts = gTTS(text=clean, lang="ru", slow=False)
        tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False, dir="/tmp")
        tts.save(tmp.name)
        return tmp.name
    except Exception as e:
        logger.error(f"TTS error: {e}")
        return None


def remove_voice_file(path: str):
    try:
        if path and os.path.exists(path):
            os.remove(path)
    except Exception:
        pass
