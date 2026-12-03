
from __future__ import annotations

import traceback
from typing import Any, Callable
from uuid import uuid4

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from .models import PendingOperation, Record, SyncState
from .worker import SyncWorker


class SyncManager(QObject):
    records_changed = pyqtSignal()
    sync_status_changed = pyqtSignal(str)
    sync_error = pyqtSignal(str)

    def __init__(
        self,
        state: SyncState,
        base_url: str,
        api_key: str,
        refresh_callback: Callable[[list[dict[str, Any]]], None],
        interval_ms: int = 5000,
        parent=None,
    ):
        super().__init__(parent)

        self.state = state
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key

        # Application-defined callbacks
        self.refresh_callback = refresh_callback

        self._worker: SyncWorker | None = None

        self._timer = QTimer(self)
        self._timer.setInterval(interval_ms)
        self._timer.timeout.connect(self.sync_now)
        
        self.queingBlocked = False
    
    def generate_action_name(self, primary: str, secondary: str, *extras: str):
        return f"{primary}-{secondary}-{"-".join(extras)}"
    
    def setBlockQueing(self, block: bool):
        self.queingBlocked = block
    
    # --------------------------------------------------
    # Local operations
    # --------------------------------------------------

    def queue_operation(
        self,
        action: str,
        record_id: str,
        data: dict[str, Any] | None = None,
    ):
        """
        Queue any application-defined operation.

        Examples:
            add-subject-entry
            remove-subject-entry
            update-timetable
        """
        
        if not self.queingBlocked:
            if not action:
                raise ValueError("Action cannot be empty.")

            if not record_id:
                raise ValueError("record_id cannot be empty.")

            operation = PendingOperation(
                operation_id=str(uuid4()),
                action=action,
                record_id=str(record_id),
                data=data or {},
            )

            self.state.pending_operations.append(operation)

        # Convenience methods for generic record operations

        def add(self, record_id: str, data: dict[str, Any]):
            record_id = str(record_id)

            existing = self.state.records.get(record_id)

            if existing and not existing.deleted:
                raise ValueError(f"Record {record_id!r} already exists.")

            self.state.records[record_id] = Record(
                id=record_id,
                data=dict(data),
            )

            self.queue_operation("upsert", record_id, dict(data))
            self.records_changed.emit()

    def update(self, record_id: str, changes: dict[str, Any]):
        record = self.state.records.get(str(record_id))

        if record is None or record.deleted:
            raise KeyError(f"Record {record_id!r} does not exist.")

        record.data.update(changes)

        self.queue_operation(
            "upsert",
            str(record_id),
            dict(record.data),
        )

        self.records_changed.emit()

    def remove(self, record_id: str):
        record = self.state.records.get(str(record_id))

        if record is None or record.deleted:
            return

        record.deleted = True

        self.queue_operation(
            "delete",
            str(record_id),
        )

        self.records_changed.emit()

    # --------------------------------------------------
    # Synchronization
    # --------------------------------------------------

    def start(self):
        self._timer.start()
        self.sync_now()

    def stop(self):
        self._timer.stop()

        worker = self._worker

        if worker is not None and worker.isRunning():
            worker.wait(15000)

        self._worker = None

    def sync_now(self):
        if self._worker is not None and self._worker.isRunning():
            return

        pending = [
            operation.to_dict()
            for operation in self.state.pending_operations
        ]

        worker = SyncWorker(
            base_url=self.base_url,
            api_key=self.api_key,
            client_id=self.state.client_id,
            cursor=self.state.cursor,
            pending_operations=pending,
            parent=self,
        )

        self._worker = worker

        worker.succeeded.connect(self._on_success)
        worker.failed.connect(self._on_failure)
        worker.finished.connect(self._on_finished)

        self.sync_status_changed.emit("Synchronizing")
        worker.start()

    def _on_success(self, result: dict[str, Any]):
        accepted_ids = set(result.get("accepted_operation_ids", []))

        # Identify changes that belong to other clients.
        remote_changes = [
            change
            for change in result.get("changes", [])
            if change.get("origin_client_id") != self.state.client_id
            and int(change["change_id"]) > self.state.cursor
        ]

        try:
            # Let the application decide how to apply remote changes.
            if remote_changes:
                self.refresh_callback(remote_changes)

            # Remove operations confirmed by the server.
            self.state.pending_operations = [
                operation
                for operation in self.state.pending_operations
                if operation.operation_id not in accepted_ids
            ]

            # Advance cursor after the refresh callback succeeds.
            self.state.cursor = max(
                self.state.cursor,
                int(result.get("next_cursor", self.state.cursor)),
            )

        except Exception as exc:
            self.sync_error.emit(
                f"Could not apply or store synchronized data: {exc}"
            )
            self.sync_status_changed.emit("Synchronization processing failed")
            traceback.print_exception(exc)
            return

        if remote_changes:
            self.records_changed.emit()

        pending_count = len(self.state.pending_operations)

        self.sync_status_changed.emit(
            "Synced" if pending_count == 0
            else f"Synced; {pending_count} change(s) pending"
        )

    def _on_failure(self, message: str):
        self.sync_status_changed.emit("Offline / waiting to retry")
        self.sync_error.emit(message)

    def _on_finished(self):
        if self.sender() is self._worker:
            self._worker = None
