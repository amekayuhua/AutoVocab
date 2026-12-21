import sys
from pathlib import Path
import requests

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import config

def send_telegram_message(text: str) -> bool:
    if not config.telegram or not config.telegram.bot_token or not config.telegram.chat_id:
        print("[Telegram Notification] Skipped: Telegram bot token or chat_id not configured in config.json")
        return False

    url = f"https://api.telegram.org/bot{config.telegram.bot_token}/sendMessage"
    proxies = {}
    if config.telegram.proxy:
        proxies = {
            "http": config.telegram.proxy,
            "https": config.telegram.proxy,
        }

    # Telegram message character limit is 4096
    chunks = [text[i:i + 4000] for i in range(0, len(text), 4000)] if len(text) > 4000 else [text]
    
    success = True
    for chunk in chunks:
        payload = {
            "chat_id": config.telegram.chat_id,
            "text": chunk,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True
        }
        try:
            resp = requests.post(url, json=payload, proxies=proxies, timeout=15)
            if resp.status_code != 200:
                # If markdown parsing fails, fallback to plain text
                payload.pop("parse_mode", None)
                resp = requests.post(url, json=payload, proxies=proxies, timeout=15)
            
            resp.raise_for_status()
            print(f"[Telegram Notification] Message chunk sent successfully.")
        except Exception as e:
            print(f"[Telegram Notification] Failed to send telegram message: {e}", file=sys.stderr)
            success = False
            
    return success

if __name__ == "__main__":
    if len(sys.argv) > 1:
        msg = " ".join(sys.argv[1:])
    else:
        msg = sys.stdin.read()
    
    if not msg.strip():
        print("Usage: python notify_telegram.py <message> or echo <message> | python notify_telegram.py")
        sys.exit(1)
        
    ok = send_telegram_message(msg.strip())
    sys.exit(0 if ok else 1)
