# Support Resistance Channels by LonesomeTheBlue, adapted for moomoo Desktop.
# SPDX-License-Identifier: MPL-2.0
# © LonesomeTheBlue · https://www.tradingview.com/script/Ej53t8Wv-Support-Resistance-Channels/
import builtins
import math
from fbasic import fill_na, indicator, input_parameter, output_parameter, replace_na
from fplot import Color, Line, Shape, plot, plot_fillcolor, plot_icon, plot_text
from fquote import close, high, low, open
from ftool import bars_count, curr_bars_count, iff

indicator("SRchannel", "Support Resistance Channels", True,
          "LonesomeTheBlue's channels, ranked at each confirmed pivot. Source: High/Low or Close/Open. MA types: SMA or EMA.")

period = input_parameter("Pivot Period", 10)
source = input_parameter("Source", "High/Low")
width_percent = input_parameter("Maximum Channel Width %", 5)
min_strength = input_parameter("Minimum Strength", 1)
limit = input_parameter("Maximum Number of S/R", 6)
loopback = input_parameter("Loopback Period", 290)
res_color = input_parameter("Resistance Color", Color.rgb(242, 54, 69, 64))
sup_color = input_parameter("Support Color", Color.rgb(0, 230, 118, 64))
inside_color = input_parameter("Color When Price in Channel", Color.rgb(120, 123, 134, 64))
show_pivots = input_parameter("Show Pivot Points", False)
show_breaks = input_parameter("Show Broken Support/Resistance", False)
show_ma1 = input_parameter("MA 1", False)
ma1_length = input_parameter("MA 1 Length", 50)
ma1_type = input_parameter("MA 1 Type", "SMA")
show_ma2 = input_parameter("MA 2", False)
ma2_length = input_parameter("MA 2 Length", 200)
ma2_type = input_parameter("MA 2 Type", "SMA")


def _rank_channels(pivots, width, highs, lows, minimum, count):
    # Each seed sees the same newest-first list. Moving one edge can prevent
    # a subsequent pivot on the other side from fitting inside the maximum.
    candidates = []
    for _, seed in pivots:
        upper = lower = seed
        strength = 0
        for _, price in pivots:
            new_upper = builtins.max(upper, price)
            new_lower = builtins.min(lower, price)
            if new_upper - new_lower <= width:
                upper, lower = new_upper, new_lower
                strength += 20
        candidates.append((upper, lower, strength))

    # Several seeds often grow the same interval. Its wick-touch score is
    # identical for every seed. Count a bar only once if both wicks qualify.
    touches = {}
    scored = []
    for upper, lower, strength in candidates:
        bounds = (upper, lower)
        if bounds not in touches:
            count_touched = 0
            for bar in range(len(highs)):
                if lower <= highs[bar] <= upper or lower <= lows[bar] <= upper:
                    count_touched += 1
            touches[bounds] = count_touched
        score = strength + touches[bounds]
        if score >= minimum * 20:
            scored.append((score, upper, lower))

    # Stable sorting gives equal scores to the most recent seed first.
    # Suppression in Pine tests the other candidate's endpoints; a wider
    # enclosing candidate can survive. A general interval-overlap test differs.
    scored.sort(key=lambda candidate: candidate[0], reverse=True)
    result = []
    for _, upper, lower in scored:
        covered = False
        for hi, lo in result:
            if lo <= upper <= hi or lo <= lower <= hi:
                covered = True
                break
        if not covered:
            result.append((upper, lower))
            if len(result) == count:
                break
    return result


def _numbers(values):
    return [math.nan if value is None else value for value in values]


