"""
Te dice tu TELEGRAM_CHAT_ID.

1. Pon tu TELEGRAM_TOKEN en el archivo .env
2. En Telegram, abre tu bot y mándale cualquier mensaje (por ejemplo "hola")
3. Ejecuta:  py obtener_chat_id.py
"""

import os
import sys
from pathlib import Path

import httpx

from main import cargar_env

sys.stdout.reconfigure(encoding="utf-8")
cargar_env(Path(__file__).parent / ".env")
token = os.environ.get("TELEGRAM_TOKEN")
if not token:
    sys.exit("Falta TELEGRAM_TOKEN en el archivo .env")

r = httpx.get(f"https://api.telegram.org/bot{token}/getUpdates", timeout=30)
datos = r.json()
if not datos.get("ok"):
    sys.exit(f"Telegram respondió con error: {datos}")

chats = {
    u["message"]["chat"]["id"]: u["message"]["chat"].get("first_name", "")
    for u in datos["result"]
    if "message" in u
}
if not chats:
    sys.exit("No hay mensajes. Escríbele algo a tu bot en Telegram y vuelve a intentar.")

for chat_id, nombre in chats.items():
    print(f"TELEGRAM_CHAT_ID={chat_id}   ({nombre})")
print("\nCopia esa línea en tu archivo .env")
