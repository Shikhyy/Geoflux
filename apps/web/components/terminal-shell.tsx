"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Bookmark, ChevronDown, Menu, Search, X } from "lucide-react";
import { BrandMark } from "@/components/brand-mark";
import { CommandPalette } from "@/components/command-palette";
import { TerminalCommandLine } from "@/components/terminal-command-line";
import { WorkspaceTabs } from "@/components/workspace-tabs";
import { MarketTape } from "@/components/market-tape";
import { navigation } from "@/lib/navigation";
import { getDataStatus } from "@/lib/api";

const functions = [
  ["F1", "Help", "/terminal-help"], ["F2", "Monitor", "/dashboard"],
  ["F3", "Decision", "/decision-lab"], ["F4", "Backtest", "/backtest-studio"],
  ["F6", "Events", "/events"], ["F7", "World map", "/macro-map"],
] as const;

export function TerminalShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [navOpen, setNavOpen] = useState(false);
  const [saved, setSaved] = useState<string[]>([]);
  const [dataMode, setDataMode] = useState("checking");
  const [clock, setClock] = useState("—");
  useEffect(() => {
    const handleShortcut = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") { event.preventDefault(); setPaletteOpen(true); }
      if (event.key === "Escape") { setNavOpen(false); setPaletteOpen(false); }
      const target = functions.find(([key]) => key === event.key);
      if (target && !event.ctrlKey && !event.metaKey && !event.altKey) { event.preventDefault(); setNavOpen(false); router.push(target[2]); }
    };
    const updateClock = () => setClock(new Intl.DateTimeFormat("en-GB", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false }).format(new Date()));
    window.addEventListener("keydown", handleShortcut);
    updateClock();
    const timer = window.setInterval(updateClock, 1000);
    getDataStatus().then(status => setDataMode(status.data_mode));
    Promise.resolve().then(() => {
      try {
        const stored: unknown = JSON.parse(localStorage.getItem("geoflux-saved-views") ?? "[]");
        if (Array.isArray(stored)) setSaved(stored.filter((path): path is string => typeof path === "string" && navigation.some(section => section.items.some(item => item.href === path))));
      } catch { /* Start with an empty saved-view list. */ }
    });
    return () => { window.removeEventListener("keydown", handleShortcut); window.clearInterval(timer); };
  }, [router]);
  function saveView() {
    const next = saved.includes(pathname) ? saved.filter(path => path !== pathname) : [...saved, pathname];
    setSaved(next); localStorage.setItem("geoflux-saved-views", JSON.stringify(next));
  }
  return <div className="terminal-root terminal-mode">
    {navOpen && <>
      <button className="terminal-scrim" aria-label="Close function menu" onClick={() => setNavOpen(false)} />
      <aside className="terminal-menu" aria-label="Function menu">
        <div className="terminal-menu-head"><strong>Function directory</strong><button onClick={() => setNavOpen(false)} aria-label="Close function menu"><X size={17}/></button></div>
        <nav aria-label="All terminal functions" onClick={() => setNavOpen(false)}>
          {saved.length > 0 && <div className="directory-group"><h2>Saved views</h2>{saved.map(path => <Link key={path} href={path}>{navigation.flatMap(section => section.items).find(item => item.href === path)?.label ?? path}</Link>)}</div>}
          {[...navigation.filter(section => section.title === "ACT"), ...navigation.filter(section => section.title !== "ACT")].map(section =>
            <details className="directory-group" key={section.title} open={section.title === "ACT" || section.items.some(item => pathname === item.href) || undefined}>
              <summary>{section.title === "ACT" ? "Workspace" : section.title}<ChevronDown size={13}/></summary>
              {section.items.map(item => <Link key={item.href} href={item.href} aria-current={pathname === item.href ? "page" : undefined}>{item.label}</Link>)}
            </details>)}
          <Link href="/terminal-help" className="directory-help">Command guide →</Link>
        </nav>
      </aside>
    </>}
    <div className="terminal-body">
      <header className="terminal-command-bar">
        <Link href="/" className="terminal-brand" aria-label="GEOFLUX landing page"><BrandMark size={28}/><strong>GEOFLUX</strong></Link>
        <button className="terminal-menu-button" onClick={() => setNavOpen(!navOpen)} aria-expanded={navOpen}><Menu size={15}/> Menu</button>
        <TerminalCommandLine />
        <button className="terminal-icon-control" onClick={() => setPaletteOpen(true)} title="Search functions, assets and events (Ctrl/Cmd K)" aria-label="Open command search"><Search size={16}/></button>
        <button className="terminal-icon-control" onClick={saveView} title={saved.includes(pathname) ? "Remove saved view" : "Save view"} aria-label={saved.includes(pathname) ? "Remove saved view" : "Save view"} aria-pressed={saved.includes(pathname)}><Bookmark size={16} fill={saved.includes(pathname) ? "currentColor" : "none"}/></button>
        <div className="terminal-clock"><span>IST</span> {clock}</div>
      </header>
      <div className="function-strip" aria-label="Function shortcuts">
        {functions.map(([key, label, href]) => <Link key={key} href={href} className={pathname === href ? "active" : ""}><kbd>{key}</kbd> {label}</Link>)}
        <span className="function-strip-status"><i className="status-dot status-warn"/> {dataMode.replaceAll("_", " ").toUpperCase()}</span>
      </div>
      <MarketTape />
      <WorkspaceTabs onAdd={() => setPaletteOpen(true)} />
      <main className="terminal-content">{children}</main>
      <footer className="terminal-status"><span>GEOFLUX / RESEARCH TERMINAL</span><span>SIMULATION ONLY</span><Link href="/terminal-help">F1 · Function guide</Link></footer>
    </div>
    <CommandPalette open={paletteOpen} onClose={() => setPaletteOpen(false)} />
  </div>;
}
