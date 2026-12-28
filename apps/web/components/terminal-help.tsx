import Link from "next/link";
import { terminalCommands } from "@/lib/terminal-commands";

export function TerminalHelp() {
  return <div className="module-page terminal-help">
    <div className="page-heading"><div><div className="eyebrow">TERMINAL / REFERENCE</div><h1>Function guide</h1><p>Enter a function code in the command line and press Enter.</p></div></div>
    <section className="terminal-panel"><div className="terminal-panel-head"><h2>Keyboard controls</h2></div>
      <div className="table-scroll"><table className="terminal-table"><thead><tr><th>Key</th><th>Action</th></tr></thead><tbody>
        {[["/", "Focus command line"], ["Ctrl / Cmd + K", "Search functions, assets and events"], ["↑ / ↓", "Navigate command suggestions"], ["Enter", "Open selected function"], ["Esc", "Dismiss search or menu"], ["F1–F4, F6–F7", "Open the functions shown in the shortcut bar"]].map(([key, action]) => <tr key={key}><td><kbd>{key}</kbd></td><td>{action}</td></tr>)}
      </tbody></table></div>
    </section>
    <section className="terminal-panel"><div className="terminal-panel-head"><h2>Function directory</h2></div>
      <div className="table-scroll"><table className="terminal-table"><thead><tr><th>Code</th><th>Function</th><th>Open</th></tr></thead><tbody>
        {terminalCommands.map(command => <tr key={command.code}><td><code>{command.code}</code></td><td>{command.label}</td><td><Link href={command.href}>Open →</Link></td></tr>)}
      </tbody></table></div>
    </section>
    <p className="detail-text">TCS and TCS DES open the TCS description. Commands navigate research views. All trading activity remains simulated.</p>
  </div>;
}
