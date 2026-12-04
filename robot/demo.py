"""Le robot qui passe les ordres, chez Alpaca : sur le compte DÉMO (argent fictif, pour
s'exercer) ou, plus tard, sur le compte RÉEL (votre argent).

Il réutilise les règles du pack :
  - la taille de position vient de trader-budget (size_trade) : le moins grand des plafonds
    perte max par trade, taille max de position et argent disponible après la réserve ;
  - l'ordre est un « bracket » (achat au marché + stop + objectif posés chez Alpaca), au
    format décrit par trader-broker ;
  - plus de nouvel achat quand la perte du jour atteint max_daily_loss_usd, ni au-delà de
    max_orders_per_day achats ;
  - tout est vendu à l'heure de fin (15:55 New York), puis un bilan est envoyé.

Compte réel : des plafonds plus bas par défaut, et chaque achat attend votre « oui » tapé
dans le terminal (confirm_each_order). Sans réponse à temps, pas d'achat.
"""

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
    "max_orders_per_day": 3,
    "min_reward_risk": 1.0,
}
LIVE_DEFAULTS = {
    "enabled": False,               # mis à true par robot.py live-setup, après vos confirmations
    "budget": 1000,                 # dollars RÉELS que le robot s'autorise à utiliser
    "cash_buffer_pct": 10,
    "max_position_pct": 50,
    "max_loss_per_trade_usd": 20,
    "max_daily_loss_usd": 60,
    "max_orders_per_day": 2,
    "min_reward_risk": 1.0,
    "confirm_each_order": True,     # chaque achat attend votre « oui » dans le terminal
    "confirm_timeout_s": 120,
}

BOUND = {"max loss": "votre perte max par trade", "position cap": "votre taille max de position",
         "max order": "votre ordre max", "cash": "l'argent disponible après la réserve"}


def money(x):
    return ("%.2f" % float(x)).replace(".", ",") + " $"


