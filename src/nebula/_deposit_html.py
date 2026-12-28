"""Écran privé du dépôt explicite et de son reçu de référence."""

from datetime import datetime
from html import escape



def _time(timestamp: datetime) -> str:
    value = timestamp.isoformat()
    display = timestamp.replace(microsecond=0).isoformat().replace("T", " ").removesuffix("+00:00") + " UTC"
    return f'<time datetime="{escape(value)}">{escape(display)}</time>'
