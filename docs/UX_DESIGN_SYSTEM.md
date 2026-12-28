# GEOFLUX UX and Visual Design System

## 1. Design intent

Build a serious, high-density research terminal: information-rich, fast, precise and inspectable. Use institutional terminal interaction patterns, relationship exploration and market-oriented actions. Do not replicate Bloomberg, HexBrain, Omnipair or the uploaded screenshot's exact colors, spacing, icons or visual identity.

## 2. Visual direction

- Base: deep graphite / near-black neutral surfaces, not a blue-purple gradient theme.
- Surface hierarchy: canvas, raised panel, selected panel, inset table region.
- Primary text: soft warm white; secondary text: neutral gray.
- Semantic colors: restrained green for positive, red for negative/risk, amber for warning/event, cyan for selected data focus. Never rely on color alone; include labels and icons.
- Typography: compact sans-serif for interface labels and numerals; tabular numerals for market data; mono font for symbols, timestamps, values and commands.
- Avoid giant landing-page typography, oversized empty cards, glassmorphism, excessive rounding, ornamental gradients and decorative charts.
- Use fine separators, compact headers, precise alignment and consistent spacing.

## 3. Layout

Desktop-first at 1440px and 1920px:

1. Persistent narrow left navigation with collapsible section groups.
2. Top command/search bar with symbol/event search, workspace, data freshness and user controls.
3. Optional horizontal ticker strip, only for configured/available sources.
4. Central tabbed/dockable workspace with resizable panels.
5. Context inspector on the right: entity details, sources, event edges, notes and actions.
6. Status bar: data mode, market session/timezone, source health and last update.

At 1024px, allow collapsible inspector and navigation. On mobile, collapse to a navigable list and single-panel views; do not attempt to scale a 6-column desktop grid into unreadable cards.

## 4. Information density and interaction

- Default tables compact, row heights approximately 28–34px; user can increase density.
- Numeric columns right-aligned with tabular numerals.
- Preserve units, decimal precision and sign conventions.
- Support column sorting, pinned columns, filtering, keyboard focus and row inspection.
- All modules show empty/loading/error/stale states. No fake values.
- A selected asset/event is shared across relevant panels where appropriate.
- Command palette opens with `Ctrl/Cmd+K`; keyboard shortcuts are discoverable and remappable later.
- Support saved layouts and workspace tabs in the product roadmap.
- Tooltips explain formulas and data source.
- All timestamps show timezone or an unambiguous date convention.

## 5. Navigation (preserve all)

### READ THE MARKET
Macro Drivers; Market Regime; Recaps; Events; Macro Map.

### DATA & POSITIONING
Calendar; Indicators; Asset Overview; Correlations; Currency Strength; COT Positioning; Interest Rates; Bonds; Seasonality.

### RESEARCH & EXPECTATIONS
Bank Research; Prediction Markets.

### ON-CHAIN INTELLIGENCE (added)
Chain Overview; Capital Flows; Wallet Intelligence; Stablecoins; DeFi Protocols; DEX Liquidity; Bridges; Contract Intelligence.

### ACT
Dashboard; Opportunities; Assets; Support.

## 6. Main workspace

The default dashboard should include:

- Cross-asset strip only for live/verified instruments.
- World Pulse particle globe and event list.
- Market Regime with its exact input indicators and last calculation time.
- Event monitor with event type, region, published time, source and confidence.
- Exposure monitor showing typed event → exposure → asset links.
- Decision Lab panel with score, five-factor breakdown, eligibility gates and latest receipt.
- Data-health panel with stale/missing source status.

If no provider is configured, show a connection/setup state rather than plausible but invented numbers.

## 7. Terminal interaction patterns

- Search should support tickers, entity names, countries, event IDs, wallet addresses and commands.
- A context menu on any entity offers open overview, add to watchlist, compare, show related events and inspect evidence.
- Clicking a globe cluster opens an event list; selecting one opens an inspector with sources, location type and related entities.
- Clicking a graph edge reveals evidence and whether the relationship is observed, inferred or analyst-authored.
- Each Decision Receipt is shareable/exportable as JSON and human-readable detail without exposing local file paths or secrets.

## 8. Accessibility and motion

- Keyboard navigability, visible focus, semantic landmarks, screen-reader labels and adequate contrast.
- Globe and animated surfaces must honor `prefers-reduced-motion` and have a static/map-list alternative.
- Do not use color alone to convey BUY/SELL/STAY OUT, event severity or chain risk.
- Provide a text event list alternative to the globe and table alternatives to charts.

## 9. Charting

Use chart libraries appropriate to the task. If TradingView Lightweight Charts is included, follow its Apache 2.0 licence and required creator attribution/link. Do not imply TradingView market data is included with the library. Provide source/timeframe/adjustment metadata outside the chart.

## 10. Public landing and workspace entry

The root route presents an editorial landing page with an original GEOFLUX mark and a geographic data graphic. The terminal begins at `/dashboard` and retains all module routes. Its market monitor uses the configured TCS daily series, decision receipt and event feed. Missing data remains unavailable and synthetic mode is labeled.

The static landing globe is an orthographic projection of Natural Earth land geometry distributed by world-atlas. Regenerate it with `node apps/web/scripts/render-geography.mjs`. The graphic shows geography without live events. The terminal’s interactive World Pulse remains available in Macro Map.

## 11. Terminal workspace controls

The terminal uses a persistent command line, function shortcuts, a daily observation tape and locally saved workspace tabs. Enter `HELP` for the function directory. `/` focuses the command line and Ctrl/Cmd+K searches functions, assets and events. Function keys shown in the shortcut bar open their respective views.

The dashboard’s Layout control enables panel reordering and column resizing. Panels can be expanded individually. Layout and workspace tabs are saved in browser local storage. The daily tape is sourced from the configured TCS series and displays its session date and synthetic status when applicable.

## 12. Chart Studio

Chart Studio displays the configured daily TCS OHLCV series with candle and line views, zoom and pan, session inspection, horizontal levels, two-point trend lines, Fibonacci levels and optional SMA, EMA, RSI, MACD, ATR and volume studies. Drawings can be undone or cleared and remain in memory for the current view. Studies use available history and leave warm-up values unavailable. They are descriptive and never change the five-factor strategy.

The read-only depth view accepts a manually supplied TCS CSV with `side,price,quantity` and requires source and observation time. It displays the supplied snapshot in memory for the current view. No live order book or trade prints are inferred from daily bars. The chart uses Lightweight Charts with TradingView attribution.

## 13. Visual QA checklist

- Does the layout feel like a workstation, not a marketing site?
- Can a researcher scan 20+ rows without scrolling through oversized cards?
- Are selected, hover, focus and disabled states obvious?
- Are data freshness and synthetic/demo labels always visible?
- Are values aligned and units clear?
- Does the event globe have a useful text fallback?
- Does the right inspector add context without hiding the main workspace?
- Are there no fabricated live metrics or empty decorative charts?
