"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { apiRequest, factorLabels, formatNumber, type LatestDecision } from "@/lib/api";
import { Panel } from "@/components/panel";

export function DashboardDecision() {
  const [latest, setLatest] = useState<LatestDecision | null>(null);
  useEffect(() => {
    let active = true;
    apiRequest<LatestDecision>("/api/v1/decision/latest").then((result) => { if (active) setLatest(result); }).catch(() => {});
    return () => { active = false; };
  }, []);
  const decision = latest?.decision;
  return <Panel title="Decision Lab" eyebrow="DUMROO PROBLEM 1 / FIVE FACTORS" action={<span className="status-label">SIMULATION ONLY</span>}>
    <div className="decision-empty"><strong>{decision ? `${decision.action} · ${decision.date}` : "Decision unavailable"}</strong>
      <p>{latest?.data_mode === "synthetic" ? "SYNTHETIC FIXTURE · Demonstration only" : decision ? `Score ${formatNumber(decision.score, 3)}` : "A validated simulation run is required."}</p>
      <div className="factor-preview">{Object.entries(factorLabels).map(([key, label], index) => <div key={key}><span>{String(index + 1).padStart(2, "0")}</span><label>{label}</label><b>{formatNumber(decision?.factors[key], 3)}</b></div>)}</div>
    </div><Link href="/decision-lab" className="quiet-button">Inspect decision receipt →</Link>
  </Panel>;
}
