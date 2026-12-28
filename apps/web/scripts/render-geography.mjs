// Geographic data graphic from world-atlas (Natural Earth, public domain).
import { readFileSync, writeFileSync } from "node:fs";
import { feature } from "topojson-client";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const topology = JSON.parse(readFileSync(require.resolve("world-atlas/land-110m.json"), "utf8"));
const result = feature(topology, topology.objects.land);
const land = result.type === "FeatureCollection" ? result.features[0] : result;
const polygons = land.geometry.type === "MultiPolygon" ? land.geometry.coordinates : [land.geometry.coordinates];
function insideRing(x, y, ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i], [xj, yj] = ring[j];
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}
const bounds = polygons.map(p => ({ p, minX: Math.min(...p[0].map(v => v[0])), maxX: Math.max(...p[0].map(v => v[0])), minY: Math.min(...p[0].map(v => v[1])), maxY: Math.max(...p[0].map(v => v[1])) }));
function landAt(x,y) {
  return bounds.some(b => x >= b.minX && x <= b.maxX && y >= b.minY && y <= b.maxY && insideRing(x,y,b.p[0]) && !b.p.slice(1).some(r => insideRing(x,y,r)));
}
const rad = Math.PI / 180, lat0 = 18 * rad, lon0 = 72 * rad;
const cx = 400, cy = 400, r = 324;
function project(lon,lat) {
  const a = lat * rad, b = lon * rad - lon0;
  const z = Math.sin(lat0)*Math.sin(a)+Math.cos(lat0)*Math.cos(a)*Math.cos(b);
  return [cx+r*Math.cos(a)*Math.sin(b), cy-r*(Math.cos(lat0)*Math.sin(a)-Math.sin(lat0)*Math.cos(a)*Math.cos(b)),z];
}
let grid = "";
function line(points) {
  let d = "", open = false;
  for (const [lon,lat] of points) {
    const [x,y,z] = project(lon,lat);
    if (z < 0) { open = false; continue; }
    d += (open ? "L" : "M") + x.toFixed(1) + " " + y.toFixed(1); open = true;
  }
  return d;
}
for (let lat=-75; lat<=75; lat+=15) grid += '<path d="'+line(Array.from({length:361},(_,i)=>[i-180,lat]))+'"/>';
for (let lon=-180; lon<180; lon+=15) grid += '<path d="'+line(Array.from({length:181},(_,i)=>[lon,i-90]))+'"/>';
let dots = "";
for (let lat=-88; lat<=88; lat+=1.8) {
  const step = 1.8 / Math.max(.12,Math.cos(lat*rad));
  for (let lon=-180; lon<180; lon+=step) {
    const [x,y,z] = project(lon,lat);
    if (z > .015 && landAt(lon,lat)) {
      const radius = (.58 + .42*z).toFixed(2);
      dots += '<circle cx="'+x.toFixed(1)+'" cy="'+y.toFixed(1)+'" r="'+radius+'" opacity="'+(.40+.55*z).toFixed(2)+'"/>';
    }
  }
}
const svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 800"><defs><radialGradient id="o" cx="38%" cy="34%"><stop stop-color="#26312f"/><stop offset="1" stop-color="#131b1b"/></radialGradient><clipPath id="c"><circle cx="400" cy="400" r="324"/></clipPath></defs><circle cx="400" cy="400" r="324" fill="url(#o)" stroke="#58645c" stroke-width="1"/><g clip-path="url(#c)"><g fill="none" stroke="#7c8d80" opacity=".24" stroke-width=".7">'+grid+'</g><g fill="#d4a966">'+dots+'</g></g><circle cx="400" cy="400" r="331" fill="none" stroke="#a18c67" stroke-width=".7" opacity=".45" stroke-dasharray="2 6"/><ellipse cx="400" cy="400" rx="382" ry="126" transform="rotate(-25 400 400)" fill="none" stroke="#a18c67" stroke-width=".8" opacity=".55"/></svg>';
writeFileSync(new URL("../public/geographic-field.svg", import.meta.url), svg);
