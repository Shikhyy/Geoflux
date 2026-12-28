"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Activity, Command, Menu, Search, X } from "lucide-react";
import { useEffect, useState } from "react";
import { CommandPalette } from "@/components/command-palette";
import { navigation } from "@/lib/navigation";
import { getDataStatus } from "@/lib/api";

export function TerminalShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [navOpen, setNavOpen] = useState(false);
  const [saved, setSaved] = useState<string[]>([]);
  const [dataMode, setDataMode] = useState("checking");
  useEffect(() => {
    const handleShortcut = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") { event.preventDefault(); setPaletteOpen(true); }
      if (event.key === "Escape") setNavOpen(false);
    };
    window.addEventListener("keydown", handleShortcut);
    getDataStatus().then((status) => setDataMode(status.data_mode));
    Promise.resolve().then(() => {
      try { setSaved(JSON.parse(localStorage.getItem("geoflux-saved-views") ?? "[]") as string[]); } catch { /* Empty local view list. */ }
    });
    return () => window.removeEventListener("keydown", handleShortcut);
  }, []);
  function saveView() {
    const next = saved.includes(pathname) ? saved.filter((path) => path !== pathname) : [...saved, pathname];
    setSaved(next);
    localStorage.setItem("geoflux-saved-views", JSON.stringify(next));
  }
  return <div className="terminal-root">
    {navOpen && <button className="nav-scrim" aria-label="Close navigation" onClick={() => setNavOpen(false)} />}
    <aside className={`sidebar ${navOpen ? "nav-open" : ""}`}>
      <div className="brand-row"><div className="brand-mark">G</div><div className="brand-copy"><div className="brand-name">GEOFLUX</div><div className="brand-subtitle">GLOBAL INTELLIGENCE</div></div>
        <button className="mobile-close icon-button" onClick={() => setNavOpen(false)} aria-label="Close navigation"><X size={16} /></button></div>
      <div className="workspace-switcher"><span className="status-dot status-muted" /><span>RESEARCH WORKSPACE</span><span className="workspace-mode">LOCAL</span></div>
      <nav className="nav-scroll" aria-label="Main navigation" onClick={() => setNavOpen(false)}>
        {saved.length > 0 && <div className="nav-section"><div className="nav-heading">SAVED VIEWS</div>{saved.map((path) => <Link className={`nav-item ${pathname === path ? "active" : ""}`} href={path} key={path}>{path === "/" ? "Dashboard" : path.slice(1).replaceAll("-", " ")}</Link>)}</div>}
        {navigation.map((section) => <div className="nav-section" key={section.title}><div className="nav-heading">{section.title}</div>
          {section.items.map((item) => {
            const active = pathname === item.href || (item.href !== "/" && pathname.startsWith(`${item.href}/`));
            return <Link href={item.href} key={item.href} aria-current={active ? "page" : undefined} className={`nav-item ${active ? "active" : ""}`}><span className="nav-item-label">{item.label}</span><span className={`phase-dot phase-${item.phase}`} title={`${item.phase} scope`} /></Link>;
          })}</div>)}
      </nav>
      <div className="sidebar-footer"><div className="source-health"><span className="status-dot status-muted" /> MARKET DATA / {dataMode.replaceAll("_", " ").toUpperCase()}</div><div className="sidebar-user"><div className="avatar">GV</div><div><strong>Local Researcher</strong><span>Local workspace</span></div></div></div>
    </aside>
    <div className="main-column">
      <header className="topbar">
        <button className="mobile-menu icon-button" onClick={() => setNavOpen(true)} aria-label="Open navigation" aria-expanded={navOpen}><Menu size={18} /></button>
        <div className="breadcrumb"><span>GEOFLUX</span><span className="breadcrumb-slash">/</span><strong>{pathname === "/" ? "DASHBOARD" : pathname.replaceAll("/", " / ").slice(1).toUpperCase()}</strong></div>
        <button className="command-trigger" aria-label="Open command search" onClick={() => setPaletteOpen(true)}><Search size={14} /><span>Search symbols, events, entities...</span><kbd><Command size={10} /> K</kbd></button>
        <button className="quiet-button save-view" onClick={saveView}>{saved.includes(pathname) ? "Unsave view" : "Save view"}</button>
      </header>
      <div className="ticker-strip"><div className="ticker-label"><Activity size={12} /> DATA</div><div className="ticker-empty">Market data · {dataMode.replaceAll("_", " ").toUpperCase()}</div><div className="ticker-clock">IST · ASIA/KOLKATA</div></div>
      <main className="workspace">{children}</main>
      <footer className="statusbar"><span><i className="status-dot status-muted" /> DATA MODE: {dataMode.replaceAll("_", " ").toUpperCase()}</span><span>MODE: LOCAL RESEARCH / SIMULATION ONLY</span><span>GEOFLUX V0.1</span></footer>
    </div>
    <CommandPalette open={paletteOpen} onClose={() => setPaletteOpen(false)} />
  </div>;
}
