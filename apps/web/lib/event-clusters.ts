type ClusterMember = {
  id: string;
  cluster_id?: string | null;
  location_type?: string;
  latitude?: number | null;
  longitude?: number | null;
};

// Keep distinct location roles and coordinates separate even within a story.
export function groupEventMarkers<T extends ClusterMember>(items: T[]): T[][] {
  const groups = new Map<string, T[]>();
  for (const item of items) {
    const key = JSON.stringify([
      item.cluster_id ?? item.id, item.location_type ?? "unknown",
      item.latitude ?? null, item.longitude ?? null,
    ]);
    const group = groups.get(key);
    if (group) group.push(item);
    else groups.set(key, [item]);
  }
  return [...groups.values()];
}

export type EventMapState =
  | "provider_not_connected"
  | "no_events"
  | "articles_without_locations"
  | "locations_available";

export function eventLocationState(
  mode: string,
  eventCount: number,
  locationCount: number,
): EventMapState {
  if (["not_connected", "provider_unavailable", "unavailable", "loading"].includes(mode)) {
    return "provider_not_connected";
  }
  if (eventCount === 0) return "no_events";
  return locationCount > 0 ? "locations_available" : "articles_without_locations";
}
