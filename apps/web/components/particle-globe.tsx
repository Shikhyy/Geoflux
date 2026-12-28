"use client";

import { Canvas, useFrame } from "@react-three/fiber";
import { useEffect, useMemo, useRef, useState, type MutableRefObject } from "react";
import * as THREE from "three";
import world from "world-atlas/countries-110m.json";
import { feature } from "topojson-client";
import type { Feature, MultiPolygon, Polygon } from "geojson";

// Natural Earth-derived world-atlas geometry is used as a low-resolution land mask.
// The generated point cloud is geographic; it is not random dots on a sphere.
function pointInRing(lon: number, lat: number, ring: number[][]): boolean {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const xi = ring[i][0], yi = ring[i][1];
    const xj = ring[j][0], yj = ring[j][1];
    const crosses = (yi > lat) !== (yj > lat) && lon < ((xj - xi) * (lat - yi)) / ((yj - yi) || 1e-12) + xi;
    if (crosses) inside = !inside;
  }
  return inside;
}

function isLand(lon: number, lat: number, polygons: number[][][][]): boolean {
  for (const polygon of polygons) {
    if (!polygon.length || !pointInRing(lon, lat, polygon[0])) continue;
    let inHole = false;
    for (let hole = 1; hole < polygon.length; hole++) {
      if (pointInRing(lon, lat, polygon[hole])) { inHole = true; break; }
    }
    if (!inHole) return true;
  }
  return false;
}

function geographicPoint(lon: number, lat: number, radius: number): [number, number, number] {
  const longitude = THREE.MathUtils.degToRad(lon);
  const latitude = THREE.MathUtils.degToRad(lat);
  return [
    radius * Math.cos(latitude) * Math.cos(longitude),
    radius * Math.sin(latitude),
    radius * Math.cos(latitude) * Math.sin(longitude),
  ];
}

function LandParticles() {
  const geometry = useMemo(() => {
    const topology = world as unknown as Parameters<typeof feature>[0];
    const object = (topology as { objects?: Record<string, unknown> }).objects?.countries;
    if (!object) return new THREE.BufferGeometry();
    const geo = feature(topology as never, object as never) as unknown as Feature<Polygon | MultiPolygon> | { features: Feature<Polygon | MultiPolygon>[] };
    const features = "features" in geo ? geo.features : [geo];
    const rings: number[][][][] = [];
    for (const item of features) {
      if (!item.geometry) continue;
      if (item.geometry.type === "Polygon") rings.push(item.geometry.coordinates as number[][][]);
      else if (item.geometry.type === "MultiPolygon") rings.push(...(item.geometry.coordinates as number[][][][]));
    }
    const positions: number[] = [];
    // A ~2.1 degree grid yields a crisp but light particle coastline/land silhouette.
    for (let lat = -78; lat <= 82; lat += 2.1) {
      for (let lon = -180; lon < 180; lon += 2.1) {
        if (isLand(lon, lat, rings)) positions.push(...geographicPoint(lon, lat, 1.006));
      }
    }
    const buffer = new THREE.BufferGeometry();
    buffer.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
    return buffer;
  }, []);
  return <points geometry={geometry}><pointsMaterial color="#B5B3A9" size={0.008} sizeAttenuation transparent opacity={0.78} depthWrite={false} /></points>;
}

function EventDot({ longitude, latitude, selected, onClick }: { longitude: number; latitude: number; selected?: boolean; onClick?: () => void }) {
  const position = geographicPoint(longitude, latitude, 1.025);
  return (
    <mesh position={position} onClick={onClick}>
      <sphereGeometry args={[selected ? 0.023 : 0.014, 10, 10]} />
      <meshBasicMaterial color={selected ? "#E6B566" : "#D47B57"} />
    </mesh>
  );
}

type View = { rotationX: number; rotationY: number; distance: number };

