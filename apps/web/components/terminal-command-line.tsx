"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { findTerminalCommands } from "@/lib/terminal-commands";

export function TerminalCommandLine() {
  const router = useRouter();
  const input = useRef<HTMLInputElement>(null);
  const [query, setQuery] = useState("");
  const [focused, setFocused] = useState(false);
  const [selected, setSelected] = useState(0);
  const [history, setHistory] = useState<string[]>([]);
  const [historyIndex, setHistoryIndex] = useState(-1);
  const matches = findTerminalCommands(query);
  useEffect(() => {
    const focus = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement | null;
      if (event.key === "/" && !event.metaKey && !event.ctrlKey && !target?.closest("input, textarea, select, [contenteditable=true]")) {
        event.preventDefault(); input.current?.focus();
      }
    };
    window.addEventListener("keydown", focus);
    return () => window.removeEventListener("keydown", focus);
  }, []);
  function launch(href: string, command: string) {
    setHistory(previous => [command, ...previous.filter(item => item !== command)].slice(0, 20));
    setHistoryIndex(-1); setQuery(""); setFocused(false); input.current?.blur(); router.push(href);
  }
  return <div className="terminal-command-line">
    <span className="command-prompt" aria-hidden="true">›</span>
    <input ref={input} value={query} role="combobox" aria-autocomplete="list"
      aria-label="Terminal command" placeholder="Enter function or symbol" autoComplete="off"
      aria-expanded={focused && !!query.trim()}
      aria-controls={focused && query.trim() ? "terminal-command-results" : undefined}
      aria-activedescendant={focused && query.trim() && matches[selected] ? `terminal-option-${selected}` : undefined}
      onFocus={() => setFocused(true)} onBlur={() => setFocused(false)}
      onChange={event => { setQuery(event.target.value); setSelected(0); setHistoryIndex(-1); }}
      onKeyDown={event => {
        if (event.key === "Escape") { setFocused(false); input.current?.blur(); }
        if (event.key === "Enter") {
          event.preventDefault();
          if (query.trim() && matches[selected]) launch(matches[selected].href, query.trim().toUpperCase());
        }
        if (event.key === "ArrowDown" && query && matches.length) { event.preventDefault(); setSelected(i => Math.min(i + 1, Math.min(matches.length, 8) - 1)); }
        if (event.key === "ArrowUp") {
          event.preventDefault();
          if (query && selected > 0) setSelected(i => i - 1);
          else if (history.length) {
            const next = Math.min(historyIndex + 1, history.length - 1);
            setHistoryIndex(next); setQuery(history[next]); setSelected(0);
          }
        }
      }} />
    <kbd>/</kbd>
    {focused && query.trim() && <div id="terminal-command-results" className="terminal-command-results" role="listbox" aria-label="Command suggestions">
      {matches.length ? matches.slice(0, 8).map((command, index) => <button key={command.href} id={`terminal-option-${index}`} role="option" aria-selected={selected === index} className={selected === index ? "selected" : ""}
        onMouseDown={event => event.preventDefault()} onClick={() => launch(command.href, command.code)}>
        <b>{command.code}</b><span>{command.label}</span><small>GO ↵</small>
      </button>) : <div className="command-missing">Unknown function. Open HELP for available commands.</div>}
    </div>}
  </div>;
}
