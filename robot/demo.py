"""Le mode démo du robot : quand une règle donne un signal, il passe l'ordre lui-même sur un
compte DÉMO Alpaca (argent fictif), pour s'exercer sans risque.

Il réutilise les règles du pack :
  - la taille de position vient de trader-budget (size_trade) : le moins grand des plafonds
    perte max par trade, taille max de position et argent disponible après la réserve ;
  - l'ordre est un « bracket » (achat au marché + stop + objectif posés chez Alpaca), au
    format décrit par trader-broker ;
  - plus de nouvel achat quand la perte du jour atteint max_daily_loss_usd ;
  - tout est vendu à l'heure de fin (15:55 New York), puis un bilan est envoyé.

Seul le compte démo est joignable (voir alpaca.py).
"""

import datetime
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


size = _load(os.path.join(ROOT, "trader-budget", "size.py"), "robot_size")
alpaca = _load(os.path.join(HERE, "alpaca.py"), "robot_alpaca")

DEMO_DEFAULTS = {
    "budget": 5000,                 # dollars fictifs que le robot s'autorise à utiliser
    "cash_buffer_pct": 10,
    "max_position_pct": 75,
    "max_loss_per_trade_usd": 50,   # perte max si le stop est touché
    "max_daily_loss_usd": 150,      # au-delà, plus de nouvel achat ce jour-là
    "min_reward_risk": 1.0,
}


BOUND = {"max loss": "votre perte max par trade", "position cap": "votre taille max de position",
         "max order": "votre ordre max", "cash": "l'argent disponible après la réserve"}


def money(x):
    return ("%.2f" % float(x)).replace(".", ",") + " $"


class Demo(object):
    def __init__(self, cfg, paper):
        self.rules = dict(DEMO_DEFAULTS)
        self.rules.update(cfg.get("demo") or {})
        self.paper = paper

    def check(self):
        """Lit le compte démo. Renvoie une phrase à afficher, ou lève AlpacaError."""
        acct = self.paper.account()
        return "Compte démo Alpaca connecté : %s de valeur, %s disponibles." % (
            money(acct.get("equity") or 0), money(acct.get("cash") or 0))

    def day_loss(self, acct):
        try:
            return float(acct.get("last_equity") or 0) - float(acct.get("equity") or 0)
        except (TypeError, ValueError):
            return 0.0

    def on_entry(self, sym, st, day, last_price):
        """Passe l'achat. Met à jour st. Renvoie la phrase pour la notification."""
        try:
            acct = self.paper.account()
            loss = self.day_loss(acct)
            if loss >= float(self.rules["max_daily_loss_usd"]):
                st["order_error"] = "limite de perte du jour"
                return "Compte démo : PAS d'achat, la perte du jour (%s) atteint votre limite de %s." % (
                    money(loss), money(self.rules["max_daily_loss_usd"]))
            plan = {"symbol": sym, "side": "buy", "entry": st["entry"], "stop": st["stop"], "target": st["target"],
                    "date": day.isoformat(), "setup": "orb", "entry_time": st.get("trigger_time", "")}
            cash = float(acct.get("cash") or 0)
            s = size.size_trade(plan, self.rules, budget=min(float(self.rules["budget"]), cash),
                                price=last_price, today=day.isoformat())
            if s["refusal"] or s["qty"] <= 0:
                st["order_error"] = s["refusal"] or "0 action"
                return "Compte démo : PAS d'achat (%s)." % st["order_error"]
            cid = "robot-%s-%s" % (day.isoformat(), sym)
            order = self.paper.bracket_buy(sym, s["qty"], s["stop"], s["target"], cid)
            st.update(order_id=order.get("id"), qty=int(s["qty"]), max_loss=s["max_loss"])
            return ("Compte démo : achat au marché de %d actions envoyé à Alpaca, avec le stop à %s et l'objectif "
                    "à %s posés chez Alpaca. Perte max au stop : %s (limité par %s)." % (
                        s["qty"], money(s["stop"]), money(s["target"]), money(s["max_loss"]), BOUND.get(s["bound_by"], s["bound_by"])))
        except (alpaca.AlpacaError, size.SizeError) as e:
            st["order_error"] = str(e)
            return "Compte démo : ordre NON passé (%s)." % e

    def on_exit(self, sym, st):
        """Le robot voit le stop ou l'objectif touché : chez Alpaca, le bracket vend tout seul."""
        if not st.get("order_id"):
            return None
        return "Compte démo : le %s posé chez Alpaca vend automatiquement les %d actions." % (
            "stop" if st.get("exit") == "stop" else "l'objectif", st.get("qty", 0))

    def flatten(self, sym, st):
        if not st.get("order_id"):
            return None
        try:
            r = self.paper.close(sym)
        except alpaca.AlpacaError as e:
            return "Compte démo : vente de fin de journée NON passée (%s). Vendez à la main sur Alpaca." % e
        st["flattened"] = True
        return ("Compte démo : position vendue au marché, ordres restants annulés." if r is not None
                else "Compte démo : plus de position sur %s, rien à vendre." % sym)

    def summary(self, state):
        """Le bilan du jour sur le compte démo."""
        traded = [(s, st) for s, st in sorted(state["symbols"].items()) if st.get("order_id")]
        lines = []
        for sym, st in traded:
            lines.append("- %s : %d actions, entrée selon la règle %s, %s" % (
                sym, st.get("qty", 0), money(st["entry"]),
                "sortie : %s" % st["exit"] if st.get("exit") else "pas de sortie vue"))
        try:
            acct = self.paper.account()
            eq, last = float(acct.get("equity") or 0), float(acct.get("last_equity") or 0)
            head = "Valeur du compte démo : %s (%s%s depuis hier)." % (money(eq), "+" if eq >= last else "-",
                                                                     money(abs(eq - last)))
        except alpaca.AlpacaError as e:
            head = "Compte démo illisible : %s" % e
        if not traded:
            lines.append("Aucun achat aujourd'hui.")
        return head + "\n" + "\n".join(lines) + ("\nC'est de l'argent fictif : un entraînement, pas une promesse "
                                                 "de résultats réels.")
