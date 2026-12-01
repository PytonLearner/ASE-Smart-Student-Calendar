"""
PERSOANA 3 - notificări: în platformă și prin e-mail, cu 7 zile și cu o zi
înaintea evenimentului.

Local, notificările sunt doar PROGRAMATE (calculăm data trimiterii).
Trimiterea efectivă a e-mailurilor ține de F4 (server SMTP, conturi reale);
nu stocăm adrese de e-mail reale în proiect.
"""
from datetime import timedelta

from config import settings
from config.calendar_utils import to_date

# Marcajele de perioadă pentru care notificăm (începutul vacanței/sesiunii e util)
NOTIFY_BOUNDARIES = {None, "start"}


def should_notify(event: dict) -> bool:
    return event.get("boundary") in NOTIFY_BOUNDARIES


def schedule_notifications(event: dict, recipients: list) -> list:
    """Funcția comună din convenție: eveniment + destinatari -> notificări programate."""
    if not should_notify(event):
        return []
    day = to_date(event["date"])
    notifications = []
    for student_id in recipients:
        for days_before in settings.NOTIFICATION_DAYS_BEFORE:
            for channel in settings.NOTIFICATION_CHANNELS:
                notifications.append({
                    "event_id": event["event_id"],
                    "student_id": student_id,
                    "title": event["title"],
                    "event_date": day.isoformat(),
                    "notify_date": (day - timedelta(days=days_before)).isoformat(),
                    "days_before": days_before,
                    "channel": channel,
                    "status": "programată",
                })
    return notifications


def notification_text(n: dict) -> str:
    when = "mâine" if n["days_before"] == 1 else f"peste {n['days_before']} zile"
    return f"{n['title']}: {when} ({to_date(n['event_date']).strftime('%d.%m.%Y')})"