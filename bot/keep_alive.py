from flask import Flask
from threading import Thread
import time
import requests
import logging

logger = logging.getLogger(__name__)

app = Flask('')

@app.route('/')
def home():
    return "МАКС бот работает! ✅"

@app.route('/ping')
def ping():
    return "pong"

def run():
    port = int(__import__('os').environ.get('KEEP_ALIVE_PORT', 5000))
    app.run(host='0.0.0.0', port=port, use_reloader=False)

def self_ping():
    time.sleep(30)
    while True:
        try:
            requests.get("http://127.0.0.1:5000/ping", timeout=5)
        except Exception:
            pass
        time.sleep(300)

def keep_alive():
    t = Thread(target=run, daemon=True)
    t.start()
    p = Thread(target=self_ping, daemon=True)
    p.start()