class Demo(object):
    """confirm(texte, délai) -> True/False : demande le « oui » (compte réel). None = pas de question."""

    def __init__(self, cfg, account, confirm=None):
        self.live = bool(getattr(account, "IS_LIVE", False))
        self.rules = dict(LIVE_DEFAULTS if self.live else DEMO_DEFAULTS)
        self.rules.update(cfg.get("live" if self.live else "demo") or {})
        self.paper = account
        self.confirm = confirm
        self.label = "Compte RÉEL" if self.live else "Compte démo"

    def check(self):
        """Lit le compte. Renvoie une phrase à afficher, ou lève AlpacaError."""
        acct = self.paper.account()
        if self.live and str(acct.get("status", "ACTIVE")).upper() != "ACTIVE":
            raise alpaca.AlpacaError("le compte réel n'est pas actif chez Alpaca (statut %s)" % acct.get("status"))
        return "%s Alpaca connecté : %s de valeur, %s disponibles." % (
            self.label, money(acct.get("equity") or 0), money(acct.get("cash") or 0))

    def day_loss(self, acct):
        try:
            return float(acct.get("last_equity") or 0) - float(acct.get("equity") or 0)
        except (TypeError, ValueError):
            return 0.0

    def on_entry(self, sym, st, day, last_price, state=None):
        """Passe l'achat. Met à jour st. Renvoie la phrase pour la notification."""
        L = self.label
        try:
            done = sum(1 for x in (state or {}).get("symbols", {}).values() if x.get("order_id"))
            if done >= int(self.rules["max_orders_per_day"]):
                st["order_error"] = "limite d'achats du jour"
                return "%s : PAS d'achat, déjà %d achat(s) aujourd'hui (votre limite)." % (L, done)
            acct = self.paper.account()
            loss = self.day_loss(acct)
            if loss >= float(self.rules["max_daily_loss_usd"]):
                st["order_error"] = "limite de perte du jour"
                return "%s : PAS d'achat, la perte du jour (%s) atteint votre limite de %s." % (
                    L, money(loss), money(self.rules["max_daily_loss_usd"]))
            plan = {"symbol": sym, "side": "buy", "entry": st["entry"], "stop": st["stop"], "target": st["target"],
                    "date": day.isoformat(), "setup": "orb", "entry_time": st.get("trigger_time", "")}
            cash = float(acct.get("cash") or 0)
            s = size.size_trade(plan, self.rules, budget=min(float(self.rules["budget"]), cash),
                                price=last_price, today=day.isoformat())
            if s["refusal"] or s["qty"] <= 0:
                st["order_error"] = s["refusal"] or "0 action"
                return "%s : PAS d'achat (%s)." % (L, st["order_error"])
            if self.live and self.rules.get("confirm_each_order", True):
                question = ("\n*** ARGENT RÉEL ***\nAcheter %d actions %s au marché (environ %s) ?\n"
                            "Stop %s, objectif %s, perte max au stop %s.\nTapez oui puis Entrée (%d secondes) : " % (
                                s["qty"], sym, money(s["cost"]), money(s["stop"]), money(s["target"]),
                                money(s["max_loss"]), int(self.rules.get("confirm_timeout_s") or 120)))
                if not (self.confirm and self.confirm(question, int(self.rules.get("confirm_timeout_s") or 120))):
                    st["order_error"] = "pas de oui"
                    return "%s : PAS d'achat, vous n'avez pas confirmé dans le terminal." % L
            cid = "robot-%s-%s" % (day.isoformat(), sym)
            order = self.paper.bracket_buy(sym, s["qty"], s["stop"], s["target"], cid)
            st.update(order_id=order.get("id"), qty=int(s["qty"]), max_loss=s["max_loss"])
            return ("%s : achat au marché de %d actions envoyé à Alpaca, avec le stop à %s et l'objectif "
                    "à %s posés chez Alpaca. Perte max au stop : %s (limité par %s)." % (
                        L, s["qty"], money(s["stop"]), money(s["target"]), money(s["max_loss"]),
                        BOUND.get(s["bound_by"], s["bound_by"])))
        except (alpaca.AlpacaError, size.SizeError) as e:
            st["order_error"] = str(e)
            return "%s : ordre NON passé (%s)." % (L, e)

    def on_exit(self, sym, st):
        """Le robot voit le stop ou l'objectif touché : chez Alpaca, le bracket vend tout seul."""
        if not st.get("order_id"):
            return None
        return "%s : le %s posé chez Alpaca vend automatiquement les %d actions." % (
            self.label, "stop" if st.get("exit") == "stop" else "l'objectif", st.get("qty", 0))

    def flatten(self, sym, st):
        if not st.get("order_id"):
            return None
        try:
            r = self.paper.close(sym)
        except alpaca.AlpacaError as e:
            return "%s : vente de fin de journée NON passée (%s). VENDEZ À LA MAIN sur Alpaca." % (self.label, e)
        st["flattened"] = True
        return ("%s : position vendue au marché, ordres restants annulés." % self.label if r is not None
                else "%s : plus de position sur %s, rien à vendre." % (self.label, sym))

    def summary(self, state):
        """Le bilan du jour."""
        traded = [(s, st) for s, st in sorted(state["symbols"].items()) if st.get("order_id")]
        lines = []
        for sym, st in traded:
            lines.append("- %s : %d actions, entrée selon la règle %s, %s" % (
                sym, st.get("qty", 0), money(st["entry"]),
                "sortie : %s" % st["exit"] if st.get("exit") else "pas de sortie vue"))
        try:
            acct = self.paper.account()
            eq, last = float(acct.get("equity") or 0), float(acct.get("last_equity") or 0)
            head = "Valeur du %s : %s (%s%s depuis hier)." % (self.label.lower(),
                                                             money(eq), "+" if eq >= last else "-",
                                                             money(abs(eq - last)))
        except alpaca.AlpacaError as e:
            head = "%s illisible : %s" % (self.label, e)
        if not traded:
            lines.append("Aucun achat aujourd'hui.")
        tail = ("\nArgent RÉEL. Vérifiez vos positions dans l'application Alpaca." if self.live else
                "\nC'est de l'argent fictif : un entraînement, pas une promesse de résultats réels.")
        return head + "\n" + "\n".join(lines) + tail
