# GEOFLUX terminal

From this directory, use Node.js 24 and install the lockfile dependencies.

```bash
npm ci
npm run dev -- --webpack
```

The API defaults to http://localhost:8000. Set
`NEXT_PUBLIC_GEOFLUX_API_BASE` before starting or building the web app to use
another API address. See the root README for the synthetic demonstration.

```bash
npm run test
npm run lint
npm run typecheck
npm run build
```

The globe uses world-atlas 2.0.2's Natural Earth-derived
`countries-110m.json` geometry. The package includes its ISC license.
The geographic point cloud is a single Three.js buffer geometry. The event
list remains available when WebGL is unavailable.
