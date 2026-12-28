"""Textes et file des avis, envoi SMTP et reprise sans doublon (NBL-D343). Aucun serveur réel."""

from datetime import timedelta
import smtplib
from unittest.mock import patch

from nebula.comptes import courier
from nebula.comptes.access import MAIL_LIFETIME, RETRY_DELAY, Mail
from nebula.comptes.courier import (
    MailRefused, MailServerDown, MailUndeliverable, SmtpSettings, compose, deliver_mail, queue_notices, smtp_sender,
)
from nebula.partie.durable import DurableGame
from nebula.partie.notices import (
    NoticeKey, NoticeLedger, NoticeState, reconcile_order_reminders, reconcile_publication_notices,
)
from nebula.partie.runner import Progress, run_due
from nebula.partie.turn_records import Mode
from tests.aides.parties import rapport
from tests.comptes.test_access import URL, AccessCase
from tests.partie.test_publication import MEMBERS, STATE, VIEW_C
from tests.partie.test_turns import A_ORDERS, H, TURN
from tests.regles.test_tour_de_colonisation import VIEW_A, VIEW_B
import unittest


MAIL = Mail(1, "alix@exemple.test", "Nebula : é", "Bonjour,\n\nà bientôt\n")
SETTINGS = SmtpSettings("smtp.exemple.test", 465, "jeu@exemple.test", "jeu", "secret-smtp")


def advance_turn(game, ledger):
    """Ce que fait le service à chaque passage : rappels avant l'échéance, puis clôture, résolution et avis."""
    if run_due(game, TURN, use_system_seed=True) is Progress.WAIT_DEADLINE:
        reconcile_order_reminders(game, ledger, TURN)
    reconcile_publication_notices(game, ledger)


class DeliveryTests(AccessCase):
    def queue(self, count):
        for n in range(count):
            self.store.queue_mail(self.account, f"sujet {n}", "corps\n")

    def test_remise(self):
        self.queue(3)
        seen = []
        self.assertEqual(deliver_mail(self.store, seen.append), 3)
        self.assertEqual([m.subject for m in seen], ["sujet 0", "sujet 1", "sujet 2"])
        self.assertEqual(deliver_mail(self.store, seen.append), 0)

    def test_refus_reessaye_et_issue_inconnue_jamais_refaite(self):
        self.queue(3)
        errors, seen = {"sujet 0": MailRefused(), "sujet 1": ConnectionResetError()}, []

        def send(mail):
            seen.append(mail.subject)
            if mail.subject in errors:
                raise errors[mail.subject]

        self.assertEqual(deliver_mail(self.store, send), 1)
        self.assertIsNone(self.store.reserve_mail())  # Le refus passager attend son délai.
        self.now += RETRY_DELAY
        errors.clear()
        self.assertEqual(deliver_mail(self.store, send), 1)
        self.assertEqual(seen, ["sujet 0", "sujet 1", "sujet 2", "sujet 0"])

    def test_destinataire_refuse_pour_de_bon(self):
        self.queue(1)

        def send(mail):
            raise MailUndeliverable()
        with self.assertLogs("nebula", "WARNING") as logs:
            self.assertEqual(deliver_mail(self.store, send), 0)
        self.assertNotIn("@", "".join(logs.output))
        self.now += RETRY_DELAY
        self.assertEqual(deliver_mail(self.store, send), 0)

    def test_un_vieux_courriel_ne_part_plus(self):
        self.queue(1)
        self.now += MAIL_LIFETIME
        self.assertIsNone(self.store.reserve_mail())

    def test_serveur_en_panne_arrete_la_passe_au_premier_essai(self):
        self.queue(3)
        tries = []

        def send(mail):
            tries.append(mail.subject)
            raise MailServerDown()
        with self.assertRaises(MailServerDown):
            deliver_mail(self.store, send)
        self.assertEqual(tries, ["sujet 0"])
        self.now += RETRY_DELAY
        self.assertEqual(deliver_mail(self.store, tries.append), 3)

    def test_compte_inconnu(self):
        self.assertFalse(self.store.queue_mail("compte-inconnu", "s", "c"))
        self.assertIsNone(self.store.reserve_mail())


