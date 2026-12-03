from __future__ import annotations
from typing import Any
import requests
from PyQt6.QtCore import QThread, pyqtSignal
import traceback


class SyncWorker(QThread):
    succeeded = pyqtSignal(dict)
    failed = pyqtSignal(str)

    def __init__(self, base_url: str, api_key: str, client_id: str,
                 cursor: int, pending_operations: list[dict[str, Any]],
                 timeout: float = 12.0, parent=None):
        super().__init__(parent)
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.client_id = client_id
        self.cursor = cursor
        self.pending_operations = pending_operations
        self.timeout = timeout

    def run(self):
        headers = {"X-API-Key": self.api_key, "X-Client-ID": self.client_id}
        
        try:
            accepted_ids = []
            if self.pending_operations:
                response = requests.post(
                    f"{self.base_url}/sync/push",
                    json={"client_id": self.client_id, "operations": self.pending_operations},
                    headers=headers, timeout=self.timeout
                )
                
                response.raise_for_status()
                accepted_ids = response.json().get("accepted_operation_ids", [])

            response = requests.get(
                f"{self.base_url}/sync/pull", params={"since": self.cursor},
                headers=headers, timeout=self.timeout
            )
            
            response.raise_for_status()
            payload = response.json()
            self.succeeded.emit({
                "accepted_operation_ids": accepted_ids,
                "changes": payload.get("changes", []),
                "next_cursor": int(payload.get("next_cursor", self.cursor)),
            })
        except requests.RequestException as exc:
            self.failed.emit(str(exc))
            traceback.print_exception(exc)
        except Exception as exc:
            self.failed.emit(f"Unexpected sync error: {exc}")
