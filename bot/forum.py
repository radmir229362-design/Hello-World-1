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

# Cache: forum_username -> game_nick
_game_nick_cache: dict[str, str] = {}

GAME_NICK_KEYWORDS = ["ник", "nick", "персонаж", "character", "игров", "game", "имя"]


def extract_target_from_title(title: str) -> str:
    parts = re.split(r'[/|\\]', title)
    if parts:
        return parts[0].strip()
    return title.strip()


def get_game_nick_from_profile(profile_url: str) -> str:
    """Visit a member's profile and extract their in-game nickname from custom fields."""
    try:
        r = requests.get(profile_url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(r.text, "html.parser")

        # XenForo custom profile fields: look for dt/dd pairs
        for dt in soup.select("dl.pairs dt, dl.pairs--justified dt, .memberProfileBanner dl dt"):
            dt_text = dt.get_text(strip=True).lower()
            if any(k in dt_text for k in GAME_NICK_KEYWORDS):
                dd = dt.find_next_sibling("dd")
                if dd:
                    nick = dd.get_text(strip=True)
                    if nick:
                        return nick

        # Also try: memberTooltip or block--memberProperties style
        for item in soup.select(".memberProfileBanner .pairs, .block--memberProperties .pairs"):
            text = item.get_text(" ", strip=True).lower()
            if any(k in text for k in GAME_NICK_KEYWORDS):
                dd = item.select_one("dd")
                if dd:
                    nick = dd.get_text(strip=True)
                    if nick:
                        return nick

    except Exception as e:
        logger.warning(f"Could not get game nick from {profile_url}: {e}")
    return ""


def get_thread_details(thread_url: str, forum_author: str) -> dict:
    """
    Visit the thread page to get:
    - Thread status (prefix label)
    - Author's in-game nickname (from post sidebar or profile link)
    """
    result = {"status": "", "author_game_nick": ""}

    # Check cache first
    if forum_author in _game_nick_cache:
        result["author_game_nick"] = _game_nick_cache[forum_author]

    try:
        r = requests.get(thread_url, headers=HEADERS, timeout=12)
        soup = BeautifulSoup(r.text, "html.parser")

        # Get status/prefix label
        label = soup.select_one(
            ".label--primary, .label--success, .label--warning, "
            ".label--danger, .label, .threadmark-category"
        )
        if label:
            result["status"] = label.get_text(strip=True).upper()

        # Get in-game nick from first post's author sidebar (if not cached)
        if not result["author_game_nick"]:
            first_post = soup.select_one(".message--post, .message")
            if first_post:
                # XenForo shows custom fields in the user info area
                for dt in first_post.select(".pairs dt, .message-userDetails dt"):
                    dt_text = dt.get_text(strip=True).lower()
                    if any(k in dt_text for k in GAME_NICK_KEYWORDS):
                        dd = dt.find_next_sibling("dd")
                        if dd:
                            nick = dd.get_text(strip=True)
                            if nick:
                                result["author_game_nick"] = nick
                                _game_nick_cache[forum_author] = nick
                                break

            # If still not found, try to get profile URL and visit it
            if not result["author_game_nick"]:
                profile_link = soup.select_one(
                    ".message--post .message-userDetails a[href*='/members/'], "
                    ".message--post .username[href*='/members/']"
                )
                if profile_link:
                    profile_href = profile_link.get("href", "")
                    if profile_href:
                        if not profile_href.startswith("http"):
                            profile_href = FORUM_BASE + profile_href
                        nick = get_game_nick_from_profile(profile_href)
                        if nick:
                            result["author_game_nick"] = nick
                            _game_nick_cache[forum_author] = nick

    except Exception as e:
        logger.error(f"Error getting thread details from {thread_url}: {e}")

    return result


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

            link = href if href.startswith("http") else FORUM_BASE + href

            thread_id_match = re.search(r'threads/[^.]+\.(\d+)/', link)
            if not thread_id_match:
                thread_id_match = re.search(r'\.(\d+)/', link)
            thread_id = thread_id_match.group(1) if thread_id_match else link

            author_el = item.select_one(
                ".structItem-parts .username, .structItem-minor .username"
            )
            forum_author = author_el.get_text(strip=True) if author_el else "Неизвестно"

            prefix_el = item.select_one(".label, .structItem-labels .label")
            status = prefix_el.get_text(strip=True).upper() if prefix_el else ""

            target = extract_target_from_title(title)

            threads.append({
                "id": thread_id,
                "title": title,
                "forum_author": forum_author,
                "author": forum_author,        # will be replaced with game nick below
                "author_game_nick": "",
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
    is_first_run = len(seen_set) == 0

    for section in FORUM_SECTIONS:
        threads = scrape_section(section["url"])
        for t in threads:
            if t["id"] not in seen_set:
                t["section"] = section["name"]

                if is_first_run:
                    # On first run: just mark threads as seen, don't notify
                    t["author"] = t["forum_author"]
                    t["_skip_notify"] = True
                else:
                    # Real new thread: fetch details to get in-game nick
                    details = get_thread_details(t["link"], t["forum_author"])
                    if details["status"]:
                        t["status"] = details["status"]
                    if details["author_game_nick"]:
                        t["author_game_nick"] = details["author_game_nick"]
                        t["author"] = details["author_game_nick"]
                    else:
                        t["author"] = t["forum_author"]

                new_threads.append(t)

    return new_threads


def format_thread_message(thread: dict) -> str:
    status_line = f"\n✅ Статус: {thread['status']}" if thread.get("status") else ""

    # Show forum nick in brackets if different from game nick
    author_display = thread["author"]
    forum_nick = thread.get("forum_author", "")
    if forum_nick and forum_nick != author_display:
        author_display = f"{author_display} ({forum_nick})"

    return (
        f"🚨 <b>Новая жалоба</b>\n\n"
        f"📋 {thread['title']}\n"
        f"👤 Автор: <b>{author_display}</b>\n"
        f"🎯 На кого: <b>{thread['target']}</b>\n"
        f"📂 Раздел: {thread.get('section', '')}"
        f"{status_line}\n\n"
        f"🔗 {thread['link']}"
    )


def should_notify(thread: dict, chat_config: dict) -> bool:
    watch = chat_config.get("watch", {})
    muted = chat_config.get("muted", [])
    focus = chat_config.get("focus", False)

    # Check both game nick and forum nick for author
    author_game = thread.get("author", "").lower()
    author_forum = thread.get("forum_author", "").lower()
    target = thread["target"].lower()

    if focus and not watch:
        return False

    if not focus and not watch:
        return True

    for nick, mode in watch.items():
        nick_lower = nick.lower()
        if nick_lower in [m.lower() for m in muted]:
            continue

        author_match = (nick_lower == author_game or nick_lower == author_forum)
        target_match = nick_lower == target

        if mode == "both" and (author_match or target_match):
            return True
        if mode == "author" and author_match:
            return True
        if mode == "target" and target_match:
            return True

    if not focus:
        return True

    return False