function GlobeScene({ events, selectedId, onSelect, view, reducedMotion }: {
  events: Array<{ id: string; longitude: number; latitude: number }>;
  selectedId?: string; onSelect?: (id: string) => void;
  view: MutableRefObject<View>; reducedMotion: boolean;
}) {
  const group = useRef<THREE.Group>(null);
  const autoRotation = useRef(0);
  useFrame(({ camera }, delta) => {
    if (!group.current) return;
    if (!reducedMotion) autoRotation.current += Math.min(delta, 0.05) * 0.025;
    group.current.rotation.x = view.current.rotationX;
    group.current.rotation.y = view.current.rotationY + autoRotation.current;
    camera.position.z = view.current.distance;
  });
  return (
    <group ref={group}>
      <mesh><sphereGeometry args={[1, 64, 64]} /><meshBasicMaterial color="#171A1E" /></mesh>
      <LandParticles />
      <mesh scale={1.035}><sphereGeometry args={[1, 48, 48]} /><meshBasicMaterial color="#A17C50" wireframe transparent opacity={0.045} /></mesh>
      {events.map((event) => <EventDot key={event.id} longitude={event.longitude} latitude={event.latitude} selected={event.id === selectedId} onClick={() => onSelect?.(event.id)} />)}
    </group>
  );
}

export function ParticleGlobe({ events = [], selectedId, onSelect }: { events?: Array<{ id: string; longitude: number; latitude: number }>; selectedId?: string; onSelect?: (id: string) => void }) {
  const view = useRef<View>({ rotationX: 0, rotationY: 0, distance: 2.85 });
  const pointer = useRef<{ x: number; y: number } | null>(null);
  const [reducedMotion, setReducedMotion] = useState(true);
  useEffect(() => {
    const query = window.matchMedia("(prefers-reduced-motion: reduce)");
    const update = () => setReducedMotion(query.matches);
    update();
    query.addEventListener("change", update);
    return () => query.removeEventListener("change", update);
  }, []);
  function zoom(change: number) {
    view.current.distance = Math.max(2.45, Math.min(5, view.current.distance + change));
  }
  return <div className="globe-canvas" tabIndex={0} role="region" aria-label="Interactive geographic globe. Use arrow keys to rotate and plus or minus to zoom."
    onPointerDown={(event) => { if (event.target instanceof HTMLCanvasElement) pointer.current = { x: event.clientX, y: event.clientY }; }}
    onPointerMove={(event) => {
      if (!pointer.current) return;
      view.current.rotationY += (event.clientX - pointer.current.x) * 0.008;
      view.current.rotationX = Math.max(-1.3, Math.min(1.3, view.current.rotationX + (event.clientY - pointer.current.y) * 0.008));
      pointer.current = { x: event.clientX, y: event.clientY };
    }}
    onPointerUp={() => { pointer.current = null; }} onPointerLeave={() => { pointer.current = null; }}
    onKeyDown={(event) => {
      if (["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "+", "-", "="].includes(event.key)) event.preventDefault();
      if (event.key === "ArrowLeft") view.current.rotationY -= 0.2;
      if (event.key === "ArrowRight") view.current.rotationY += 0.2;
      if (event.key === "ArrowUp") view.current.rotationX = Math.max(-1.3, view.current.rotationX - 0.2);
      if (event.key === "ArrowDown") view.current.rotationX = Math.min(1.3, view.current.rotationX + 0.2);
      if (event.key === "+" || event.key === "=") zoom(-0.2);
      if (event.key === "-") zoom(0.2);
    }}>
    <Canvas camera={{ position: [0, 0, 2.85], fov: 42 }} dpr={[1, 1.5]} fallback={<p>Globe rendering unavailable. Use the event list.</p>}>
      <GlobeScene events={events} selectedId={selectedId} onSelect={onSelect} view={view} reducedMotion={reducedMotion} />
    </Canvas>
    <div className="globe-controls"><button aria-label="Zoom in" onClick={() => zoom(-0.2)}>+</button><button aria-label="Zoom out" onClick={() => zoom(0.2)}>−</button><button onClick={() => { view.current = { rotationX: 0, rotationY: 0, distance: 2.85 }; }}>Reset</button></div>
  </div>;
}
