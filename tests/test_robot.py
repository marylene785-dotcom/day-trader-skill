"""robot/robot.py tests: SYNTHETIC five-minute bars (not market data) built on
Mon 2026-10-19, plus the real TSLA fixture of trader-entry."""

import datetime
import io
import json
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout

from _load import load, FIX

robot = load("robot", "robot")
entry = robot.entry

OPEN_TS = 1792416600       # 2026-10-19 09:30 EDT
TSLA = os.path.join(FIX, "trader-entry", "TSLA-2026-10-19-5m.json")


def chart(rows, sym="DEMO"):
    """rows: (high, low, close) per 5-minute bar from 9:30."""
    shift = 0
    if rows and rows[0][0] == "SHIFT":
        shift, rows = rows[0][1], rows[1:]
    bars = [{"t": OPEN_TS + shift + 300 * i, "o": c, "h": h, "l": lo, "c": c, "v": 1000}
            for i, (h, lo, c) in enumerate(rows)]
    return {"symbol": sym, "meta": {}, "bars": bars, "prev_close": 100.0, "data_time": None}


RANGE = [(101, 99, 100), (102, 99.5, 101), (101.5, 100, 101)]     # high 102, low 99: stop 100.50
BREAK = RANGE + [(102.5, 101, 102.40)]                             # the 9:45 bar closes above 102: the signal comes at 9:50


def BREAK_ON(day, extra=0):
    """BREAK (plus `extra` flat bars) moved to another session day."""
    shift = int((datetime.date.fromisoformat(day) - datetime.date(2026, 10, 19)).days) * 86400
    return [("SHIFT", shift)] + BREAK + [(102.6, 101.5, 102.2)] * extra


def ny(text):
    return entry.parse_now(text)


