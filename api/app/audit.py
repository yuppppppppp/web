import json

import anyio
from sqladmin.audit import AuditBackend, AuditEntry
from sqladmin.authentication import get_current_user_id

from app.db import SessionLocal
from app.models import AuditLog


def audit_row(entry: AuditEntry, request) -> AuditLog:
    return AuditLog(created_at=entry.timestamp, user_id=get_current_user_id(request),
                    action=entry.action, identity=entry.identity, object_id=entry.pk,
                    changes=json.loads(json.dumps(entry.changes, default=str)) if entry.changes is not None else None)


class DatabaseAuditBackend(AuditBackend):
    async def log(self, entry: AuditEntry, request) -> None:
        row = audit_row(entry, request)
        await anyio.to_thread.run_sync(self.persist, row)

    def persist(self, row):
        with SessionLocal() as session:
            session.add(row)
            session.commit()
