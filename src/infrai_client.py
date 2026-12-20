"""Small Infrai HTTP client with envelope-first error handling."""
import os
import time
from typing import Any

import requests


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code, self.detail, self.status = code, detail, status


class InfraiClient:
    def __init__(self, base_url: str = "https://api.infrai.cc"):
        self.base_url = base_url.rstrip("/")
        self.key = os.environ["INFRAI_API_KEY"]

    def _request(self, method: str, path: str, payload: dict | None = None) -> dict:
        for attempt in range(4):
            response = requests.request(
                method=method,
                url=f"{self.base_url}{path}",
                json=payload,
                headers={"Authorization": f"Bearer {self.key}"},
                timeout=30,
            )
            envelope = response.json()
            if response.status_code == 429 and attempt < 3:
                retry_after = response.headers.get("Retry-After")
                time.sleep(float(retry_after) if retry_after else 2**attempt)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, response.status_code)
            return envelope.get("data") or {}
        raise RuntimeError("request retries exhausted")

    def publish(self, queue: str, payload: dict) -> dict:
        # Call sites follow the documented infrai.queue.publish idiom.
        return self._request("POST", "/v1/queue/publish", {"queue": queue, "payload": payload})

    def consume(self, max_messages: int = 10, visibility_timeout: int = 30) -> dict:
        return self._request("POST", "/v1/queue/consume", {"max_messages": max_messages, "visibility_timeout": visibility_timeout})

    def ack(self, message_id: str) -> dict:
        return self._request("POST", "/v1/queue/ack", {"message_id": message_id})


infrai = InfraiClient
