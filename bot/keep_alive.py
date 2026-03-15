from flask import Flask
from threading import Thread
import time
import requests
import logging

logger = logging.getLogger(__name__)

_apps: dict[int, Flask] = {}


def start_keep_alive(port: int = 5000):
    if port in _apps:
        return

    app = Flask(f'bot_{port}')
    _apps[port] = app

    @app.route('/')
    def home():
        return f"МАКС бот работает на порту {port}! ✅"

    @app.route('/ping')
    def ping():
        return "pong"

    def run():
        app.run(host='0.0.0.0', port=port, use_reloader=False)

    def self_ping():
        time.sleep(30)
        while True:
            try:
                requests.get(f"http://127.0.0.1:{port}/ping", timeout=5)
            except Exception:
                pass
            time.sleep(300)

    t = Thread(target=run, daemon=True)
    t.start()
    p = Thread(target=self_ping, daemon=True)
    p.start()


# Legacy compat
def keep_alive():
    start_keep_alive(5000)