class Robot(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.state = os.path.join(self.dir, "state.json")
        self.cfg = dict(robot.DEFAULTS, symbols=["DEMO"], ntfy_topic="")
        self.sent = []

    def tearDown(self):
        shutil.rmtree(self.dir)

    def run_at(self, when, rows, cfg=None):
        with redirect_stdout(io.StringIO()):
            st, n = robot.run_once(cfg or self.cfg, ny(when), self.state, get_chart=lambda s: chart(rows, s),
                                   notify=lambda t, m, p, g: self.sent.append(t))
        return st

    def test_entry_signal_with_the_skill_levels(self):
        st = self.run_at("2026-10-19 09:51", BREAK)
        self.assertEqual(len(self.sent), 1)
        self.assertTrue(self.sent[0].startswith("ENTRÉE DEMO à 102,40"))
        s = st["symbols"]["DEMO"]
        self.assertEqual((s["entry"], s["stop"], s["target"]), (102.40, 100.50, 106.20))

    def test_no_signal_inside_the_range_and_no_repeat(self):
        self.run_at("2026-10-19 09:46", RANGE + [(101.9, 101, 101.5)])
        self.assertEqual(self.sent, [])
        self.run_at("2026-10-19 09:51", BREAK)
        self.run_at("2026-10-19 09:56", BREAK + [(102.6, 102, 102.5)])
        self.assertEqual(len(self.sent), 1)

    def test_stop_then_nothing_more(self):
        self.run_at("2026-10-19 09:51", BREAK)
        st = self.run_at("2026-10-19 10:01", BREAK + [(102.5, 101.5, 102), (102, 100.40, 100.60)])
        self.assertEqual(self.sent[-1], "SORTIE DEMO : stop touché (100,50 $)")
        self.assertEqual(st["symbols"]["DEMO"]["phase"], "done")
        self.run_at("2026-10-19 10:06", BREAK + [(102.5, 101.5, 102), (102, 100.40, 100.60), (110, 100, 109)])
        self.assertEqual(len(self.sent), 2)

    def test_target(self):
        self.run_at("2026-10-19 09:51", BREAK + [])
        self.run_at("2026-10-19 09:56", BREAK + [(106.30, 102, 106)])
        self.assertEqual(self.sent[-1], "SORTIE DEMO : objectif touché (106,20 $)")

    def test_stop_and_target_in_one_bar_counts_the_stop(self):
        self.run_at("2026-10-19 09:51", BREAK)
        self.run_at("2026-10-19 09:56", BREAK + [(107, 100, 103)])
        self.assertIn("stop touché", self.sent[-1])

    def test_flat_by_close(self):
        rows = BREAK + [(102.6, 101.5, 102.2)] * 74      # 9:50 to 16:00, never hits stop or target
        self.run_at("2026-10-19 09:51", BREAK)
        self.run_at("2026-10-19 15:56", rows)
        self.assertEqual(self.sent[-1], "SORTIE DEMO : fin de journée")

    def test_max_signals_per_day(self):
        cfg = dict(self.cfg, symbols=["A", "B"], max_signals_per_day=1)
        st = self.run_at("2026-10-19 09:51", BREAK, cfg)
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(st["symbols"]["B"]["phase"], "skipped")

    def test_new_day_resets_the_state(self):
        self.run_at("2026-10-19 09:51", BREAK)
        with open(self.state) as fh:
            doc = json.load(fh)
        doc["date"] = "2026-10-16"
        with open(self.state, "w") as fh:
            json.dump(doc, fh)
        st = self.run_at("2026-10-19 09:51", BREAK)
        self.assertEqual(st["signals"], 1)
        self.assertEqual(len(self.sent), 2)

    def test_real_tsla_day(self):
        cfg = dict(self.cfg, symbols=["TSLA"])
        with redirect_stdout(io.StringIO()):
            st, n = robot.run_once(cfg, ny("2026-10-19 10:16"), self.state, offline=TSLA,
                                   notify=lambda t, m, p, g: self.sent.append((t, m)))
        self.assertEqual(self.sent[0][0], "ENTRÉE TSLA à 364,18 $")
        self.assertIn("358,32 $", self.sent[0][1])
        self.assertIn("375,90 $", self.sent[0][1])
        self.assertIn("pas un conseil financier", self.sent[0][1])

    def test_a_late_start_skips_an_old_signal(self):
        st = self.run_at("2026-10-19 10:30", BREAK + [(102.6, 101.5, 102.2)] * 8)
        self.assertEqual(self.sent, [])
        self.assertEqual(st["symbols"]["DEMO"]["phase"], "skipped")
        self.assertIn("09:50", st["symbols"]["DEMO"]["why"])

    def test_a_signal_seen_late_after_watching_still_alerts(self):
        self.run_at("2026-10-19 09:46", RANGE + [(101.9, 101, 101.5)])
        self.run_at("2026-10-19 10:30", BREAK + [(102.6, 101.5, 102.2)] * 8)
        self.assertEqual(len(self.sent), 1)

    def test_send_retries_a_429(self):
        import urllib.error
        calls, naps = [], []

        class Resp(object):
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def opener(req, timeout=0):
            calls.append(1)
            if len(calls) == 1:
                raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {}, None)
            return Resp()

        old = robot.sleep
        robot.sleep = naps.append
        try:
            with redirect_stdout(io.StringIO()):
                ok = robot.send(dict(self.cfg, ntfy_topic="t"), "T", "m", 3, None, opener=opener)
        finally:
            robot.sleep = old
        self.assertTrue(ok)
        self.assertEqual((len(calls), naps), (2, [10]))

    def test_liste_presets_and_custom(self):
        cfgp = os.path.join(self.dir, "robot.json")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(robot.main(["--config", cfgp, "liste", "tout"]), 0)
        self.assertEqual(robot.load_config(cfgp)["symbols"][:2], ["SPY", "QQQ"])
        self.assertEqual(len(robot.load_config(cfgp)["symbols"]), 40)
        with redirect_stdout(io.StringIO()):
            robot.main(["--config", cfgp, "liste", "aapl, spy"])
        self.assertEqual(robot.load_config(cfgp)["symbols"], ["AAPL", "SPY"])
        with redirect_stdout(io.StringIO()):
            self.assertEqual(robot.main(["--config", cfgp, "liste", "AAPL,M$FT"]), 1)
        self.assertEqual(robot.load_config(cfgp)["symbols"], ["AAPL", "SPY"])
        self.assertEqual(len(set(robot.PRESETS["tout"])), 40)

    def test_market_window(self):
        self.assertEqual(robot.market_window(ny("2026-10-19 10:00"))[0], True)
        closed, nxt = robot.market_window(ny("2026-11-26 10:00"))    # Thanksgiving
        self.assertFalse(closed)
        self.assertEqual(entry.to_eastern(nxt), datetime.datetime(2026, 11, 27, 9, 30))
        self.assertEqual(entry.to_eastern(robot.market_window(ny("2026-10-17 12:00"))[1]).date(),
                         datetime.date(2026, 10, 19))

    def test_flat_by_on_an_early_close(self):
        self.assertEqual(robot.flat_by_time(datetime.date(2026, 11, 27), self.cfg), datetime.time(12, 55))
        self.assertEqual(robot.flat_by_time(datetime.date(2026, 10, 19), self.cfg), datetime.time(15, 55))

    def test_send_posts_json_to_ntfy(self):
        seen = {}

        class Resp(object):
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def opener(req, timeout=0):
            seen["url"], seen["body"] = req.full_url, json.loads(req.data.decode("utf-8"))
            return Resp()

        with redirect_stdout(io.StringIO()):
            ok = robot.send(dict(self.cfg, ntfy_topic="t-123"), "ENTRÉE", "é", 4, ["x"], opener=opener)
        self.assertTrue(ok)
        self.assertEqual(seen["url"], "https://ntfy.sh")
        self.assertEqual(seen["body"], {"topic": "t-123", "title": "ENTRÉE", "message": "é", "priority": 4, "tags": ["x"]})

    def test_alert_mode_has_no_order_code(self):
        with open(os.path.join(os.path.dirname(robot.__file__), "robot.py"), encoding="utf-8") as fh:
            src = fh.read().lower()
        for word in ("place_stock_order", "/v2/orders", "api.alpaca.markets"):
            self.assertNotIn(word, src)

    def test_live_host_only_in_the_live_client(self):
        folder = os.path.dirname(robot.__file__)
        for f in os.listdir(folder):
            if f.endswith(".py"):
                with open(os.path.join(folder, f), encoding="utf-8") as fh:
                    src = fh.read()
                bare = src.replace("paper-api.alpaca.markets", "")
                n = bare.count("api.alpaca.markets")
                self.assertEqual(n > 0, f == "alpaca.py", f)


