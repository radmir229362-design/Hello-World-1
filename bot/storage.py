import json
import os

STORAGE_FILE = "bot/data.json"

DEFAULT_DATA = {
    "chats": {},
    "seen_threads": []
}

def load():
    if not os.path.exists(STORAGE_FILE):
        save(DEFAULT_DATA.copy())
        return DEFAULT_DATA.copy()
    try:
        with open(STORAGE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if "chats" not in data:
                data["chats"] = {}
            if "seen_threads" not in data:
                data["seen_threads"] = []
            return data
    except Exception:
        return DEFAULT_DATA.copy()

def save(data):
    os.makedirs("bot", exist_ok=True)
    with open(STORAGE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_chat(data, chat_id):
    cid = str(chat_id)
    if cid not in data["chats"]:
        data["chats"][cid] = {
            "active": False,
            "watch": {},
            "muted": [],
            "focus": False
        }
    return data["chats"][cid]

def add_seen(data, thread_id):
    if thread_id not in data["seen_threads"]:
        data["seen_threads"].append(thread_id)
        if len(data["seen_threads"]) > 2000:
            data["seen_threads"] = data["seen_threads"][-1000:]
