from urllib.parse import urlparse

import requests

class WebhookAdapter:
    def run(self, intent):
        url = intent.get("url")
        payload = intent.get("payload", {})

        parsed = urlparse(url or "")
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            return {"status": "error", "reason": "webhook URL must be absolute http(s)"}

        r = requests.post(url, json=payload, timeout=10)

        return {
            "status": "sent",
            "response": r.text
        }