demo = load("robot", "demo")


class FakePaper(object):
    """A stand-in for the Alpaca paper account."""

    def __init__(self, cash=4500.0, equity=10000.0, last_equity=10000.0, fail=None, fill=102.43):
        self.cash, self.equity, self.last_equity, self.fail = cash, equity, last_equity, fail
        self.orders, self.closed, self.book, self.fill = [], [], {}, fill

    def get_order(self, oid):
        return self.book[oid]

    def fill_leg(self, sym_index, kind, price):
        """Alpaca fills the bracket's stop ('stop') or take-profit ('limit') leg."""
        o = self.book["o-%d" % sym_index]
        for leg in o["legs"]:
            if leg["type"] == kind:
                leg.update(status="filled", filled_avg_price=str(price), filled_qty=o["filled_qty"])

    def account(self):
        return {"cash": str(self.cash), "equity": str(self.equity), "last_equity": str(self.last_equity)}

    def bracket_buy(self, sym, qty, stop, target, cid):
        if self.fail:
            raise demo.alpaca.AlpacaError(self.fail)
        self.orders.append((sym, qty, stop, target, cid))
        oid = "o-%d" % len(self.orders)
        filled = self.fill is not None
        self.book[oid] = {"id": oid, "status": "filled" if filled else "new",
                          "filled_qty": str(qty) if filled else "0",
                          "filled_avg_price": str(self.fill) if filled else None,
                          "legs": [{"type": "limit", "status": "new"}, {"type": "stop", "status": "new"}]}
        return {"id": oid}

    def close(self, sym):
        self.closed.append(sym)
        n = [o[0] for o in self.orders].index(sym) + 1
        if any(leg["status"] == "filled" for leg in self.book["o-%d" % n]["legs"]):
            return None                      # the bracket already sold: no position left
        self.book["c-%d" % n] = {"id": "c-%d" % n, "status": "filled", "filled_avg_price": "103.00",
                                 "filled_qty": self.book["o-%d" % n]["filled_qty"]}
        return {"id": "c-%d" % n}


