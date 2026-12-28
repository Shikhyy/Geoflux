# 05 — Build the GEOFLUX Institutional Terminal Frontend

Read `docs/PRD.md` and `docs/UX_DESIGN_SYSTEM.md`. Implement the full navigation and terminal shell; do not reduce the product to a landing page.

## Required visual/interaction outcome

- Desktop-first, high-density research workstation with a compact persistent left navigation, top global command bar, optional data strip, central multi-panel workspace, right-side inspector pattern and bottom source/data status bar.
- Distinct palette: deep graphite/neutral surfaces, restrained amber/cyan/green/red semantics. Do not copy the supplied screenshot's blue/purple appearance or any reference site's exact layout/branding.
- Crisp typography, tabular numerals, fine dividers, compact row heights, low-radius panels and dense tables. Avoid oversized empty cards, glassmorphism and ornamental gradients.
- Add every navigation item listed in `apps/web/lib/navigation.ts` and the PRD, including On-chain Intelligence.
- Build reusable terminal primitives: panel, compact table, badge, source chip, timestamp, status, tab group, inspector, command palette, filter bar, skeleton, empty/stale/error states.
- Dashboard should include World Pulse, Market Regime, Event Monitor, Exposure Monitor, Decision Lab and Data Integrity.
- Decision Lab must show exactly five factor rows, 20% weights, score, eligibility gates, simulated position state, execution assumptions and a receipt link.
- Asset Overview should support TCS first, with an extensible asset schema.
- Implement keyboard focus, accessible names, responsive layout and reduced motion.
- Every numeric value includes units/time/source context. No mock live prices/news/positions.

## Commands

Use the FastAPI contracts from `docs/API_CONTRACTS.md`. Show an explicit API/data-not-connected state if unavailable. Keep frontend calculations non-authoritative; the backend engine is the source of truth.

## Acceptance

- `npm run typecheck`, `npm run lint` and `npm run build` run successfully.
- All navigation items are reachable and have purposeful empty/connected states.
- Desktop at 1440px/1920px looks like an information workstation; 1024px and mobile remain usable.
- No fabricated market data is visible.
