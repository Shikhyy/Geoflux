"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { X, Plus } from "lucide-react";
import { terminalPageLabel, terminalCommands } from "@/lib/terminal-commands";

const storageKey = "geoflux-workspace-tabs";
function validPath(path: unknown): path is string {
  return typeof path === "string" && (terminalCommands.some(command => command.href === path) || /^\/events\/[a-zA-Z0-9_-]+$/.test(path));
}
export function WorkspaceTabs({ onAdd }: { onAdd: () => void }) {
  const pathname = usePathname();
  const router = useRouter();
  const [tabs, setTabs] = useState<string[]>([]);
  useEffect(() => {
    let active = true;
    Promise.resolve().then(() => {
      if (!active) return;
      let existing: string[] = [];
      try {
        const stored: unknown = JSON.parse(localStorage.getItem(storageKey) ?? "[]");
        if (Array.isArray(stored)) existing = [...new Set(stored.filter(validPath))];
      } catch { /* Start with the current workspace. */ }
      const next = [...new Set(["/dashboard", ...existing, ...(validPath(pathname) ? [pathname] : [])])].slice(-8);
      setTabs(next); localStorage.setItem(storageKey, JSON.stringify(next));
    });
    return () => { active = false; };
  }, [pathname]);
  function close(path: string) {
    const next = tabs.filter(tab => tab !== path);
    if (!next.length) return;
    setTabs(next); localStorage.setItem(storageKey, JSON.stringify(next));
    if (pathname === path) router.push(next.at(-1) ?? "/dashboard");
  }
  return <div className="workspace-tabs" aria-label="Open workspaces">
    <span className="tabs-label">WORKSPACES</span>
    {tabs.map(path => <div className={pathname === path ? "workspace-tab active" : "workspace-tab"} key={path}>
      <Link href={path} aria-current={pathname === path ? "page" : undefined}>{terminalPageLabel(path)}</Link>
      {tabs.length > 1 && <button onClick={() => close(path)} aria-label={`Close ${terminalPageLabel(path)} tab`}><X size={12}/></button>}
    </div>)}
    <button className="add-tab" onClick={onAdd} aria-label="Open another workspace"><Plus size={15}/></button>
  </div>;
}
