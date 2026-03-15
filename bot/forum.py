import requests
from bs4 import BeautifulSoup
import re
import logging

logger = logging.getLogger(__name__)

FORUM_BASE = "https://forum.matrp.ru"

FORUM_SECTIONS = [
    {
        "url": f"{FORUM_BASE}/index.php?forums/zaloby-na-clenov-opg.2990/",
        "name": "Жалобы на ОПГ"
    },
    {
        "url": f"{FORUM_BASE}/index.php?forums/zaloby-na-gos-sotrudnikov.2991/",
        "name": "Жалобы на гос. сотрудников"
    },
    {
        "url": f"{FORUM_BASE}/index.php?forums/zaloby-na-igrokov-ne-sostoasih-v-org.2989/",
        "name": "Жалобы на игроков (без орг)"
    }
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8"
}

def extract_target_from_title(title: str) -> str:
    parts = re.split(r'[/|\\]', title)
    if parts:
        return parts[0].strip()
    return title.strip()

def get_thread_status(thread_url: str) -> str:
    try:
        r = requests.get(thread_url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(r.text, "html.parser")
        label = soup.select_one(".label--primary, .label--success, .label--warning, .label--danger, .label")
        if label:
            return label.get_text(strip=True).upper()
    except Exception:
        pass
    return ""

def scrape_section(section_url: str) -> list[dict]:
    threads = []
    try:
        r = requests.get(section_url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")

        items = soup.select(".structItem--thread")
        for item in items:
            title_el = item.select_one(".structItem-title a:last-child")
            if not title_el:
                continue

            title = title_el.get_text(strip=True)
            href = title_el.get("href", "")
            if not href:
                continue

            if href.startswith("http"):
                link = href
            else:
                link = FORUM_BASE + href

            thread_id_match = re.search(r'threads/[^.]+\.(\d+)/', link)
            if not thread_id_match:
                thread_id_match = re.search(r'\.(\d+)/', link)
            thread_id = thread_id_match.group(1) if thread_id_match else link

            author_el = item.select_one(".structItem-parts .username, .structItem-minor .username")
            author = author_el.get_text(strip=True) if author_el else "Неизвестно"

            prefix_el = item.select_one(".label, .structItem-labels .label")
            status = prefix_el.get_text(strip=True).upper() if prefix_el else ""

            target = extract_target_from_title(title)

            threads.append({
                "id": thread_id,
                "title": title,
                "author": author,
                "target": target,
                "status": status,
                "link": link,
            })
    except Exception as e:
        logger.error(f"Error scraping {section_url}: {e}")
    return threads

def get_all_new_threads(seen_ids: list[str]) -> list[dict]:
    new_threads = []
    seen_set = set(seen_ids)
    for section in FORUM_SECTIONS:
        threads = scrape_section(section["url"])
        for t in threads:
            if t["id"] not in seen_set:
                t["section"] = section["name"]
                new_threads.append(t)
    return new_threads

def format_thread_message(thread: dict) -> str:
    status_line = f"\n✅ Статус: {thread['status']}" if thread.get("status") else ""
    return (
        f"🚨 <b>Новая жалоба</b>\n\n"
        f"📋 {thread['title']}\n"
        f"👤 Автор: <b>{thread['author']}</b>\n"
        f"🎯 На кого: <b>{thread['target']}</b>\n"
        f"📂 Раздел: {thread.get('section', '')}"
        f"{status_line}\n\n"
        f"🔗 {thread['link']}"
    )

def should_notify(thread: dict, chat_config: dict) -> bool:
    watch = chat_config.get("watch", {})
    muted = chat_config.get("muted", [])
    focus = chat_config.get("focus", False)

    author = thread["author"].lower()
    target = thread["target"].lower()

    if focus and not watch:
        return False

    if not focus and not watch:
        return True

    for nick, mode in watch.items():
        nick_lower = nick.lower()
        if nick_lower in muted:
            continue
        if mode == "both" and (nick_lower == author or nick_lower == target):
            return True
        if mode == "author" and nick_lower == author:
            return True
        if mode == "target" and nick_lower == target:
            return True

    if not focus:
        return True

    return False
