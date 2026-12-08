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
import time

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


def signed(x):
    return ("+" if float(x) >= 0 else "-") + money(abs(float(x)))


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


DEAD = ("canceled", "expired", "rejected", "done_for_day", "suspended")


def refusal_fr(s, rules):
    """La raison du refus de trader-budget, en français."""
    if s["qty"] > 0 and s.get("reward_risk") is not None and _num(rules.get("min_reward_risk")) \
            and s["reward_risk"] < float(rules["min_reward_risk"]):
        return ("le prix est déjà monté à %s : le gain possible jusqu'à l'objectif (%s) n'est plus que %.2f fois "
                "la perte possible jusqu'au stop (%s), sous votre minimum de %s" % (
                    money(s["entry"]), money(s["target"]), s["reward_risk"], money(s["stop"]),
                    rules["min_reward_risk"]))
    if s["qty"] <= 0 and s.get("bound_by") == "max loss":
        return "une seule action risque déjà plus que votre perte max de %s par achat" % money(
            rules.get("max_loss_per_trade_usd", 0))
    if s["qty"] <= 0:
        return "une seule action coûte plus que votre limite (%s)" % BOUND.get(s.get("bound_by"), s.get("bound_by"))
    return s["refusal"] or "0 action"


class Demo(object):
    """confirm(texte, délai) -> True/False : demande le « oui » (compte réel). None = pas de question."""

    def __init__(self, cfg, account, confirm=None, sleep=None):
        self.live = bool(getattr(account, "IS_LIVE", False))
        self.rules = dict(LIVE_DEFAULTS if self.live else DEMO_DEFAULTS)
        self.rules.update(cfg.get("live" if self.live else "demo") or {})
        self.paper = account
        self.confirm = confirm
        self.label = "Compte RÉEL" if self.live else "Compte démo"
        self.sleep = sleep or time.sleep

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
                st["order_error"] = refusal_fr(s, self.rules)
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
            text = ("%s : achat au marché de %d actions envoyé à Alpaca, avec le stop à %s et l'objectif "
                    "à %s posés chez Alpaca. Perte max au stop : %s (limité par %s)." % (
                        L, s["qty"], money(s["stop"]), money(s["target"]), money(s["max_loss"]),
                        BOUND.get(s["bound_by"], s["bound_by"])))
            self.sleep(2)                      # un ordre au marché s'exécute en une ou deux secondes
            try:
                if self._apply_entry(st, self.paper.get_order(st["order_id"])):
                    st["entry_reported"] = True
                    text += "\nExécuté : %d actions à %s (coût %s)." % (
                        st["entry_qty"], money(st["entry_fill"]), money(st["entry_qty"] * st["entry_fill"]))
                else:
                    text += "\nPas encore exécuté : je vous préviens dès que c'est fait."
            except alpaca.AlpacaError:
                pass
            return text
        except (alpaca.AlpacaError, size.SizeError) as e:
            st["order_error"] = str(e)
            return "%s : ordre NON passé (%s)." % (L, e)

    def on_exit(self, sym, st):
        """Le robot voit le stop ou l'objectif touché : chez Alpaca, le bracket vend tout seul."""
        if not st.get("order_id"):
            return None
        return "%s : le %s posé chez Alpaca vend automatiquement les %d actions." % (
            self.label, "stop" if st.get("exit") == "stop" else "l'objectif", st.get("qty", 0))

    def flatten(self, sym, st, state=None):
        if not st.get("order_id") or st.get("exit_reported"):
            return None
        try:                                   # le stop ou l'objectif a peut-être déjà vendu chez Alpaca
            o = self.paper.get_order(st["order_id"])
            if st.get("entry_fill") is None:
                self._apply_entry(st, o)
            leg = next((x for x in o.get("legs") or [] if x.get("status") == "filled"), None)
            if leg and st.get("entry_fill") is not None:
                st["flattened"] = True
                return self._exit(sym, st, "objectif" if leg.get("type") == "limit" else "stop", leg, state)[1]
        except alpaca.AlpacaError:
            pass
        try:
            r = self.paper.close(sym)
        except alpaca.AlpacaError as e:
            return "%s : vente de fin de journée NON passée (%s). VENDEZ À LA MAIN sur Alpaca." % (self.label, e)
        st["flattened"] = True
        if r is None:
            return "%s : plus de position sur %s, rien à vendre." % (self.label, sym)
        st["exit_order_id"] = r.get("id")
        self.sleep(2)
        try:
            o = self.paper.get_order(st["exit_order_id"]) if st.get("exit_order_id") else None
        except alpaca.AlpacaError:
            o = None
        if o and st.get("entry_fill") is not None and _num(o.get("filled_avg_price")) and _num(o.get("filled_qty")):
            return self._exit(sym, st, "fin de journée", o, state)[1]
        return "%s : position vendue au marché, ordres restants annulés. Le prix suit dès qu'Alpaca confirme." % self.label

    # ------------------------------------------------ les vrais prix, lus chez Alpaca

    def _apply_entry(self, st, o):
        qty, price = _num(o.get("filled_qty")), _num(o.get("filled_avg_price"))
        if qty and price:
            st.update(entry_fill=price, entry_qty=int(qty))
            return True
        return False

    def day_result(self, state):
        return sum(x.get("pnl", 0.0) for x in (state or {}).get("symbols", {}).values())

    def _exit(self, sym, st, kind, o, state):
        price = _num(o.get("filled_avg_price"))
        qty = int(_num(o.get("filled_qty")) or st.get("entry_qty") or 0)
        pnl = round((price - st["entry_fill"]) * qty, 2)
        pct = 100.0 * (price / st["entry_fill"] - 1)
        st.update(exit_fill=price, exit_kind=kind, pnl=pnl, exit_reported=True)
        msg = ("%s : %d actions vendues à %s (achetées à %s), %s.\nRésultat : %s (%s %%).\n"
               "Résultat du jour : %s." % (
                   self.label, qty, money(price), money(st["entry_fill"]),
                   {"stop": "le stop a été touché", "objectif": "l'objectif a été atteint",
                    "fin de journée": "vente de fin de journée"}[kind],
                   signed(pnl), ("%+.2f" % pct).replace(".", ","), signed(self.day_result(state))))
        title = "%s %s (%s) : %s" % ("GAIN" if pnl > 0 else "PERTE" if pnl < 0 else "VENTE", sym, kind, signed(pnl))
        return (title, msg, 4, ["moneybag"] if pnl > 0 else ["small_red_triangle_down"] if pnl < 0 else ["white_circle"])

    def poll(self, state):
        """Demande à Alpaca ce qui a vraiment été exécuté. Renvoie les notifications à envoyer."""
        out = []
        for sym, st in sorted(state["symbols"].items()):
            if not st.get("order_id") or st.get("exit_reported") or st.get("order_dead"):
                continue
            try:
                o = self.paper.get_order(st["order_id"])
                if st.get("entry_fill") is None:
                    if not self._apply_entry(st, o):
                        if str(o.get("status")) in DEAD:
                            st["order_dead"] = o.get("status")
                            out.append(("ACHAT NON EXÉCUTÉ %s" % sym, "%s : l'achat de %s n'a pas été exécuté "
                                        "(statut Alpaca : %s)." % (self.label, sym, o.get("status")), 4, ["x"]))
                        continue
                if not st.get("entry_reported"):
                    st["entry_reported"] = True
                    out.append(("ACHAT EXÉCUTÉ %s" % sym, "%s : %d actions %s achetées à %s (coût %s)." % (
                        self.label, st["entry_qty"], sym, money(st["entry_fill"]),
                        money(st["entry_qty"] * st["entry_fill"])), 3, ["shopping_cart"]))
                leg = next((x for x in o.get("legs") or [] if x.get("status") == "filled"), None)
                if leg:
                    out.append(self._exit(sym, st, "objectif" if leg.get("type") == "limit" else "stop", leg, state))
                elif st.get("exit_order_id"):
                    e = self.paper.get_order(st["exit_order_id"])
                    if _num(e.get("filled_avg_price")) and _num(e.get("filled_qty")):
                        out.append(self._exit(sym, st, "fin de journée", e, state))
            except alpaca.AlpacaError as e:
                print("%s : Alpaca n'a pas répondu (%s)" % (sym, e))
        return out

    def summary(self, state, journal_path=None):
        """Le bilan complet du jour, plus l'historique depuis le premier jour (journal_path)."""
        syms = state.get("symbols", {})
        traded = [(s, st) for s, st in sorted(syms.items()) if st.get("order_id")]
        out = ["Bilan du %s" % state.get("date", "")]

        # 1. le compte
        eq = None
        try:
            acct = self.paper.account()
            eq, last = float(acct.get("equity") or 0), float(acct.get("last_equity") or 0)
            out.append("Valeur du %s : %s (%s depuis hier)." % (self.label.lower(), money(eq), signed(eq - last)))
        except alpaca.AlpacaError as e:
            out.append("%s illisible : %s" % (self.label, e))

        # 2. les trades
        out.append("")
        out.append("TRADES DU JOUR (%d)" % len(traded))
        closed = [st for _, st in traded if st.get("pnl") is not None and st.get("exit_fill") is not None]
        for sym, st in traded:
            if st in closed:
                out.append("- %s : %d actions, achat %s, vente %s (%s) : %s" % (
                    sym, st.get("entry_qty", 0), money(st["entry_fill"]), money(st["exit_fill"]),
                    st.get("exit_kind"), signed(st["pnl"])))
            elif st.get("order_dead"):
                out.append("- %s : achat non exécuté (%s)" % (sym, st["order_dead"]))
            elif st.get("entry_fill") is not None:
                out.append("- %s : %d actions achetées à %s, vente pas encore confirmée : VÉRIFIEZ sur Alpaca" % (
                    sym, st.get("entry_qty", 0), money(st["entry_fill"])))
            else:
                out.append("- %s : achat envoyé, exécution pas confirmée : VÉRIFIEZ sur Alpaca" % sym)
        if not traded:
            out.append("Aucun achat aujourd'hui.")
        wins = sum(1 for st in closed if st["pnl"] > 0)
        losses = sum(1 for st in closed if st["pnl"] < 0)
        day = self.day_result(state)
        if closed:
            out.append("Résultat du jour : %s (%d gagnant%s, %d perdant%s)" % (
                signed(day), wins, "s" if wins > 1 else "", losses, "s" if losses > 1 else ""))

        # 3. les signaux non pris, et pourquoi
        missed = []
        for sym, st in sorted(syms.items()):
            if st.get("order_id"):
                continue
            why = st.get("order_error") or (st.get("why") if st.get("phase") == "skipped" else None)
            if why:
                missed.append("- %s : %s" % (sym, why[:110]))
        out.append("")
        out.append("SIGNAUX NON PRIS (%d)" % len(missed))
        out.extend(missed[:10] or ["Aucun."])
        if len(missed) > 10:
            out.append("… et %d autres." % (len(missed) - 10))
        out.append("%d valeurs surveillées." % len(syms))

        # 4. l'historique, jour après jour
        if journal_path:
            hist = self._journal(journal_path, state.get("date"), len(closed), wins, losses, day, eq)
            n_days = len(hist)
            t = sum(d["trades"] for d in hist)
            w = sum(d["wins"] for d in hist)
            total = sum(d["pnl"] for d in hist)
            out.append("")
            out.append("DEPUIS LE DÉBUT (%d jour%s de bourse, depuis le %s)" % (
                n_days, "s" if n_days > 1 else "", hist[0]["date"]))
            out.append("Trades : %d, dont %d gagnant%s (%s)" % (
                t, w, "s" if w > 1 else "", "%d %%" % round(100.0 * w / t) if t else "pas encore de trade"))
            out.append("Résultat cumulé : %s" % signed(total))
            if t:
                best = max(hist, key=lambda d: d["pnl"])
                worst = min(hist, key=lambda d: d["pnl"])
                out.append("Meilleur jour : %s (%s), pire jour : %s (%s)" % (
                    signed(best["pnl"]), best["date"], signed(worst["pnl"]), worst["date"]))
            first_eq = next((d["equity"] for d in hist if d.get("equity")), None)
            if eq and first_eq:
                out.append("Valeur du compte : %s au départ, %s aujourd'hui (%s)" % (
                    money(first_eq), money(eq), signed(eq - first_eq)))

        out.append("")
        out.append("Argent RÉEL. Vérifiez vos positions dans l'application Alpaca." if self.live else
                   "C'est de l'argent fictif : un entraînement, pas une promesse de résultats réels.")
        return "\n".join(out)

    def _journal(self, path, date, trades, wins, losses, pnl, equity):
        """Garde une ligne par jour de bourse (la plus récente remplace celle du même jour)."""
        import json
        try:
            with open(path, encoding="utf-8") as fh:
                hist = json.load(fh)
        except (OSError, ValueError):
            hist = []
        hist = [d for d in hist if d.get("date") != date]
        hist.append({"date": date, "trades": trades, "wins": wins, "losses": losses,
                     "pnl": round(pnl, 2), "equity": equity})
        hist.sort(key=lambda d: d["date"])
        d = os.path.dirname(path)
        if d:
            os.makedirs(d, exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(hist, fh, indent=2)
        os.replace(tmp, path)
        return hist