class DemoMode(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.state = os.path.join(self.dir, "state.json")
        self.cfg = dict(robot.DEFAULTS, symbols=["DEMO"], ntfy_topic="")
        self.sent = []

    def tearDown(self):
        shutil.rmtree(self.dir)

    def run_at(self, when, rows, paper):
        broker = demo.Demo(self.cfg, paper, sleep=lambda s: None)
        with redirect_stdout(io.StringIO()):
            st, n = robot.run_once(self.cfg, ny(when), self.state, get_chart=lambda s: chart(rows, s),
                                   notify=lambda t, m, p, g: self.sent.append((t, m)), broker=broker)
        return st

    def test_entry_places_a_sized_bracket_on_the_paper_account(self):
        paper = FakePaper()
        st = self.run_at("2026-10-19 09:51", BREAK, paper)
        # risk 102.40 - 100.50 = 1.90 a share; $50 max loss -> 26 shares (position cap 36, cash 39)
        self.assertEqual(paper.orders, [("DEMO", 26, 100.50, 106.20, "robot-2026-10-19-DEMO")])
        self.assertEqual(st["symbols"]["DEMO"]["qty"], 26)
        self.assertIn("achat au marché de 26 actions", self.sent[0][1])
        self.assertIn("argent fictif", self.sent[0][1])
        self.assertNotIn("Rien n'est acheté", self.sent[0][1])

    def test_daily_loss_limit_blocks_new_buys(self):
        paper = FakePaper(equity=9800.0, last_equity=10000.0)
        self.run_at("2026-10-19 09:51", BREAK, paper)
        self.assertEqual(paper.orders, [])
        self.assertIn("PAS d'achat", self.sent[0][1])

    def test_a_refused_order_is_said(self):
        paper = FakePaper(fail="Alpaca a répondu 422 : insufficient buying power")
        st = self.run_at("2026-10-19 09:51", BREAK, paper)
        self.assertIn("ordre NON passé", self.sent[0][1])
        self.assertNotIn("order_id", st["symbols"]["DEMO"])

    def test_no_exit_alert_for_a_buy_that_was_never_placed(self):
        paper = FakePaper(fail="Alpaca a répondu 422 : insufficient buying power")
        self.run_at("2026-10-19 09:51", BREAK, paper)
        self.run_at("2026-10-19 09:56", BREAK + [(106.5, 102.3, 106.3)], paper)
        self.assertEqual([t for t, m in self.sent if t.startswith("SORTIE")], [])

    def test_a_reward_risk_refusal_is_explained_in_french(self):
        s = {"qty": 10, "reward_risk": 0.27, "entry": 346.48, "target": 346.96, "stop": 344.68,
             "refusal": "reward:risk 0.27 ...", "bound_by": "max loss"}
        text = demo.refusal_fr(s, {"min_reward_risk": 1.0, "max_loss_per_trade_usd": 50})
        self.assertIn("le prix est déjà monté à 346,48 $", text)
        self.assertIn("0.27 fois", text)
        self.assertNotIn("reward:risk", text)

    def test_the_log_keeps_what_the_screen_shows(self):
        path = os.path.join(self.dir, "log.txt")
        screen = io.StringIO()
        tee = robot.Tee(screen, path)
        tee.write("Bourse fermée.\n")
        tee.flush()
        self.assertEqual(screen.getvalue(), "Bourse fermée.\n")
        with open(path, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), "Bourse fermée.\n")

    def test_quick_edit_is_left_alone_off_windows(self):
        if os.name != "nt":
            self.assertFalse(robot.no_quick_edit())

    def test_no_buy_when_the_stop_is_already_hit(self):
        paper = FakePaper()
        self.run_at("2026-10-19 09:56", BREAK + [(102.5, 100.0, 100.2)], paper)
        self.assertEqual(paper.orders, [])

    def test_flat_by_sells_and_sends_one_summary(self):
        paper = FakePaper()
        rows = BREAK + [(102.6, 101.5, 102.2)] * 74
        self.run_at("2026-10-19 09:51", BREAK, paper)
        self.run_at("2026-10-19 15:56", rows, paper)
        self.run_at("2026-10-19 15:59", rows, paper)
        self.assertEqual(paper.closed, ["DEMO"])
        titles = [t for t, m in self.sent]
        self.assertEqual(sum(t.startswith("Bilan du jour (compte démo) : ") for t in titles), 1)
        self.assertIn("vendues à 103,00 $", dict(self.sent)["SORTIE DEMO : fin de journée"])

    def test_the_real_fill_price_is_in_the_entry_note(self):
        self.run_at("2026-10-19 09:51", BREAK, FakePaper())
        self.assertIn("Exécuté : 26 actions à 102,43 $ (coût 2663,18 $)", self.sent[0][1])

    def test_a_stop_fill_sends_the_loss_once(self):
        paper = FakePaper()
        self.run_at("2026-10-19 09:51", BREAK, paper)
        paper.fill_leg(1, "stop", 100.48)
        rows = BREAK + [(102.5, 100.40, 100.60)]
        self.run_at("2026-10-19 09:56", rows, paper)
        self.run_at("2026-10-19 10:01", rows + [(101, 100, 100.5)], paper)
        titles = [t for t, m in self.sent]
        self.assertEqual(titles[1:], ["PERTE DEMO (stop) : -50,70 $"])   # (100.48 - 102.43) x 26
        msg = self.sent[1][1]
        self.assertIn("26 actions vendues à 100,48 $ (achetées à 102,43 $)", msg)
        self.assertIn("-1,90 %", msg)
        self.assertNotIn("SORTIE DEMO : stop", " ".join(titles))       # no guess from Yahoo bars

    def test_a_target_fill_sends_the_gain(self):
        paper = FakePaper()
        self.run_at("2026-10-19 09:51", BREAK, paper)
        paper.fill_leg(1, "limit", 106.20)
        self.run_at("2026-10-19 09:56", BREAK + [(106.3, 102, 106)], paper)
        self.assertEqual(self.sent[-1][0], "GAIN DEMO (objectif) : +98,02 $")

    def test_a_late_fill_is_announced_then_the_flat_sale_has_its_result(self):
        paper = FakePaper(fill=None)
        self.run_at("2026-10-19 09:51", BREAK, paper)
        self.assertIn("Pas encore exécuté", self.sent[0][1])
        paper.book["o-1"].update(status="filled", filled_qty="26", filled_avg_price="102.43")
        rows = BREAK + [(102.6, 101.5, 102.2)] * 74
        self.run_at("2026-10-19 09:56", rows[:5], paper)
        self.assertEqual(self.sent[1][0], "ACHAT EXÉCUTÉ DEMO")
        self.run_at("2026-10-19 15:56", rows, paper)
        flat = dict(self.sent)["SORTIE DEMO : fin de journée"]
        self.assertIn("vendues à 103,00 $", flat)
        self.assertIn("Résultat : +14,82 $", flat)                     # (103.00 - 102.43) x 26
        self.assertIn("Bilan du jour (compte démo) : +14,82 $", dict(self.sent))
        summary = dict(self.sent)["Bilan du jour (compte démo) : +14,82 $"]
        self.assertIn("achat 102,43 $, vente 103,00 $ (fin de journée) : +14,82 $", summary)
        self.assertIn("Résultat du jour : +14,82 $ (1 gagnant, 0 perdant)", summary)

    def test_the_full_report_with_missed_signals_and_history(self):
        self.cfg["symbols"] = ["A", "B"]
        self.cfg["demo"] = {"max_orders_per_day": 1}
        rows = BREAK + [(102.6, 101.5, 102.2)] * 74
        # day 1: A trades (flat sale +14.82), B triggers but the daily cap blocks it
        paper = FakePaper()
        self.run_at("2026-10-19 09:51", BREAK, paper)
        self.run_at("2026-10-19 15:56", rows, paper)
        title, report = [x for x in self.sent if x[0].startswith("Bilan")][0]
        self.assertEqual(title, "Bilan du jour (compte démo) : +14,82 $")
        for line in ("TRADES DU JOUR (1)", "- A : 26 actions, achat 102,43 $, vente 103,00 $ (fin de journée) : +14,82 $",
                     "SIGNAUX NON PRIS (1)", "- B : limite d'achats du jour", "2 valeurs surveillées.",
                     "DEPUIS LE DÉBUT (1 jour de bourse, depuis le 2026-10-19)",
                     "Trades : 1, dont 1 gagnant (100 %)", "Résultat cumulé : +14,82 $"):
            self.assertIn(line, report)
        # day 2: A hits its stop at Alpaca (-50.70), the history adds up
        self.sent = []
        paper2 = FakePaper(equity=9964.12)
        self.run_at("2026-10-20 09:51", BREAK_ON("2026-10-20"), paper2)
        paper2.fill_leg(1, "stop", 100.48)
        self.run_at("2026-10-20 15:56", BREAK_ON("2026-10-20", 74), paper2)
        report = [m for t, m in self.sent if t.startswith("Bilan")][0]
        self.assertIn("DEPUIS LE DÉBUT (2 jours de bourse, depuis le 2026-10-19)", report)
        self.assertIn("Trades : 2, dont 1 gagnant (50 %)", report)
        self.assertIn("Résultat cumulé : -35,88 $", report)
        self.assertIn("Meilleur jour : +14,82 $ (2026-10-19), pire jour : -50,70 $ (2026-10-20)", report)
        self.assertIn("Valeur du compte : 10000,00 $ au départ, 9964,12 $ aujourd'hui (-35,88 $)", report)

    def test_a_rejected_buy_is_said(self):
        paper = FakePaper(fill=None)
        self.run_at("2026-10-19 09:51", BREAK, paper)
        paper.book["o-1"]["status"] = "rejected"
        self.run_at("2026-10-19 09:56", BREAK + [(102.6, 101.5, 102.2)], paper)
        self.assertEqual(self.sent[-1][0], "ACHAT NON EXÉCUTÉ DEMO")

    def test_paper_client_refuses_other_hosts_and_reads_errors(self):
        import urllib.error
        seen = []

        def opener(req, timeout=0):
            seen.append(req.full_url)
            raise urllib.error.HTTPError(req.full_url, 401, "Unauthorized", {}, io.BytesIO(b'{"message":"no"}'))

        p = demo.alpaca.Paper("k", "s", opener=opener)
        with self.assertRaises(demo.alpaca.AlpacaError) as e:
            p.account()
        self.assertIn("Paper Trading", str(e.exception))
        self.assertEqual(seen, ["https://paper-api.alpaca.markets/v2/account"])
        with self.assertRaises(demo.alpaca.AlpacaError):
            p._call("GET", "@evil.example/x")

    def test_keys_from_env_or_file(self):
        none = os.path.join(self.dir, "none.json")
        self.assertEqual(demo.alpaca.load_keys(none, {"ALPACA_API_KEY": "a", "ALPACA_SECRET_KEY": "b"}), ("a", "b"))
        path = os.path.join(self.dir, "keys.json")
        demo.alpaca.save_keys(" k ", "s", path)
        self.assertEqual(demo.alpaca.load_keys(path, {}), ("k", "s"))
        self.assertEqual(os.stat(path).st_mode & 0o777, 0o600)
        with self.assertRaises(demo.alpaca.AlpacaError):
            demo.alpaca.load_keys(none, {})


