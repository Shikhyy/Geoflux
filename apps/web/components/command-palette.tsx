"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, Search, X } from "lucide-react";
import { navigation } from "@/lib/navigation";
import { apiRequest } from "@/lib/api";

type Entry = { label: string; href: string; section: string };

export function CommandPalette({ onClose, open }: { open: boolean; onClose: () => void }) {
  const [query, setQuery] = useState("");
  const [activeIndex, setActiveIndex] = useState(0);
  const [entities, setEntities] = useState<Entry[]>([]);
  const inputRef = useRef<HTMLInputElement>(null);
  const router = useRouter();
  const entries = useMemo<Entry[]>(() => navigation.flatMap((section) => section.items.map((item) => ({ ...item, section: section.title }))), []);
  const filtered = useMemo(() => {
    const normalized = query.trim().toLowerCase();
    if (!normalized) return entries.slice(0, 12);
    return [...entries, ...entities].filter((entry) => `${entry.label} ${entry.section} ${entry.href}`.toLowerCase().includes(normalized)).slice(0, 40);
  }, [entries, entities, query]);
  useEffect(() => {
    if (!open) return;
    let active = true;
    window.setTimeout(() => inputRef.current?.focus(), 0);
    Promise.allSettled([
      apiRequest<{ items: Array<{ id: string; title: string }> }>("/api/v1/assets"),
      apiRequest<{ items: Array<{ id: string; title: string }> }>("/api/v1/events"),
    ]).then(([assets, events]) => {
      if (!active) return;
      const matches: Entry[] = [];
      if (assets.status === "fulfilled") for (const asset of assets.value.items) matches.push({ label: `${asset.id} · ${asset.title}`, href: asset.id === "TCS" ? "/assets/tcs" : `/assets?q=${encodeURIComponent(asset.id)}`, section: "ASSET CATALOGUE" });
      if (events.status === "fulfilled") for (const event of events.value.items) matches.push({ label: event.title, href: `/events/${encodeURIComponent(event.id)}`, section: "EVENT SOURCE" });
      setEntities(matches);
    });
    return () => { active = false; };
  }, [open]);
  useEffect(() => {
    if (!open) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
      if (event.key === "ArrowDown") { event.preventDefault(); setActiveIndex((index) => Math.max(0, Math.min(index + 1, filtered.length - 1))); }
      if (event.key === "ArrowUp") { event.preventDefault(); setActiveIndex((index) => Math.max(index - 1, 0)); }
      if (event.key === "Enter" && filtered[activeIndex]) { router.push(filtered[activeIndex].href); onClose(); }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, filtered, activeIndex, onClose, router]);
  if (!open) return null;
  return <div className="command-overlay" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
    <div className="command-dialog" role="dialog" aria-modal="true" aria-label="GEOFLUX command palette">
      <div className="command-input-row"><Search size={16} /><input ref={inputRef} value={query} onChange={(event) => { setQuery(event.target.value); setActiveIndex(0); }} placeholder="Find a module, asset or event..." aria-label="Search GEOFLUX commands" /><button onClick={onClose} aria-label="Close command palette"><X size={15} /></button></div>
      <div className="command-results-label">SEARCH / {filtered.length} RESULTS</div>
      <div className="command-results">
        {filtered.map((entry, index) => <button key={entry.href} className={`command-result ${index === activeIndex ? "selected" : ""}`} onMouseEnter={() => setActiveIndex(index)} onClick={() => { router.push(entry.href); onClose(); }}><span><strong>{entry.label}</strong><small>{entry.section}</small></span><ArrowRight size={13} /></button>)}
        {!filtered.length && <div className="command-no-results">No matching modules, assets or events.</div>}
      </div>
      <div className="command-footer"><span>↑ ↓ NAVIGATE</span><span>ENTER OPEN</span><span>ESC CLOSE</span></div>
    </div>
  </div>;
}
