"""Courriels de Nebula : avis de tour mis en file, puis remise au serveur SMTP (NBL-D343).

Pendant la partie, un courriel ne dit jamais que « le rapport du tour N est là » ou « vos ordres sont attendus » : aucun
contenu de partie, aucun nom de joueur. Seul le courriel de fin porte le classement : pseudonymes, classes et points
(NBL-D419). Un message de l'arbitre part en entier (NBL-D501). Un envoi dont l'issue est inconnue n'est pas refait.
"""

from dataclasses import dataclass, field
from datetime import timedelta, timezone
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
import logging
import smtplib
import ssl
from typing import Callable, Mapping, Optional

from nebula.partie.durable import DurableGame
from nebula.partie.notices import (
    _ORDER_REMINDERS, EARLY_REMINDER, NoticeLedger, NoticeState, _due_order_reminder_keys, reserve_order_reminder,
)
from .access import AccessStore, Mail, canonical_address

_LOG = logging.getLogger("nebula")


class MailRefused(Exception):
    """Le serveur n'a certainement pas pris le courriel : un autre essai est sans risque de doublon."""


class MailUndeliverable(MailRefused):
    """Le serveur refuse définitivement ce courriel : un autre essai ne servirait à rien."""


class MailServerDown(MailRefused):
    """Serveur injoignable, ou compte d'envoi refusé : aucun courriel ne partirait."""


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
            raise MailServerDown("serveur_injoignable") from error
        try:
            try:
                if settings.port != 465:
                    server.starttls(context=context)
                if settings.user is not None:
                    server.login(settings.user, settings.password or "")
            except (OSError, smtplib.SMTPException) as error:
                raise MailServerDown("connexion_refusee") from error
            try:
                server.send_message(compose(mail, settings.sender))
            except smtplib.SMTPRecipientsRefused as error:
                final = any(code >= 500 for code, _ in error.recipients.values())
                raise (MailUndeliverable if final else MailRefused)("destinataire_refuse") from error
            except smtplib.SMTPSenderRefused as error:
                raise MailServerDown("expediteur_refuse") from error
            except smtplib.SMTPDataError as error:
                raise (MailUndeliverable if error.smtp_code >= 500 else MailRefused)("courriel_refuse") from error
        finally:
            server.close()

    return send


def deliver_mail(access: AccessStore, send: Callable[[Mail], None]) -> int:
    """Vide la file ; rend le nombre de courriels remis. Lève `MailServerDown` au premier signe que rien ne partirait.

    Un courriel à l'issue inconnue ou refusé pour de bon reste réservé, donc n'est pas refait. Un refus passager attend.
    Le journal ne porte ni adresse ni texte.
    """
    sent = 0
    while (mail := access.reserve_mail()) is not None:
        try:
            send(mail)
        except MailServerDown:
            access.settle_mail(mail, sent=False)
            raise
        except Exception as error:  # Un envoi raté n'arrête pas les autres.
            again = isinstance(error, MailRefused) and not isinstance(error, MailUndeliverable)
            if again:
                access.settle_mail(mail, sent=False)
            _LOG.warning("courriel %s non remis (%s), %s", mail.id, type(error).__name__,
                         "à réessayer" if again else "abandonné")
        else:
            access.settle_mail(mail, sent=True)
            sent += 1
    return sent


def _text(kind: str, turn: int, deadline, url: str, title: str, last: bool, standings=None, player: str = "") -> tuple[str, str]:
    if kind in _ORDER_REMINDERS:
        limit = deadline.astimezone(timezone.utc).strftime("%d/%m/%Y à %H h %M (UTC)")
        return (f"{title} : vos ordres du tour {turn} sont attendus",
                f"Bonjour,\n\nVous n'avez pas encore déposé d'ordres pour le tour {turn}. "
                f"La clôture est le {limit}.\n\n{url}\n")
    if last:
        if not standings:  # Fin sans classement publié : ne rien promettre de plus que le rapport.
            return (f"{title} : la partie est terminée",
                    f"Bonjour,\n\nLe tour {turn} était le dernier. Votre rapport final vous attend :\n\n{url}\n")
        first = [s for s in standings if s.position == 1]
        won = " et ".join(f"{s.player} ({s.role.capitalize()})" for s in first)
        mine = next((s for s in standings if s.player == player), None)
        own = "" if mine is None else (f"Vous terminez {mine.position}{'er' if mine.position == 1 else 'e'}"
                                       f"{' ex æquo' if mine.tied else ''} sur {len(standings)}, avec {mine.total} points.\n\n")
        table = "\n".join(f"{s.position:>2}. {s.player} ({s.role.capitalize()}) : {s.total} points" for s in standings)
        return (f"{title} : la partie est terminée",
                f"Bonjour,\n\nLe tour {turn} était le dernier : la partie est terminée.\n\n{own}"
                f"{'Vainqueurs ex æquo' if len(first) > 1 else 'Vainqueur'} : {won}.\n\nClassement final :\n{table}\n\n"
                f"Le classement, votre carte et vos comptes rendus de chaque tour restent consultables :\n\n{url}\n")
    return (f"{title} : le rapport du tour {turn} est disponible",
            f"Bonjour,\n\nLe tour {turn} est résolu. Votre rapport vous attend :\n\n{url}\n")


def queue_notices(game: DurableGame, ledger: NoticeLedger, access: AccessStore, url: str, *,
                  title: str = "Nebula", early: timedelta = EARLY_REMINDER) -> int:
    """Passe les avis préparés à la file des courriels, chacun une seule fois. Un rappel devenu inutile est omis.

    `title` commence l'objet : il nomme la partie quand le site en porte plusieurs.
    """
    app, _, _ = game._state()
    accounts = {player: account for account, player in app._members.items()}
    queued = 0
    for key in ledger.pending():
        if key.player not in accounts or key.turn not in app._turns or key.game != app._turns[key.turn].initial.game:
            continue
        if key.kind in _ORDER_REMINDERS and key not in _due_order_reminder_keys(app, key.turn, early):
            continue  # Ordres déposés ou créneau passé : ne pas relire la partie pour chaque rappel devenu inutile.
        token = (reserve_order_reminder(game, ledger, key, early) if key.kind in _ORDER_REMINDERS else ledger.reserve(key))
        if token is None:
            continue
        deadline, state = app._turns[key.turn].deadline, app._turns[key.turn].initial
        last = state.turn == state.final_turn
        subject, body = _text(key.kind, key.turn, deadline, url, title, last,
                              app._publication.standings() if last and key.kind not in _ORDER_REMINDERS else None, key.player)
        queued += access.queue_mail(accounts[key.player], subject, body,
                                    expires=deadline if key.kind in _ORDER_REMINDERS else None)
        ledger.record(key, token, NoticeState.DELIVERED)  # Remis à la file, qui répond désormais de l'envoi.
    return queued
