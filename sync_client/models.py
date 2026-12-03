from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()

@dataclass
class Record:
    id: str
    action: str = field(default_factory=str)
    data: dict[str, Any] = field(default_factory=dict)
    version: int = 0
    updated_at: str = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "action": self.action, "data": self.data, "version": self.version,
                "updated_at": self.updated_at}

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "Record":
        return cls(id=str(value["id"]), action=str(value["action"]), data=dict(value.get("data") or {}),
                   version=int(value.get("version", 0)),
                   updated_at=str(value.get("updated_at") or utc_now()))

@dataclass
class PendingOperation:
    operation_id: str
    action: str
    record_id: str
    data: dict[str, Any] | None = None
    created_at: str = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        return {"operation_id": self.operation_id, "action": self.action,
                "record_id": self.record_id, "data": self.data,
                "created_at": self.created_at}

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "PendingOperation":
        return cls(operation_id=str(value["operation_id"]),
                   action=str(value["action"]), record_id=str(value["record_id"]),
                   data=dict(value["data"]) if value.get("data") is not None else None,
                   created_at=str(value.get("created_at") or utc_now()))

@dataclass
class SyncState:
    records: dict[str, Record] = field(default_factory=dict)
    pending_operations: list[PendingOperation] = field(default_factory=list)
    client_id: str = field(default_factory=lambda: str(uuid4()))
    cursor: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "records": {key: record.to_dict() for key, record in self.records.items()},
            "pending_operations": [op.to_dict() for op in self.pending_operations],
            "client_id": self.client_id,
            "cursor": self.cursor,
        }

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "SyncState":
        return cls(
            records={str(k): Record.from_dict(v) for k, v in (value.get("records") or {}).items()},
            pending_operations=[PendingOperation.from_dict(x) for x in value.get("pending_operations", [])],
            client_id=str(value.get("client_id") or uuid4()),
            cursor=int(value.get("cursor", 0)),
        )
