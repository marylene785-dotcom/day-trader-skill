"""Un client minimal pour l'API d'Alpaca. Bibliothèque standard seulement.

Deux comptes, bien séparés :
  - Paper : le compte DÉMO (paper-api.alpaca.markets), argent fictif ;
  - Live  : le compte RÉEL (api.alpaca.markets), votre argent. Seul `robot.py run --live`
            s'en sert, après `robot.py live-setup`.

Chaque compte a ses propres clés, qui ne se mélangent jamais :
  - démo : variables ALPACA_API_KEY / ALPACA_SECRET_KEY (les noms du serveur MCP officiel
           d'Alpaca) ou trader/alpaca_keys.json, écrit par `robot.py demo-setup` ;
  - réel : variables ALPACA_LIVE_API_KEY / ALPACA_LIVE_SECRET_KEY ou
           trader/alpaca_live_keys.json, écrit par `robot.py live-setup`.
Elles restent sur votre ordinateur, jamais dans le dépôt ni dans une conversation.
"""

import json
import os
import urllib.error
import urllib.parse
import urllib.request

PAPER = "https://paper-api.alpaca.markets"
LIVE = "https://api.alpaca.markets"
KEYS = "trader/alpaca_keys.json"
LIVE_KEYS = "trader/alpaca_live_keys.json"


class AlpacaError(Exception):
    def __init__(self, msg, code=None):
        Exception.__init__(self, msg)
        self.code = code


def load_keys(path=None, env=None, live=False):
    env = os.environ if env is None else env
    path = path or (LIVE_KEYS if live else KEYS)
    prefix = "ALPACA_LIVE_" if live else "ALPACA_"
    key, secret = env.get(prefix + "API_KEY"), env.get(prefix + "SECRET_KEY")
    if key and secret:
        return key, secret
    try:
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
        if doc.get("key") and doc.get("secret"):
            return doc["key"], doc["secret"]
    except FileNotFoundError:
        pass
    except (OSError, ValueError) as e:
        raise AlpacaError("impossible de lire %s : %s" % (path, e))
    raise AlpacaError("pas de clés Alpaca %s : lancez %s robot/robot.py %s" % (
        ("du compte réel", "python" if os.name == "nt" else "python3", "live-setup") if live
        else ("du compte démo", "python" if os.name == "nt" else "python3", "demo-setup")))


def save_keys(key, secret, path=KEYS, live=False):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump({"key": key.strip(), "secret": secret.strip(), "account": "live" if live else "paper"}, fh, indent=2)
        fh.write("\n")


class Account(object):
    """Un compte Alpaca. `opener` sert aux tests."""
    BASE = None
    IS_LIVE = False

    def __init__(self, key, secret, opener=None):
        self.key, self.secret = key, secret
        self.opener = opener or urllib.request.urlopen

    def _call(self, method, path, body=None, query=None):
        url = self.BASE + path
        if query:
            url += "?" + urllib.parse.urlencode(query)
        if not url.startswith(self.BASE + "/"):
            raise AlpacaError("adresse refusée")
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            "APCA-API-KEY-ID": self.key, "APCA-API-SECRET-KEY": self.secret,
            "Content-Type": "application/json", "Accept": "application/json"})
        try:
            with self.opener(req, timeout=20) as r:
                text = r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            try:
                msg = json.loads(e.read().decode("utf-8")).get("message")
            except Exception:
                msg = None
            if e.code == 401:
                raise AlpacaError("Alpaca refuse les clés (401) : vérifiez que ce sont des clés du compte %s"
                                  % ("RÉEL (Live Trading)" if self.IS_LIVE else "démo (Paper Trading)"), 401)
            raise AlpacaError("Alpaca a répondu %d : %s" % (e.code, msg or e.reason), e.code)
        except (urllib.error.URLError, OSError) as e:
            raise AlpacaError("Alpaca injoignable : %s" % e)
        return json.loads(text) if text.strip() else None

    def account(self):
        return self._call("GET", "/v2/account")

    def position(self, sym):
        try:
            return self._call("GET", "/v2/positions/" + urllib.parse.quote(sym))
        except AlpacaError as e:
            if e.code == 404:
                return None
            raise

    def get_order(self, order_id):
        """Un ordre, avec ses ordres liés (le stop et l'objectif d'un bracket) dans "legs"."""
        return self._call("GET", "/v2/orders/" + urllib.parse.quote(order_id), query={"nested": "true"})

    def open_orders(self, sym):
        return self._call("GET", "/v2/orders", query={"status": "open", "symbols": sym, "nested": "true"}) or []

    def bracket_buy(self, sym, qty, stop, target, client_id):
        body = {"symbol": sym, "qty": str(int(qty)), "side": "buy", "type": "market", "time_in_force": "day",
                "order_class": "bracket", "take_profit": {"limit_price": "%.2f" % target},
                "stop_loss": {"stop_price": "%.2f" % stop}, "client_order_id": client_id}
        return self._call("POST", "/v2/orders", body)

    def close(self, sym):
        """Annule les ordres ouverts du symbole (le stop et l'objectif du bracket), puis vend la position."""
        for o in self.open_orders(sym):
            self._call("DELETE", "/v2/orders/" + o["id"])
        if self.position(sym) is None:
            return None
        return self._call("DELETE", "/v2/positions/" + urllib.parse.quote(sym))


class Paper(Account):
    """Le compte DÉMO : argent fictif."""
    BASE = PAPER
    IS_LIVE = False


class Live(Account):
    """Le compte RÉEL : votre argent."""
    BASE = LIVE
    IS_LIVE = True
