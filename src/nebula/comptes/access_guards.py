"""Ce qui freine un robot à la connexion : une question simple et un nombre limité de demandes (NBL-D418)."""

from collections import deque
from hmac import compare_digest, digest
from ipaddress import ip_address, ip_network
from re import fullmatch
from secrets import randbelow, token_bytes, token_urlsafe
from threading import Lock

QUESTION_LIFETIME = 1800  # Secondes pendant lesquelles un formulaire affiché peut être envoyé.
# Demandes par visiteur, toutes adresses confondues : (période en secondes, nombre). Un foyer ou un bureau partage une
# adresse.
REQUESTS_PER_VISITOR = ((600, 8), (86400, 30))
# Essais de mot de passe : par visiteur, puis par adresse de courriel, connue ou non. Un essai juste ne compte pas.
TRIES_PER_VISITOR = ((600, 30), (86400, 300))
TRIES_PER_ADDRESS = ((900, 10), (86400, 50))
VISITORS = 20000  # Visiteurs suivis à la fois, pour borner la mémoire sous une attaque.
_NUMBERS = ("zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf")


def visitor(environ) -> str:
    """Adresse du visiteur, vue par le serveur frontal ; un réseau IPv6 /64 compte pour un seul visiteur.

    Le service n'écoute que le serveur frontal : la dernière adresse de `X-Forwarded-For` est celle qu'il a lui-même
    vue, les précédentes viennent du visiteur et ne comptent pas.
    """
    seen = environ.get("HTTP_X_FORWARDED_FOR", "").rpartition(",")[2].strip() or environ.get("REMOTE_ADDR", "")
    try:
        address = ip_address(seen)
    except ValueError:
        return "inconnu"
    address = getattr(address, "ipv4_mapped", None) or address  # `::ffff:192.0.2.1` est le visiteur 192.0.2.1.
    return str(ip_network((address, 64), strict=False).network_address) if address.version == 6 else str(address)


class Limiter:
    """Compte des demandes de chacun. En mémoire : un redémarrage les oublie."""

    def __init__(self, now, limits):
        self._now, self._limits, self._lock, self._requests = now, limits, Lock(), {}

    def allowed(self, who: str) -> bool:
        """Compte cette demande, sauf si le visiteur en a déjà trop fait."""
        now, longest = self._now(), max(span for span, _ in self._limits)
        with self._lock:
            while self._requests and next(iter(self._requests.values()))[-1] <= now - longest:
                del self._requests[next(iter(self._requests))]  # Rangé du plus ancien au plus récent.
            if who not in self._requests and len(self._requests) >= VISITORS:
                # Mémoire bornée : on oublie le plus ancien visiteur, sans jamais refuser un nouveau venu.
                del self._requests[next(iter(self._requests))]
            times = self._requests.pop(who, None) or deque()
            self._requests[who] = times  # Remis en fin : le dictionnaire reste rangé du plus ancien au plus récent.
            while times and times[0] <= now - longest:
                times.popleft()
            if any(sum(moment > now - span for moment in times) >= limit for span, limit in self._limits):
                return False
            times.append(now)
            return True

    def give_back(self, who: str) -> None:
        """Retire la dernière demande comptée."""
        with self._lock:
            times = self._requests.get(who)
            if times:
                times.pop()
                if not times:
                    del self._requests[who]

    def forget(self, who: str) -> None:
        with self._lock:
            self._requests.pop(who, None)


class Gate:
    """Question posée avec le formulaire. En mémoire : un redémarrage l'oublie."""

    def __init__(self, now):
        self._now, self._secret, self._lock = now, token_bytes(32), Lock()
        self._used = {}

    def _sign(self, issued: str, nonce: str, answer: str) -> str:
        return digest(self._secret, f"nebula/question/1/{issued}/{nonce}/{answer}".encode("utf-8"), "sha256").hex()

    def question(self) -> tuple[str, str]:
        """(question, jeton). Le jeton ne contient pas la réponse : il la signe."""
        a, b = 1 + randbelow(9), 1 + randbelow(9)
        issued, nonce = str(int(self._now())), token_urlsafe(9)
        token = f"{issued}.{nonce}.{self._sign(issued, nonce, str(a + b))}"
        return f"Combien font {_NUMBERS[a]} plus {_NUMBERS[b]} ?", token

    def answered(self, token: str, answer: str) -> bool:
        """La réponse est juste, le formulaire récent et son jeton jamais employé. Un essai, juste ou non, l'use."""
        issued, _, rest = token.partition(".")
        nonce, _, mark = rest.partition(".")
        answer, now = answer.strip(), self._now()
        if not fullmatch(r"[0-9]{1,12}", issued) or not 0 <= now - int(issued) <= QUESTION_LIFETIME:
            return False
        mark = mark.encode("utf-8")
        # Le jeton vient d'ici s'il signe une des sommes possibles : seul un tel jeton est retenu comme usé.
        fits = [value for value in range(2, 19)
                if compare_digest(mark, self._sign(issued, nonce, str(value)).encode("ascii"))]
        if not fits:
            return False
        with self._lock:
            for old in [key for key, limit in self._used.items() if limit < now]:
                del self._used[old]
            if nonce in self._used:
                return False
            self._used[nonce] = int(issued) + QUESTION_LIFETIME
        return bool(fullmatch(r"[0-9]{1,3}", answer)) and int(answer) == fits[0]
