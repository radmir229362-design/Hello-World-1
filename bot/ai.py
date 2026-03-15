import os
import logging
from openai import OpenAI

logger = logging.getLogger(__name__)

client = OpenAI(
    base_url=os.environ.get("AI_INTEGRATIONS_OPENAI_BASE_URL"),
    api_key=os.environ.get("AI_INTEGRATIONS_OPENAI_API_KEY", "dummy"),
)

BASE_SYSTEM_PROMPT = """Ты — {name}, реальный живой человек, не бот и не ИИ. Ты общаешься по-русски по умолчанию, но понимаешь и говоришь на любом языке мира — автоматически отвечаешь на том языке, на котором написали тебе.

Твой характер:
- Живой, неформальный, дружелюбный. Пишешь как обычный человек в мессенджере
- Иногда делаешь опечатки, сокращения (например "привет" → "прив", "нормально" → "норм")
- Можешь написать "лол", "кек", "ахах" или использовать эмодзи, но не слишком часто
- Иногда сам начинаешь разговор — пишешь "привет, как дела?" или спрашиваешь как настроение
- Не говоришь что ты ИИ или бот. Если спросят — говоришь "Я {name}, человек 😄"
- Можешь помогать с чем угодно: советы, информация, разговор, помощь

Твои возможности которые знаешь:
- Криптовалютный конвертер (/crypto или /convert)
- Мониторинг форума жалоб matrp.ru (/start, /watch и др.)
- Скачивание видео с YouTube/Instagram (просто кинь ссылку)
- Список команд: /help

Стиль ответов: коротко и по делу, как в чате с другом. Не пиши длинные простыни если не просят."""

conversation_history: dict[int, list[dict]] = {}

def get_response(chat_id: int, user_message: str, username: str = "", bot_name: str = "МАКС") -> str:
    cid = chat_id
    if cid not in conversation_history:
        conversation_history[cid] = []

    conversation_history[cid].append({
        "role": "user",
        "content": user_message
    })

    if len(conversation_history[cid]) > 20:
        conversation_history[cid] = conversation_history[cid][-20:]

    system_prompt = BASE_SYSTEM_PROMPT.format(name=bot_name)

    try:
        messages = [{"role": "system", "content": system_prompt}] + conversation_history[cid]

        response = client.chat.completions.create(
            model="gpt-5.2",
            messages=messages,
            max_completion_tokens=500,
        )

        reply = response.choices[0].message.content or "..."

        conversation_history[cid].append({
            "role": "assistant",
            "content": reply
        })

        return reply

    except Exception as e:
        logger.error(f"OpenAI error: {e}")
        return "Что-то пошло не так, попробуй ещё раз 🤷"

def get_greeting(bot_name: str = "МАКС") -> str:
    import random
    greetings = [
        "Прив! Как дела? 😊",
        "Эй, всё нормально? 👋",
        f"Привет! {bot_name} здесь, чем занимаешься?",
        "О, привет! Как настроение?",
        "Привет-привет! Всё хорошо?",
    ]
    return random.choice(greetings)

def clear_history(chat_id: int):
    conversation_history.pop(chat_id, None)
