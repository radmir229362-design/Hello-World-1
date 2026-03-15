import json
import os

DEFAULT_DATA = {
    "chats": {},
    "seen_threads": [],
    "bot_name": "МАКС",
    "bot_name_password": "maks2024"
}

def load(data_file: str = "bot/data.json") -> dict:
    if not os.path.exists(data_file):
        save(DEFAULT_DATA.copy(), data_file)
        return DEFAULT_DATA.copy()
    try:
        with open(data_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            if "chats" not in data:
                data["chats"] = {}
            if "seen_threads" not in data:
                data["seen_threads"] = []
            if "bot_name" not in data:
                data["bot_name"] = "МАКС"
            if "bot_name_password" not in data:
                data["bot_name_password"] = "maks2024"
            return data
    except Exception:
        return DEFAULT_DATA.copy()

def save(data: dict, data_file: str = "bot/data.json"):
    os.makedirs(os.path.dirname(data_file), exist_ok=True)
    with open(data_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_chat(data: dict, chat_id) -> dict:
    cid = str(chat_id)
    if cid not in data["chats"]:
        data["chats"][cid] = {
            "active": False,
            "watch": {},
            "muted": [],
            "focus": False,
            "bot_name": "",
            "voice": False
        }
    chat = data["chats"][cid]
    if "bot_name" not in chat:
        chat["bot_name"] = ""
    if "voice" not in chat:
        chat["voice"] = False
    return chat

def get_bot_name(data: dict, chat_id) -> str:
    cid = str(chat_id)
    chat = data["chats"].get(cid, {})
    return chat.get("bot_name") or data.get("bot_name", "МАКС")

def add_seen(data: dict, thread_id: str):
    if thread_id not in data["seen_threads"]:
        data["seen_threads"].append(thread_id)
        if len(data["seen_threads"]) > 2000:
            data["seen_threads"] = data["seen_threads"][-1000:]
