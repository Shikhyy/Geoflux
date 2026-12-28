# 06 — Implement World Pulse Particle Globe

Read `docs/GLOBE_AND_EVENTS.md` before coding.

## Required

1. Use a documented low-resolution public-domain/licensed world geography dataset (Natural Earth/world-atlas) and record its licence/version. Verify the actual package paths and types after install.
2. Generate geographic land particles by sampling land polygons and converting lon/lat to a unit sphere. Never generate random spherical dots and claim they form continents.
3. Use Three.js/React Three Fiber with batched buffer geometry or instancing; stable memoized geometry; avoid one React component per land particle.
4. Support configurable particle density and device performance tier.
5. Render event clusters with a distinct visual style and selection state. Keep event records in normal React state and bind by ID.
6. Add filters and a synchronized accessible event list. Globe must work with reduced-motion and WebGL-disabled fallback.
7. Add country/region hover only if it can be mapped correctly; do not infer a precise event location from an article mention.
8. Add camera controls only if they remain smooth and keyboard-accessible. Avoid aggressive autoplay or excessive bloom.
9. Expose selected event details in a right-hand inspector with source, published/occurred/ingested times, location type and confidence.

## Acceptance

- Globe continents match real geography and rotate smoothly on a modest laptop.
- Event data is empty/unavailable without a provider; no dummy “breaking news”.
- Reduced-motion disables rotation/pulsing.
- A text list remains usable without WebGL.
- Data location types are visibly distinct.
