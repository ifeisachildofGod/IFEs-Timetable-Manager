
from __future__ import annotations

import os
from uuid import UUID
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Query
from pydantic import BaseModel, Field


# ============================================================
# CONFIGURATION
# ============================================================

API_KEY = os.getenv("SYNC_API_KEY", "demo-key-change-me")

app = FastAPI(
    title="IFEs Sync Server",
    version="2.0.0"
)


# ============================================================
# IN-MEMORY STORAGE
# ============================================================

# All operations received from clients.
change_log: list[dict[str, Any]] = []

# Used to prevent the same operation from being processed twice.
processed_operations: set[tuple[str, str]] = set()

# Server-side record counter.
change_counter = 0


# ============================================================
# MODELS
# ============================================================

class SyncOperation(BaseModel):
    operation_id: str
    action: str
    record_id: str
    data: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class PushRequest(BaseModel):
    client_id: str
    operations: list[SyncOperation] = Field(default_factory=list)


# ============================================================
# AUTHENTICATION
# ============================================================

def authenticate(
    x_api_key: str | None,
    x_client_id: str | None
):
    if x_api_key != API_KEY:
        raise HTTPException(
            status_code=401,
            detail="Invalid API key"
        )

    if not x_client_id:
        raise HTTPException(
            status_code=400,
            detail="Missing X-Client-ID header"
        )

    try:
        UUID(x_client_id)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid client ID"
        )

    return x_client_id


# ============================================================
# PUSH OPERATIONS
# ============================================================

@app.post("/sync/push")
async def push_operations(
    request: PushRequest,
    x_api_key: str | None = Header(default=None),
    x_client_id: str | None = Header(default=None)
):
    client_id = authenticate(x_api_key, x_client_id)

    if request.client_id != client_id:
        raise HTTPException(
            status_code=400,
            detail="Client ID mismatch"
        )

    global change_counter

    accepted_operation_ids = []

    for operation in request.operations:

        # Validate operation ID.
        try:
            UUID(operation.operation_id)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid operation ID: {operation.operation_id}"
            )

        if not operation.action.strip():
            raise HTTPException(
                status_code=400,
                detail="Operation action cannot be empty"
            )

        if not operation.record_id.strip():
            raise HTTPException(
                status_code=400,
                detail="Record ID cannot be empty"
            )

        operation_key = (
            client_id,
            operation.operation_id
        )

        # Ignore operations already processed.
        if operation_key in processed_operations:
            accepted_operation_ids.append(
                operation.operation_id
            )
            continue

        change_counter += 1

        change = {
            "change_id": change_counter,
            "origin_client_id": client_id,
            "operation_id": operation.operation_id,
            "action": operation.action,
            "record_id": operation.record_id,
            "data": operation.data,
            "created_at": operation.created_at.isoformat(),
            "received_at": datetime.now(timezone.utc).isoformat()
        }

        # Store the operation in the change log.
        change_log.append(change)

        processed_operations.add(operation_key)

        accepted_operation_ids.append(
            operation.operation_id
        )

    return {
        "success": True,
        "accepted_operation_ids": accepted_operation_ids,
        "server_cursor": change_counter
    }


# ============================================================
# PULL OPERATIONS
# ============================================================

@app.get("/sync/pull")
async def pull_operations(
    since: int = Query(default=0, ge=0),
    limit: int = Query(default=500, ge=1, le=1000),
    x_api_key: str | None = Header(default=None),
    x_client_id: str | None = Header(default=None)
):
    authenticate(x_api_key, x_client_id)

    # Find changes newer than the client's cursor.
    available_changes = [
        change
        for change in change_log
        if change["change_id"] > since
    ]

    # Return only the requested number.
    changes = available_changes[:limit]

    if changes:
        next_cursor = changes[-1]["change_id"]
    else:
        next_cursor = since

    return {
        "success": True,
        "changes": changes,
        "next_cursor": next_cursor,
        "has_more": len(available_changes) > limit
    }


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health")
async def health():
    return {
        "status": "online",
        "total_changes": len(change_log),
        "server_cursor": change_counter
    }


# ============================================================
# OPTIONAL: VIEW SERVER CHANGE LOG
# ============================================================

@app.get("/sync/debug")
async def debug_changes(
    x_api_key: str | None = Header(default=None)
):
    if x_api_key != API_KEY:
        raise HTTPException(
            status_code=401,
            detail="Invalid API key"
        )

    return {
        "total_changes": len(change_log),
        "changes": change_log
    }
