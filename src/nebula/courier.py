"""Courriels de Nebula : avis de tour mis en file, puis remise au serveur SMTP (NBL-D343).

Un courriel ne dit jamais que « le rapport du tour N est là » ou « vos ordres sont attendus » : aucun contenu de partie,
aucun nom de joueur. Un envoi dont l'issue est inconnue n'est pas refait.
"""

from dataclasses import dataclass, field
from datetime import timezone
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
import smtplib
import ssl
from typing import Callable, Mapping, Optional

from .access import AccessStore, Mail, canonical_address
from .durable import DurableGame
from .notices import _ORDER_REMINDERS, NoticeLedger, NoticeState, reserve_order_reminder


class MailRefused(Exception):
    """Le serveur n'a certainement pas pris le courriel : un autre essai est sans risque de doublon."""


@dataclass(frozen=True)
class SmtpSettings:
    host: str
    port: int
    sender: str
    user: Optional[str] = None
    password: Optional[str] = field(default=None, repr=False)

    @classmethod
    def from_environment(cls, environ: Mapping[str, str]) -> "SmtpSettings":
        try:
            return cls(environ["NEBULA_SMTP_HOTE"], int(environ.get("NEBULA_SMTP_PORT", "465")),
                       canonical_address(environ["NEBULA_SMTP_EXPEDITEUR"]),
                       environ.get("NEBULA_SMTP_COMPTE") or None, environ.get("NEBULA_SMTP_SECRET") or None)
        except (KeyError, ValueError) as error:
            raise ValueError("reglages_smtp_invalides") from error


def compose(mail: Mail, sender: str) -> EmailMessage:
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = f"Nebula <{sender}>", mail.address, mail.subject
    message["Date"] = formatdate()
    message["Message-ID"] = make_msgid(domain=sender.partition("@")[2])
    message["Auto-Submitted"] = "auto-generated"
    message.set_content(mail.body)
    return message


def smtp_sender(settings: SmtpSettings) -> Callable[[Mail], None]:
    """Envoi chiffré : TLS dès la connexion sur le port 465, STARTTLS obligatoire sur les autres."""

    def send(mail: Mail) -> None:
        context = ssl.create_default_context()
        try:
            if settings.port == 465:
                server = smtplib.SMTP_SSL(settings.host, settings.port, timeout=30, context=context)
            else:
                server = smtplib.SMTP(settings.host, settings.port, timeout=30)
        except (OSError, smtplib.SMTPException) as error:
            raise MailRefused("serveur_injoignable") from error
        try:
            try:
                if settings.port != 465:
                    server.starttls(context=context)
                if settings.user is not None:
                    server.login(settings.user, settings.password or "")
            except (OSError, smtplib.SMTPException) as error:
                raise MailRefused("connexion_refusee") from error
            try:
                server.send_message(compose(mail, settings.sender))
            except (smtplib.SMTPRecipientsRefused, smtplib.SMTPSenderRefused, smtplib.SMTPDataError) as error:
                raise MailRefused("courriel_refuse") from error
        finally:
            server.close()

    return send


def deliver_mail(access: AccessStore, send: Callable[[Mail], None]) -> tuple[int, int]:
    """Vide la file ; rend (remis, non remis). Un refus est réessayé au passage suivant."""
    sent, failed, refused = 0, 0, []
    while (mail := access.reserve_mail()) is not None:
        try:
            send(mail)
        except MailRefused:
            refused.append(mail)
        except Exception:  # Issue inconnue : rester réservé, sans arrêter les autres envois.
            failed += 1
        else:
            access.settle_mail(mail, sent=True)
            sent += 1
    for mail in refused:
        access.settle_mail(mail, sent=False)
    return sent, failed + len(refused)


def _text(kind: str, turn: int, deadline, url: str) -> tuple[str, str]:
    if kind in _ORDER_REMINDERS:
        limit = deadline.astimezone(timezone.utc).strftime("%d/%m/%Y à %H h %M (UTC)")
        return (f"Nebula : vos ordres du tour {turn} sont attendus",
                f"Bonjour,\n\nVous n'avez pas encore déposé d'ordres pour le tour {turn}. "
                f"La clôture est le {limit}.\n\n{url}\n")
    return (f"Nebula : le rapport du tour {turn} est disponible",
            f"Bonjour,\n\nLe tour {turn} est résolu. Votre rapport vous attend :\n\n{url}\n")


def queue_notices(game: DurableGame, ledger: NoticeLedger, access: AccessStore, url: str) -> int:
    """Passe les avis préparés à la file des courriels, chacun une seule fois. Un rappel devenu inutile est omis."""
    app, _, _ = game._read()
    accounts = {player: account for account, player in app._members.items()}
    queued = 0
    for key in ledger.pending():
        if key.player not in accounts or key.turn not in app._turns or key.game != app._turns[key.turn].initial.game:
            continue
        token = (reserve_order_reminder(game, ledger, key) if key.kind in _ORDER_REMINDERS else ledger.reserve(key))
        if token is None:
            continue
        deadline = app._turns[key.turn].deadline
        subject, body = _text(key.kind, key.turn, deadline, url)
        queued += access.queue_mail(accounts[key.player], subject, body,
                                    expires=deadline if key.kind in _ORDER_REMINDERS else None)
        ledger.record(key, token, NoticeState.DELIVERED)  # Remis à la file, qui répond désormais de l'envoi.
    return queued
