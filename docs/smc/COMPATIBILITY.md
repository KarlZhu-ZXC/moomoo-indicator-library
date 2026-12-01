# Compatibility matrix

| Capability | Status | Notes |
|---|---|---|
| Internal structure | Source-aligned | Internal pivot length fixed at 5, following the baseline Pine script |
| Swing structure | Source-aligned | Configurable swing length; default 50 |
| BOS / CHoCH | Source-aligned | State-driven classification with pivot-to-break geometry |
| HH / HL / LH / LL | Supported | Optional swing-point labels |
| EQH / EQL | Supported | ATR-threshold comparison and independent segments |
| Strong / Weak High-Low | Adapted | Current trailing extremes use masked native HHV/LLV within a 500-bar horizon |
| Internal / Swing OB | Supported | 32 candidate lanes, 20 bounded state slots per family, mitigation and labels |
| FVG | Current timeframe | Arbitrary Pine `request.security()` timeframe is unavailable |
| Premium / Equilibrium / Discount | Supported | Uses a native rolling current trailing range |
| Previous D/W/M High-Low | Not included | Calendar/timeframe facilities were not available in the client-confirmed runtime |
| Pine dynamic objects | Visual equivalent | Rebuilt with static moomoo plot channels |
| Present mode | Adapted | Subject to static object/rendering semantics |

## Client constraints reflected in the implementation

- Plot functions must remain at module/global scope.
- A custom indicator may use at most 50 static plot calls.
- Plot names are limited to 25 characters.
- `plot_stickline` uses the client-confirmed nine-argument signature.
- `iff` requires a boolean condition sequence. The chart editor reported `Sequence[float]` for the SRchannel condition `replace_na(price < boundary, False)`. Fill the numeric price first, then pass the result of the comparison directly to `iff`. The simulated runtime checks this failure mode.
- Disconnected `plot()` runs may be joined; independent structure segments therefore use stickline primitives.
- Hundreds-deep `ref/iff` Sequence construction scans are prohibited by the repository validator.
- Current precise trailing, OB and FVG searches are bounded to the latest 500 bars.

The SMC files pass ordinary Python syntax compilation and repository-level static checks. The moomoo desktop client remains the authoritative compiler and renderer because `ftool` is provided by that environment.
