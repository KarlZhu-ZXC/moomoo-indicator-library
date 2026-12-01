# Support Resistance Channels

[SRchannel.py](SRchannel.py) adapts LonesomeTheBlue’s **Support Resistance Channels** to a moomoo Desktop Python main-chart indicator. Paste the complete file into a new Python indicator. Its chart short name is `SRchannel`.

The latest close determines the color of each whole channel. Green means the close is above it, red means the close is below it, and gray means the close is inside or on either edge. The band can collapse to one horizontal line. A newly confirmed pivot replaces the previous set of bands across the loaded chart. Historical breakout triangles use the levels that existed on their own candles.

## Inputs

| TradingView input | Default | moomoo control |
|---|---|---|
| Pivot Period | 10 | Integer from 4 to 30 |
| Source | High/Low | Enter `High/Low` or `Close/Open`. The second option uses candle-body highs and lows for pivots. |
| Maximum Channel Width % | 5 | Integer from 1 to 8, applied to the 300-bar high–low range |
| Minimum Strength | 1 | Integer of at least 1. The score threshold is this value multiplied by 20. |
| Maximum Number of S/R | 6 | Integer from 1 to 10 |
| Loopback Period | 290 | Integer from 100 to 400, measured from pivot confirmation |
| Resistance Color | Red, 75% transparent | Color input, RGB `#F23645` |
| Support Color | Lime, 75% transparent | Color input, RGB `#00E676` |
| Color When Price in Channel | Gray, 75% transparent | Color input, RGB `#787B86` |
| Show Pivot Points | Off | Shows a red H or green L on the original pivot candle after confirmation |
| Show Broken Support/Resistance | Off | Shows a green up-triangle below a resistance break or red down-triangle above a support break |
| MA 1 | Off, 50, SMA | Switch, length and type in separate fields. Enter `SMA` or `EMA`. Line color is blue. |
| MA 2 | Off, 200, SMA | Switch, length and type in separate fields. Enter `SMA` or `EMA`. Line color is red. |

## What matches

Each confirmed pivot seeds a candidate. The newest pivots are considered first. Each included pivot contributes 20 points. A candle with a high or low inside the candidate adds one point, including when both ends are inside. Wick touches and the width calculation always use candle highs and lows, including in Close/Open mode.

Candidates are ranked by score. An accepted channel excludes other candidates with an endpoint inside its bounds. The selected levels hold until the next pivot confirmation. A breakout requires a close outside every displayed channel. The script exposes `resistance_broken` and `support_broken` as per-bar outputs, including when the optional triangles are hidden.

## Chart comparison

Use the same exchange, symbol, candle type, timeframe, adjustment, session, loaded history and final candle. A live candle can recolor a band before the next pivot confirmation. In replay, stop both charts on the same completed candle.

The author’s published BINANCE:BTCUSDT hourly chart contains 374 candles ending on October 4, 2021 at 12:00 UTC. The six pairs below are the bounds stored in that TradingView chart. The moomoo script produced all twelve values in the same order when run on the embedded candles in the repository’s test runtime. The chart predates the v6 color update. [Author’s TradingView chart](https://www.tradingview.com/script/Ej53t8Wv-Support-Resistance-Channels/)

| Rank | Upper | Lower | Role at the final close |
|---:|---:|---:|---|
| 1 | 42,950 | 42,576.80 | Support |
| 2 | 44,100 | 43,755 | Support |
| 3 | 40,887 | 40,650 | Support |
| 4 | 47,410 | 47,071.26 | Support |
| 5 | 48,450 | 48,338.68 | Resistance |
| 6 | 49,304.12 | 49,304.12 | Resistance |

The regression tests also compare two input configurations against the published v6 script executed in PineTS 0.13.1 on 430 deterministic candles. Checks cover channel ranking, pivot and breakout bars, optional overlays, whole-history band colors, and zero-height channels. moomoo Desktop 16.40.27608’s static analyzer accepted the script with 17 inputs and 36 plot calls. [Regression tests](../../tools/tests/test_sr_channels.py)

The repository validator catches the generator expressions and line-leading `and` that the chart editor rejected during this port. A later revision reached chart execution and raised a type error in its channel-color comparison. The current version compares the latest close and the plotted boundaries as native moomoo price series. Empty slots skip the comparison. The color regression tests cover the rendered series in the local simulator. Live chart verification of this revision is pending.

## Display differences

TradingView draws mutable boxes with borders that extend into empty chart space on both sides. moomoo plots a fill and horizontal borders across the loaded candles. Its chart legend can list those plot names separately. The settings dialog uses individual fields in place of Pine’s grouped rows and dropdowns. moomoo controls text metrics, marker spacing, and the placement of fills relative to candles. The breakout outputs can be read by other moomoo tools. TradingView alert subscriptions belong to TradingView.

The numerical comparisons above use matching candles. Side-by-side client screenshots and real-time chart rendering have not been verified. [moomoo indicator manual](https://openapi.moomoo.com/moomoo-api-doc/file/mm-indicator-help.html?lang=en)

## Source and license

The port follows the author’s public Pine v6 revision dated July 4, 2025. The SHA-256 of the retrieved source, including CRLF line endings, is `5249a8b830ab7f68e3bbd80d59a29fcca96bec245a8d1da6ea98ad585cb23321`. The Python port preserves © LonesomeTheBlue and is distributed under MPL-2.0. [Published source](https://pine-facade.tradingview.com/pine-facade/get/PUB%3B9xd5ljxt0JLwYqt32Ve0lnIiRC0Yj9Z2/6) · [Mozilla Public License 2.0](https://www.mozilla.org/MPL/2.0/)