class SmtpTests(unittest.TestCase):
    def send(self, settings=SETTINGS, **raising):
        """Envoie MAIL à travers un double de `smtplib` ; rend le serveur factice."""
        name = "SMTP_SSL" if settings.port == 465 else "SMTP"
        with patch.object(courier.smtplib, name) as factory:
            server = factory.return_value
            for method, error in raising.items():
                getattr(server, method).side_effect = error
            try:
                smtp_sender(settings)(MAIL)
            finally:
                self.server = server
        return server

    def test_tls_direct_et_starttls(self):
        server = self.send()
        server.starttls.assert_not_called()
        server.login.assert_called_once_with("jeu", "secret-smtp")
        server = self.send(SmtpSettings("smtp.exemple.test", 587, "jeu@exemple.test"))
        server.starttls.assert_called_once()
        server.login.assert_not_called()
        server.send_message.assert_called_once()

    def test_refus_certain_ou_issue_inconnue(self):
        for method, error, kind in (
                ("login", smtplib.SMTPAuthenticationError(535, b"non"), MailServerDown),
                ("send_message", smtplib.SMTPSenderRefused(550, b"non", "x"), MailServerDown),
                ("send_message", smtplib.SMTPRecipientsRefused({"x": (450, b"plus tard")}), MailRefused),
                ("send_message", smtplib.SMTPRecipientsRefused({"x": (550, b"inconnu")}), MailUndeliverable),
                ("send_message", smtplib.SMTPDataError(451, b"plus tard"), MailRefused),
                ("send_message", smtplib.SMTPDataError(554, b"non"), MailUndeliverable)):
            with self.subTest(error=error), self.assertRaises(MailRefused) as caught:
                self.send(**{method: error})
            self.assertIs(type(caught.exception), kind)
            self.server.close.assert_called_once()
        with self.assertRaises(MailRefused):
            self.send(SmtpSettings("h.test", 587, "jeu@exemple.test"), starttls=smtplib.SMTPNotSupportedError())
        with self.assertRaises(smtplib.SMTPServerDisconnected):
            self.send(send_message=smtplib.SMTPServerDisconnected())

    def test_message(self):
        message = compose(MAIL, SETTINGS.sender)
        self.assertEqual((message["To"], message["Subject"], message["From"]),
                         ("alix@exemple.test", "Nebula : é", "Nebula <jeu@exemple.test>"))
        self.assertEqual(message.get_content(), MAIL.body)

    def test_reglages(self):
        environ = {"NEBULA_SMTP_HOTE": "smtp.exemple.test", "NEBULA_SMTP_EXPEDITEUR": "jeu@exemple.test",
                   "NEBULA_SMTP_COMPTE": "jeu", "NEBULA_SMTP_SECRET": "secret-smtp"}
        self.assertEqual(SmtpSettings.from_environment(environ), SETTINGS)
        self.assertNotIn("secret-smtp", repr(SETTINGS))
        for change in ({"NEBULA_SMTP_HOTE": None}, {"NEBULA_SMTP_PORT": "x"}, {"NEBULA_SMTP_EXPEDITEUR": "x"}):
            wrong = {k: v for k, v in {**environ, **change}.items() if v is not None}
            with self.assertRaisesRegex(ValueError, "reglages_smtp_invalides"):
                SmtpSettings.from_environment(wrong)


class NoticeMailTests(AccessCase):
    def setUp(self):
        super().setUp()
        self.now = H - timedelta(hours=40)
        # Les trois joueurs, sous leurs comptes de connexion.
        self.accounts = {p: self.store.invite(f"{p.lower()}@exemple.test") for p in MEMBERS.values()}
        members = {account: player for player, account in self.accounts.items()}
        reports = tuple(rapport(v) for v in (VIEW_A, VIEW_B, VIEW_C))
        folder = self.path.parent
        self.game = DurableGame.create(folder / "jeu.sqlite3", members, reports, clock=lambda: self.now,
                                       mode=Mode.AUTOMATED, first_turn=(STATE, H))
        self.addCleanup(self.game.close_connection)
        self.ledger = NoticeLedger(folder / "avis.sqlite3")
        self.addCleanup(self.ledger.__exit__)

    def mails(self):
        found = []
        deliver_mail(self.store, found.append)
        return found

    def advance(self):
        advance_turn(self.game, self.ledger)
        return queue_notices(self.game, self.ledger, self.store, URL)

    def test_rappel_puis_rapport_une_seule_fois(self):
        self.game.submit(self.accounts["A"], TURN, A_ORDERS)
        self.assertEqual((self.advance(), self.advance()), (2, 0))
        mails = self.mails()
        self.assertEqual([m.address for m in mails], ["b@exemple.test", "c@exemple.test"])
        self.assertIn(f"vos ordres du tour {TURN} sont attendus", mails[0].subject)
        self.assertIn(URL, mails[0].body)
        self.now = H
        self.assertEqual((self.advance(), self.advance()), (3, 0))
        mails = self.mails()
        self.assertEqual({m.address for m in mails}, {"a@exemple.test", "b@exemple.test", "c@exemple.test"})
        self.assertTrue(all(f"rapport du tour {TURN}" in m.subject for m in mails))

    def test_rappel_inutile_ou_perime(self):
        advance_turn(self.game, self.ledger)
        self.game.submit(self.accounts["B"], TURN, ())
        self.assertEqual(queue_notices(self.game, self.ledger, self.store, URL), 2)  # B a déposé entre-temps.
        self.now = H
        self.assertEqual(self.mails(), [])  # Après la clôture, un rappel en retard ne part plus.

    def test_avis_d_une_autre_partie_ignore(self):
        other = NoticeKey("autre-partie", TURN, "A", "rapport_publie")
        self.ledger.enqueue((other,))
        self.assertEqual(queue_notices(self.game, self.ledger, self.store, URL), 0)
        self.assertIs(self.ledger.state(other), NoticeState.PENDING)


del AccessCase


if __name__ == "__main__":
    unittest.main()