def _calculate(opens, highs, lows, closes, period, source, width_percent, min_strength, limit, loopback):
    # The editor can request the plot/parameter declarations before OHLC exists.
    if opens is None or highs is None or lows is None or closes is None:
        return [], [], [], [], []
    if len(opens) != len(closes) or len(highs) != len(closes) or len(lows) != len(closes):
        raise ValueError("SRchannel requires aligned Open, High, Low and Close histories.")

    highs, lows, closes = _numbers(highs), _numbers(lows), _numbers(closes)
    if source == "Close/Open":
        opens = _numbers(opens)
        pivot_highs = [builtins.max(o, c) for o, c in zip(opens, closes)]
        pivot_lows = [builtins.min(o, c) for o, c in zip(opens, closes)]
    else:
        pivot_highs, pivot_lows = highs, lows

    length = len(closes)
    high_marks, low_marks = [False] * length, [False] * length
    resistance_breaks, support_breaks = [False] * length, [False] * length
    channels = []
    pivots = []
    for bar in range(length):
        if bar >= 2 * period:
            anchor = bar - period
            first = anchor - period
            ph, pl = pivot_highs[anchor], pivot_lows[anchor]
            # On an equal-price plateau Pine confirms the rightmost extreme.
            left_high = builtins.max(pivot_highs[first:anchor])
            right_high = builtins.max(pivot_highs[anchor + 1:bar + 1])
            left_low = builtins.min(pivot_lows[first:anchor])
            right_low = builtins.min(pivot_lows[anchor + 1:bar + 1])
            high_marks[anchor] = ph != 0 and ph >= left_high and ph > right_high
            low_marks[anchor] = pl != 0 and pl <= left_low and pl < right_low
            if high_marks[anchor] or low_marks[anchor]:
                pivot = ph if high_marks[anchor] else pl
                pivots.insert(0, (bar, pivot))
                while bar - pivots[-1][0] > loopback:
                    pivots.pop()
                width_start = builtins.max(0, bar - 299)
                range_high = builtins.max(highs[width_start:bar + 1])
                range_low = builtins.min(lows[width_start:bar + 1])
                width = (range_high - range_low) * width_percent / 100
                touch_start = builtins.max(0, bar - loopback)
                channels = _rank_channels(pivots, width, highs[touch_start:bar + 1],
                                          lows[touch_start:bar + 1], min_strength, limit)

        if bar == 0:
            continue
        current, previous = closes[bar], closes[bar - 1]
        # The source uses (0,0) for each unused slot, including breakout
        # comparisons on instruments crossing zero.
        empty_slot = len(channels) < limit
        inside = empty_slot and current == 0
        crossed_high = empty_slot and previous <= 0 < current
        crossed_low = empty_slot and previous >= 0 > current
        for upper, lower in channels:
            if lower <= current <= upper:
                inside = True
                break
            if previous <= upper < current:
                crossed_high = True
            if previous >= lower > current:
                crossed_low = True
        if not inside:
            resistance_breaks[bar] = crossed_high
            support_breaks[bar] = crossed_low
    return channels, high_marks, low_marks, resistance_breaks, support_breaks


def _bounded(value, lower, upper):
    return builtins.min(upper, builtins.max(lower, int(value)))


def _choice(value, choices):
    # moomoo text fields accept free input. Reject typos instead of silently
    # drawing a different study from the user's chosen TradingView settings.
    for choice in choices:
        if str(value).strip().lower() == choice.lower():
            return choice
    raise ValueError("Expected " + " or ".join(choices))


def _bar_flags(ages, flags):
    # apply retains the quote sequence's actual trading timestamps.
    def at_age(age):
        if age is None or not (0 <= age < len(flags)):
            return False
        return flags[len(flags) - 1 - int(age)]
    return ages.apply(at_age)


def _average(closing, show, length, kind):
    if not show:
        return closing * math.nan
    length = builtins.max(1, int(length))
    if _choice(kind, ("SMA", "EMA")) == "EMA":
        return closing.ema(length)
    return iff(bars_count(closing) >= length, closing.sma(length), math.nan)


o, h, l, c = open(), high(), low(), close()
channels, high_marks, low_marks, up_breaks, down_breaks = _calculate(
    o.values, h.values, l.values, c.values, _bounded(period, 4, 30),
    _choice(source, ("High/Low", "Close/Open")), _bounded(width_percent, 1, 8),
    builtins.max(1, int(min_strength)), _bounded(limit, 1, 10), _bounded(loopback, 100, 400)
)
# Pine deletes yesterday's boxes and extends today's horizontally both ways.
# Across loaded bars these are level lines, with one color per entire channel.
clock = curr_bars_count(c)
last_close = fill_na(iff(clock == 0, c, math.nan), "backward")
baseline = clock * 0.0
blank = baseline + math.nan
uppers, lowers, bottom_edges, filled, colors = [], [], [], [], []
for index in range(10):
    top_line = blank
    bottom_line = blank
    has_area = False
    channel_color = inside_color
    if index < len(channels):
        upper, lower = channels[index]
        if upper != 0 and lower != 0:
            top_line = baseline + upper
            bottom_line = baseline + lower
            has_area = upper != lower
            # Keep price comparisons in the chart's Sequence runtime.
            # A missing close takes the neutral edge color. Fill the price
            # before comparing so both iff conditions have boolean type.
            color_price = replace_na(last_close, lower)
            below = color_price < bottom_line
            above = color_price > top_line
            channel_color = iff(below, res_color, iff(above, sup_color, inside_color))
    uppers.append(top_line)
    lowers.append(bottom_line)
    bottom_edges.append(bottom_line if has_area else blank)
    filled.append(has_area)
    colors.append(channel_color)

