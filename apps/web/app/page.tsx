import Link from "next/link";
import { Database, Globe2, Layers3 } from "lucide-react";
import { Panel } from "@/components/panel";
import { WorldWorkspace } from "@/components/world-workspace";
import { DashboardDecision } from "@/components/dashboard-decision";
import { getDataStatus } from "@/lib/api";

export default async function DashboardPage() {
  const dataStatus = await getDataStatus();
  return <div className="dashboard-page">
    <div className="page-heading">
      <div><div className="eyebrow">GLOBAL WORKSPACE / 01</div><h1>Market overview</h1><p>Explore source observations, exposures and simulated decisions.</p></div>
      <div className="heading-actions"><span className="data-mode-pill"><i className="status-dot status-muted" /> {dataStatus.data_mode.replaceAll("_", " ").toUpperCase()}</span><Link href="/assets" className="quiet-button">Open watchlist →</Link></div>
    </div>
    <div className="system-banner"><div className="banner-icon"><Database size={15} /></div><div><strong>{dataStatus.message}</strong><span>{dataStatus.coverage_start && dataStatus.coverage_end ? `Coverage ${dataStatus.coverage_start} — ${dataStatus.coverage_end}` : "Inspect source status before using observations."}</span></div><span className="banner-tag">{dataStatus.data_mode === "synthetic" ? "SYNTHETIC FIXTURE" : "DATA STATUS"}</span></div>
    <div className="dashboard-grid">
      <WorldWorkspace compact />
      <DashboardDecision />
      <Panel title="Research workspaces" eyebrow="QUICK ACCESS">
        <div className="gate-list">
          <Link href="/backtest-studio"><span><Layers3 size={13} /> Backtest Studio</span><b>OPEN →</b></Link>
          <Link href="/assets/tcs"><span><Database size={13} /> TCS asset overview</span><b>OPEN →</b></Link>
          <Link href="/events"><span><Globe2 size={13} /> Event stream</span><b>OPEN →</b></Link>
          <Link href="/support"><span><Database size={13} /> Source health</span><b>OPEN →</b></Link>
        </div>
      </Panel>
    </div>
    <div className="disclaimer-line">RESEARCH AND HISTORICAL SIMULATION ONLY · NO REAL-MONEY EXECUTION</div>
  </div>;
}
