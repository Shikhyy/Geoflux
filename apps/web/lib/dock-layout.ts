export const panelIds = ["price", "decision", "observations", "events"] as const;
export type PanelId = typeof panelIds[number];
export type DockLayout = { order: PanelId[]; split: number };
export const defaultLayout: DockLayout = { order: [...panelIds], split: 67 };

export function parseDockLayout(value: unknown): DockLayout {
  if (!value || typeof value !== "object") return { ...defaultLayout, order: [...panelIds] };
  const candidate = value as { order?: unknown; split?: unknown };
  const order = Array.isArray(candidate.order) ? [...new Set(candidate.order.filter((id): id is PanelId => panelIds.includes(id as PanelId)))] : [];
  return {
    order: [...order, ...panelIds.filter(id => !order.includes(id))],
    split: typeof candidate.split === "number" && Number.isFinite(candidate.split) ? Math.min(75, Math.max(40, candidate.split)) : 67,
  };
}

export function movePanel(order: PanelId[], from: PanelId, to: PanelId): PanelId[] {
  const next = [...order];
  const source = next.indexOf(from), target = next.indexOf(to);
  if (source < 0 || target < 0 || source === target) return next;
  next.splice(source, 1); next.splice(target, 0, from);
  return next;
}
