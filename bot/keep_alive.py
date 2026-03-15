from flask import Flask
from threading import Thread

app = Flask('')

@app.route('/')
def home():
    return "МАКС бот работает! ✅"

def run():
    port = int(__import__('os').environ.get('KEEP_ALIVE_PORT', 5000))
    app.run(host='0.0.0.0', port=port, use_reloader=False)

def keep_alive():
    t = Thread(target=run, daemon=True)
    t.start()
