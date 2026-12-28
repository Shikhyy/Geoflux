"use client";

import { ArrowDown, ArrowUp, GripVertical, Maximize2, Minimize2 } from "lucide-react";
import type { PanelId } from "@/lib/dock-layout";

export function DockPanel({ id, order, editing, focused, onFocus, onMove, children }: {
  id: PanelId; order: PanelId[]; editing: boolean; focused: boolean;
  onFocus: () => void; onMove: (from: PanelId, to: PanelId) => void; children: React.ReactNode;
}) {
  const index = order.indexOf(id);
  return <section className={`terminal-panel dock-panel ${focused ? "dock-focused" : ""}`} style={{ order: index }}
    onDragOver={event => { if (editing) event.preventDefault(); }}
    onDrop={event => {
      if (!editing) return;
      event.preventDefault();
      const source = event.dataTransfer.getData("text/plain") as PanelId;
      if (order.includes(source)) onMove(source, id);
    }}>
    <div className="dock-controls">
      {editing && <>
        <span className="dock-grip" draggable title="Drag to reorder" onDragStart={event => event.dataTransfer.setData("text/plain", id)}><GripVertical size={14}/></span>
        <button disabled={index === 0} aria-label={`Move ${id} earlier`} onClick={() => onMove(id, order[index - 1])}><ArrowUp size={13}/></button>
        <button disabled={index === order.length - 1} aria-label={`Move ${id} later`} onClick={() => onMove(id, order[index + 1])}><ArrowDown size={13}/></button>
      </>}
      <button onClick={onFocus} aria-label={focused ? `Restore ${id} panel` : `Expand ${id} panel`} title={focused ? "Restore panel" : "Expand panel"}>{focused ? <Minimize2 size={13}/> : <Maximize2 size={13}/>}</button>
    </div>
    {children}
  </section>;
}