class FakeLive(FakePaper):
    IS_LIVE = True


class LiveMode(DemoMode):
    def run_live(self, when, rows, live, confirm):
        broker = demo.Demo(self.cfg, live, confirm=confirm, sleep=lambda s: None)
        with redirect_stdout(io.StringIO()):
            st, n = robot.run_once(self.cfg, ny(when), self.state, get_chart=lambda s: chart(rows, s),
                                   notify=lambda t, m, p, g: self.sent.append((t, m)), broker=broker)
        return st

    def test_live_needs_a_yes(self):
        live, asked = FakeLive(), []
        self.run_live("2026-10-19 09:51", BREAK, live, lambda q, t: asked.append(q) or False)
        self.assertEqual(live.orders, [])
        self.assertIn("ARGENT RÉEL", asked[0])
        self.assertIn("pas confirmé", self.sent[0][1])
        self.assertIn("ARGENT RÉEL", self.sent[0][1])

    def test_live_with_a_yes_uses_the_lower_limits(self):
        live = FakeLive()
        self.run_live("2026-10-19 09:51", BREAK, live, lambda q, t: True)
        # $20 max loss / 1.90 risk a share -> 10 shares (budget 1000: cap 50% -> 4 shares of 102.40)
        self.assertEqual(live.orders[0][1], 4)
        self.assertIn("Compte RÉEL : achat", self.sent[0][1])

    def test_live_without_a_confirm_hook_never_buys(self):
        live = FakeLive()
        self.run_live("2026-10-19 09:51", BREAK, live, None)
        self.assertEqual(live.orders, [])

    def test_max_orders_per_day(self):
        self.cfg["symbols"] = ["A", "B"]
        self.cfg["max_signals_per_day"] = 5
        self.cfg["demo"] = {"max_orders_per_day": 1}
        paper = FakePaper()
        self.run_at("2026-10-19 09:51", BREAK, paper)
        self.assertEqual([o[0] for o in paper.orders], ["A"])
        self.assertIn("PAS d'achat, déjà 1", self.sent[1][1])

    def test_live_keys_never_mix_with_demo_keys(self):
        env = {"ALPACA_API_KEY": "demo", "ALPACA_SECRET_KEY": "demo-s"}
        with self.assertRaises(demo.alpaca.AlpacaError) as e:
            demo.alpaca.load_keys(os.path.join(self.dir, "none.json"), env, live=True)
        self.assertIn("live-setup", str(e.exception))
        env.update(ALPACA_LIVE_API_KEY="live", ALPACA_LIVE_SECRET_KEY="live-s")
        self.assertEqual(demo.alpaca.load_keys(None, env, live=True), ("live", "live-s"))
        self.assertEqual(demo.alpaca.load_keys(None, env), ("demo", "demo-s"))
        self.assertEqual(demo.alpaca.Live.BASE, "https://api.alpaca.markets")
        self.assertEqual(demo.alpaca.Paper.BASE, "https://paper-api.alpaca.markets")

    def test_run_live_refuses_until_live_setup(self):
        cfgp = os.path.join(self.dir, "robot.json")
        with open(cfgp, "w") as fh:
            json.dump({"live": {"enabled": False}}, fh)
        err = io.StringIO()
        from contextlib import redirect_stderr
        with redirect_stdout(io.StringIO()), redirect_stderr(err):
            code = robot.main(["--config", cfgp, "--state", self.state, "run", "--live", "--once"])
        self.assertEqual(code, 1)
        self.assertIn("live-setup", err.getvalue())


if __name__ == "__main__":
    unittest.main()
