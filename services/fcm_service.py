import json
import logging
import os

import firebase_admin
from firebase_admin import credentials, messaging
from sqlalchemy.orm import Session
from sqlalchemy import text

logger = logging.getLogger(__name__)

# Thresholds mirror the main backend's classify_range logic
_ALERT_STATUSES = {"fever", "high fever", "hypothermia"}


def _status(value: float) -> str:
    if value < 36.0:
        return "hypothermia"
    if value < 38.0:
        return "normal"
    if value < 39.0:
        return "fever"
    return "high fever"


def _init_firebase() -> None:
    if firebase_admin._apps:
        return
    creds_json = os.getenv("FIREBASE_CREDENTIALS_JSON")
    if not creds_json:
        logger.warning("FIREBASE_CREDENTIALS_JSON not set — FCM notifications disabled")
        return
    cred = credentials.Certificate(json.loads(creds_json))
    firebase_admin.initialize_app(cred)


def maybe_send_fever_alert(db: Session, child_id: int, child_name: str, value: float) -> None:
    """Send an FCM alert to all parents of child_id if the reading warrants one."""
    status = _status(value)
    if status not in _ALERT_STATUSES:
        return

    _init_firebase()
    if not firebase_admin._apps:
        return

    # Query parent FCM tokens via the shared DB tables
    rows = db.execute(
        text(
            "SELECT pp.fcm_token FROM parents_profiles pp "
            "JOIN child_parent_links cpl ON pp.id = cpl.parent_id "
            "WHERE cpl.child_id = :child_id AND pp.fcm_token IS NOT NULL"
        ),
        {"child_id": child_id},
    ).fetchall()

    tokens = [row[0] for row in rows if row[0]]
    if not tokens:
        return

    message = messaging.MulticastMessage(
        tokens=tokens,
        notification=messaging.Notification(
            title=f"⚠️ {child_name} — {status.title()}",
            body=f"Temperature is {status} ({value:.1f}°C)",
        ),
        data={
            "child_id": str(child_id),
            "child_name": child_name,
            "range_status": status,
        },
    )

    try:
        response = messaging.send_each_for_multicast(message)
        if response.failure_count:
            for i, result in enumerate(response.responses):
                if not result.success:
                    logger.warning("FCM send failed for token %s: %s", tokens[i], result.exception)
    except Exception:
        logger.exception("Failed to send FCM alert for child %s", child_id)
