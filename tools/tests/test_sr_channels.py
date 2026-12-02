"""Same-candle goldens for LonesomeTheBlue's Support Resistance Channels.

Derived from TradingView publication Ej53t8Wv, Pine v6 (upstream source SHA-256
5249a8b830ab7f68e3bbd80d59a29fcca96bec245a8d1da6ea98ad585cb23321).
The expected observations below come from running the published Pine in PineTS
0.13.1, exposing the original level array and break flags as extra plots.
Only bars beyond the 300-bar width window are compared with that interpreter.
"""

import hashlib
import json
import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "reference" / "v4_1"))
import validate_stub_runtime as moomoo

SCRIPT = ROOT / "indicators" / "support-resistance-channels" / "SRchannel.py"


def candles():
    """Return 430 reproducible candles, including equal-high plateaus."""
    state = 3581

    def sample(limit):
        nonlocal state
        state = state * 48271 % 2147483647
        return state % limit

    rows = []
    close = 1000
    for bar in range(430):
        opening = close + sample(7) - 3
        close = opening + sample(43) - 21
        high = max(opening, close) + sample(11)
        low = min(opening, close) - sample(11)
        if bar > 0 and bar % 32 == 0:
            high = max(rows[-1][1], high)
            rows[-1][1] = high
        rows.append([opening, high, low, close])
    return rows


# All bar indices are zero-based. Pivot markers belong on the pivot candle,
# which precedes the confirmation index below by the selected pivot period.
DEFAULT = {
    "levels": [(1372, 1362), (1407, 1395), (1448, 1436), (1300, 1289),
               (1317, 1317), (1191, 1191)],
    "high_confirms": [342, 358, 381, 426],
    "low_confirms": [328, 351, 377, 401, 415],
    "resistance_breaks": [324, 329, 332, 334, 336, 339, 343, 345, 353, 356,
                          360, 368, 370, 373, 391, 406, 415, 418, 429],
    "support_breaks": [341, 350, 357, 362, 372, 374, 378, 390, 401, 412,
                       420, 425],
}
BODY = {
    "levels": [(1378, 1367), (1399, 1387), (1353, 1346), (1420, 1413),
               (1305, 1298), (1325, 1324)],
    "high_confirms": [328, 336, 352, 361, 374, 392, 402, 420],
    "low_confirms": [322, 332, 338, 346, 356, 363, 371, 387, 395, 409, 418],
    "resistance_breaks": [332, 334, 345, 353, 368, 370, 373, 375, 393, 405,
                          406, 409, 415, 423, 426, 429],
    "support_breaks": [328, 340, 348, 365, 378, 390, 399, 404, 411, 421,
                       422, 424, 427],
}


def render(rows, **overrides):
    """Run the paste-ready indicator with OHLC ordered oldest to newest."""
    inputs = {}
    history = {
        name: moomoo.Seq([row[column] for row in rows])
        for column, name in enumerate(("open", "high", "low", "close"))
    }

    def input_value(title, default, *args, **kwargs):
        inputs[title] = default
        return overrides.get(title, default)

    with patch.multiple(moomoo, N=len(rows), OHLC=history, input_parameter=input_value), \
            patch.dict(sys.modules):
        moomoo.install_ftool()
        moomoo.PLOTS.clear()
        ctx = runpy.run_path(str(SCRIPT))
        plots = {args[0]: (kind, args[1:]) for kind, args in moomoo.PLOTS}
    return ctx, inputs, plots


def marked(flags, start=0):
    return [i for i, flag in enumerate(flags) if i >= start and flag]


def chart_values(value):
    return value.v if isinstance(value, moomoo.Seq) else np.asarray(value)


def colors_on_bars(color, count):
    if isinstance(color, moomoo.Seq):
        return color.v.tolist()
    return [color] * count


class SupportResistanceChannelsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = candles()
        ctx, cls.defaults, cls.plots = render(cls.rows)
        cls.calculate = staticmethod(ctx["_calculate"])

    def test_pine_channels_and_signals(self):
        for source, period, limit, loopback, expected in [
            ("High/Low", 10, 6, 290, DEFAULT),
            ("Close/Open", 4, 10, 100, BODY),
        ]:
            with self.subTest(source=source):
                channels, highs, lows, up, down = self.calculate(
                    *zip(*self.rows), period, source, 5, 1, limit, loopback
                )
                self.assertEqual(channels, expected["levels"])
                for flags, key in [(highs, "high_confirms"), (lows, "low_confirms")]:
                    self.assertEqual(marked(flags, 320 - period),
                                     [i - period for i in expected[key]])
                self.assertEqual(marked(up, 320), expected["resistance_breaks"])
                self.assertEqual(marked(down, 320), expected["support_breaks"])

    def test_ranked_edges_on_every_replay_bar(self):
        # Digests of the ordered, visible PineTS level pairs on bars 320..429.
        # These catch transient wrong grids that happen to recover by bar 429.
        profiles = [
            ("High/Low", 10, 6, 290, "d1817f4ddeb84ef0678cb09385614e7841fe442a1d2a157f5e94baa20248c0ce"),
            ("Close/Open", 4, 10, 100, "b00e2ec0dcb8386cbca62587c5ece73ac79338c06d2a55be4235305818212b85"),
        ]
        for source, period, limit, loopback, expected in profiles:
            with self.subTest(source=source):
                replay = []
                for end in range(321, 431):
                    levels, *_ = self.calculate(*zip(*self.rows[:end]), period, source, 5, 1, limit, loopback)
                    replay.append(levels)
                encoded = json.dumps(replay, separators=(",", ":")).encode()
                self.assertEqual(hashlib.sha256(encoded).hexdigest(), expected)

    def test_tenth_slot_and_hidden_slots_after_settings_change(self):
        settings = {"Pivot Period": 4, "Maximum Channel Width %": 1,
                    "Maximum Number of S/R": 10, "Loopback Period": 400}
        _, _, plots = render(self.rows, **settings)
        self.assertTrue(np.isfinite(chart_values(plots["S/R 10 High"][1][0])).all())
        settings["Minimum Strength"] = 10000
        _, _, plots = render(self.rows, **settings)
        for rank in range(1, 11):
            self.assertFalse(plots[f"S/R {rank}"][1][2])
            self.assertTrue(np.isnan(chart_values(plots[f"S/R {rank} High"][1][0])).all())

    def test_discovery_and_same_bar_high_low(self):
        empty = ([], [], [], [], [])
        for inputs in [(None,) * 4, ([],) * 4]:
            self.assertEqual(self.calculate(*inputs, 4, "High/Low", 5, 1, 6, 100), empty)
        closes = [10] * 9
        highs = [11] * 9
        lows = [9] * 9
        highs[4], lows[4] = 15, 5
        levels, ph, pl, *_ = self.calculate(closes, highs, lows, closes, 4, "High/Low", 5, 1, 6, 100)
        self.assertEqual(marked(ph), [4])
        self.assertEqual(marked(pl), [4])
        self.assertEqual(levels, [(15, 15)])

    def test_newest_channels_replace_old_boxes_on_confirmation(self):
        previous, pivots_before, *_ = self.calculate(
            *zip(*self.rows[:426]), 10, "High/Low", 5, 1, 6, 290
        )
        confirmed, pivots_after, *_ = self.calculate(
            *zip(*self.rows[:427]), 10, "High/Low", 5, 1, 6, 290
        )
        self.assertEqual(previous, [(1372, 1362), (1448, 1436), (1300, 1288),
                                    (1407, 1407), (1317, 1317), (1191, 1191)])
        self.assertEqual(confirmed, DEFAULT["levels"])
        self.assertFalse(pivots_before[416])
        self.assertTrue(pivots_after[416])

    def test_chart_inputs_and_optional_layers(self):
        settings = {
            "Pivot Period": 10, "Source": "High/Low", "Maximum Channel Width %": 5,
            "Minimum Strength": 1, "Maximum Number of S/R": 6, "Loopback Period": 290,
            "Resistance Color": moomoo.Color.rgb(242, 54, 69, 64),
            "Support Color": moomoo.Color.rgb(0, 230, 118, 64),
            "Color When Price in Channel": moomoo.Color.rgb(120, 123, 134, 64),
            "Show Pivot Points": False, "Show Broken Support/Resistance": False,
            "MA 1": False, "MA 1 Length": 50, "MA 1 Type": "SMA",
            "MA 2": False, "MA 2 Length": 200, "MA 2 Type": "SMA",
        }
        self.assertEqual(list(self.defaults.items()), list(settings.items()))
        for name in ("MA 1", "MA 2"):
            _, args = self.plots[name]
            self.assertTrue(np.isnan(chart_values(args[0])).all(), name)
        for name in ("Pivot High", "Pivot Low", "Resistance Broken", "Support Broken"):
            _, args = self.plots[name]
            self.assertFalse(chart_values(args[0]).any(), name)

        _, _, enabled = render(self.rows, **{
            "Show Pivot Points": True, "Show Broken Support/Resistance": True,
            "MA 1": True, "MA 2": True, "MA 2 Type": "EMA",
        })
        for name, expected in [
            ("Pivot High", [i - 10 for i in DEFAULT["high_confirms"]]),
            ("Pivot Low", [i - 10 for i in DEFAULT["low_confirms"]]),
            ("Resistance Broken", DEFAULT["resistance_breaks"]),
            ("Support Broken", DEFAULT["support_breaks"]),
        ]:
            with self.subTest(layer=name):
                kind, args = enabled[name]
                self.assertEqual(marked(chart_values(args[0]), 310 if kind == "text" else 320),
                                 expected)
        close = np.array(self.rows)[:, 3]
        sma = chart_values(enabled["MA 1"][1][0])
        self.assertTrue(np.isnan(sma[:49]).all())
        np.testing.assert_allclose(sma[49:], np.convolve(close, np.ones(50) / 50, "valid"))
        ema = [float(close[0])]
        for price in close[1:]:
            ema.append(ema[-1] + 2 / 201 * (price - ema[-1]))
        np.testing.assert_allclose(chart_values(enabled["MA 2"][1][0]), ema)

    def test_box_prices_colors_and_extension(self):
        # Put the final close exactly on the lower edge of the top-ranked box.
        # The other five boxes and their strength ranking stay the same.
        rows = candles()
        rows[-1][1] = rows[-1][3] = 1362
        _, _, plots = render(rows)
        colors = [
            (120, 123, 134, 64), (242, 54, 69, 64), (242, 54, 69, 64),
            (0, 230, 118, 64), (0, 230, 118, 64), (0, 230, 118, 64),
        ]
        for rank, ((top, bottom), rgba) in enumerate(zip(DEFAULT["levels"], colors), 1):
            name = f"S/R {rank}"
            with self.subTest(box=name):
                kind, (upper, lower, visible, fill_color, *_) = plots[name]
                self.assertEqual(kind, "fill")
                expected = [moomoo.Color.rgb(*rgba)] * len(rows)
                self.assertEqual(colors_on_bars(fill_color, len(rows)), expected)
                if top != bottom:
                    self.assertTrue(np.broadcast_to(chart_values(visible), len(rows)).all())
                    np.testing.assert_equal(np.broadcast_to(chart_values(upper), len(rows)), top)
                    np.testing.assert_equal(np.broadcast_to(chart_values(lower), len(rows)), bottom)
                # Every visible box occupies the whole loaded history, even the
                # bars before its pivots: Pine deletes its previous box each bar.
                _, (border, border_color, _style, width, _offset) = plots[name + " High"]
                np.testing.assert_equal(np.broadcast_to(chart_values(border), len(rows)), top)
                self.assertEqual(colors_on_bars(border_color, len(rows)), expected)
                self.assertEqual(width, 1)
        for rank in range(7, 11):
            self.assertFalse(chart_values(plots[f"S/R {rank}"][1][2]).any())

    def test_latest_close_recolors_the_whole_channel_including_both_edges(self):
        resistance = moomoo.Color.rgb(231, 52, 19, 79)
        inside = moomoo.Color.rgb(183, 177, 25, 53)
        support = moomoo.Color.rgb(25, 192, 149, 111)
        settings = {"Resistance Color": resistance, "Support Color": support,
                    "Color When Price in Channel": inside}
        rows = candles()
        rows[-1][1] = 1374
        # Fixed High/Low pivots produce the same 1362..1372 band in all cases.
        for price, expected in [(1361, resistance), (1362, inside), (1367, inside),
                                (1372, inside), (1373, support), (np.nan, inside)]:
            with self.subTest(close=price):
                rows[-1][3] = price
                _, _, plots = render(rows, **settings)
                upper, lower, visible, fill_color, _ = plots["S/R 1"][1]
                self.assertTrue(np.all(chart_values(visible)))
                np.testing.assert_equal(chart_values(upper), 1372)
                np.testing.assert_equal(chart_values(lower), 1362)
                for color in [fill_color, plots["S/R 1 High"][1][1], plots["S/R 1 Low"][1][1]]:
                    self.assertEqual(colors_on_bars(color, len(rows)), [expected] * len(rows))

    def test_iff_rejects_the_old_numeric_color_condition(self):
        with patch.object(moomoo, "N", 3):
            close = moomoo.Seq([9., np.nan, 11.])
            boundary = moomoo.Seq([10., 10., 10.])
            old_condition = moomoo.replace_na(close < boundary, False)
            with self.assertRaisesRegex(TypeError, "boolean sequence"):
                moomoo.iff(old_condition, 1, 0)
            condition = moomoo.replace_na(close, 10.) < boundary
            np.testing.assert_array_equal(moomoo.iff(condition, 1, 0).v, [1, 0, 0])

    def test_discovery_can_register_all_hidden_slots_without_a_comparable_quote(self):
        # Exercise discovery with incomplete history and an opaque raw close.
        # A scalar comparison for an unused (0, 0) slot would fail here.
        def discovery_values(sequence):
            if sequence.v.tolist() == [21.0]:
                return [object()]
            return None

        with patch.object(moomoo.Seq, "values", property(discovery_values)):
            _, _, metadata_plots = render([[20.0, 24.0, 18.0, 21.0]])
        _, _, empty_plots = render([])
        for plots in [metadata_plots, empty_plots]:
            for rank in range(1, 11):
                upper, lower, visible, _, _ = plots[f"S/R {rank}"][1]
                self.assertFalse(np.any(chart_values(visible)))
                self.assertTrue(np.isnan(chart_values(upper)).all())
                self.assertTrue(np.isnan(chart_values(lower)).all())