red = Color.hex("#F23645")
lime = Color.hex("#00E676")
blue = Color.hex("#2196F3")
ma1 = _average(c, show_ma1, ma1_length, ma1_type)
ma2 = _average(c, show_ma2, ma2_length, ma2_type)
hidden = clock < 0
ph = _bar_flags(clock, high_marks) if show_pivots else hidden
pl = _bar_flags(clock, low_marks) if show_pivots else hidden
resistance_broken = _bar_flags(clock, up_breaks)
support_broken = _bar_flags(clock, down_breaks)
draw_resistance_break = resistance_broken if show_breaks else hidden
draw_support_break = support_broken if show_breaks else hidden

plot("MA 1", ma1, blue, Line.line, 1, 0)
plot("MA 2", ma2, red, Line.line, 1, 0)
plot_fillcolor("S/R 1", uppers[0], lowers[0], filled[0], colors[0], 0)
plot("S/R 1 High", uppers[0], colors[0], Line.line, 1, 0)
plot("S/R 1 Low", bottom_edges[0], colors[0], Line.line, 1, 0)
plot_fillcolor("S/R 2", uppers[1], lowers[1], filled[1], colors[1], 0)
plot("S/R 2 High", uppers[1], colors[1], Line.line, 1, 0)
plot("S/R 2 Low", bottom_edges[1], colors[1], Line.line, 1, 0)
plot_fillcolor("S/R 3", uppers[2], lowers[2], filled[2], colors[2], 0)
plot("S/R 3 High", uppers[2], colors[2], Line.line, 1, 0)
plot("S/R 3 Low", bottom_edges[2], colors[2], Line.line, 1, 0)
plot_fillcolor("S/R 4", uppers[3], lowers[3], filled[3], colors[3], 0)
plot("S/R 4 High", uppers[3], colors[3], Line.line, 1, 0)
plot("S/R 4 Low", bottom_edges[3], colors[3], Line.line, 1, 0)
plot_fillcolor("S/R 5", uppers[4], lowers[4], filled[4], colors[4], 0)
plot("S/R 5 High", uppers[4], colors[4], Line.line, 1, 0)
plot("S/R 5 Low", bottom_edges[4], colors[4], Line.line, 1, 0)
plot_fillcolor("S/R 6", uppers[5], lowers[5], filled[5], colors[5], 0)
plot("S/R 6 High", uppers[5], colors[5], Line.line, 1, 0)
plot("S/R 6 Low", bottom_edges[5], colors[5], Line.line, 1, 0)
plot_fillcolor("S/R 7", uppers[6], lowers[6], filled[6], colors[6], 0)
plot("S/R 7 High", uppers[6], colors[6], Line.line, 1, 0)
plot("S/R 7 Low", bottom_edges[6], colors[6], Line.line, 1, 0)
plot_fillcolor("S/R 8", uppers[7], lowers[7], filled[7], colors[7], 0)
plot("S/R 8 High", uppers[7], colors[7], Line.line, 1, 0)
plot("S/R 8 Low", bottom_edges[7], colors[7], Line.line, 1, 0)
plot_fillcolor("S/R 9", uppers[8], lowers[8], filled[8], colors[8], 0)
plot("S/R 9 High", uppers[8], colors[8], Line.line, 1, 0)
plot("S/R 9 Low", bottom_edges[8], colors[8], Line.line, 1, 0)
plot_fillcolor("S/R 10", uppers[9], lowers[9], filled[9], colors[9], 0)
plot("S/R 10 High", uppers[9], colors[9], Line.line, 1, 0)
plot("S/R 10 Low", bottom_edges[9], colors[9], Line.line, 1, 0)
plot_text("Pivot High", ph, h, "H", red, 1, 0, 0.7, 0)
plot_text("Pivot Low", pl, l, "L", lime, 1, 0, -0.7, 0)
plot_icon("Resistance Broken", draw_resistance_break, l, Shape.triangleup, lime, 1, 0, -0.7, 0)
plot_icon("Support Broken", draw_support_break, h, Shape.triangledown, red, 1, 0, 0.7, 0)
output_parameter(resistance_broken=resistance_broken, support_broken=support_broken)
