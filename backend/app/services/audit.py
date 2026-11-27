"""Audit trail helpers.

Call these inside the request's session; the caller commits. That way the trail
entry and the change it describes are committed in one transaction.
"""

import uuid
from typing import Any

from fastapi import Request
from sqlalchemy.orm import Session

from backend.app.core.http import client_ip, user_agent
from backend.app.models.audit_log import AuditLog
from backend.app.models.user import User


def record(
    db: Session,
    *,
    action: str,
    user: User | None = None,
    entity_type: str | None = None,
    entity_id: uuid.UUID | str | None = None,
    details: dict[str, Any] | None = None,
    request: Request | None = None,
) -> AuditLog:
    entry = AuditLog(
        user_id=user.id if user is not None else None,
        action=action[:100],
        entity_type=entity_type[:60] if entity_type else None,
        entity_id=str(entity_id)[:64] if entity_id is not None else None,
        ip_address=client_ip(request),
        user_agent=user_agent(request),
        details=details,
    )

    db.add(entry)

    return entry
