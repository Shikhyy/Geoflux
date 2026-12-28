import { OpportunityWorkspace } from "@/components/opportunity-workspace";
import DashboardPage from "@/components/dashboard-page";
import { TerminalHelp } from "@/components/terminal-help";
import { ChartStudio } from "@/components/chart-studio";
import { notFound } from "next/navigation";
import { navigation } from "@/lib/navigation";
import { DecisionWorkspace, BacktestStudio } from "@/components/decision-workspace";
import { WorldWorkspace } from "@/components/world-workspace";
import { AssetWorkspace } from "@/components/asset-workspace";
import { ContextWorkspace, EventDetail, WalletLookup } from "@/components/context-workspace";
import { AnalyticsWorkspace } from "@/components/analytics-workspace";
import { SupportWorkspace } from "@/components/support-workspace";
import { MacroMapWorkspace } from "@/components/macro-map-workspace";
import { QuantLabWorkspace } from "@/components/quant-lab-workspace";

type PageProps = { params: Promise<{ slug: string[] }> };

export default async function ModulePage({ params }: PageProps) {
  const { slug } = await params;
  const path = `/${slug.join("/")}`;
  if (path === "/terminal-help") return <TerminalHelp />;
  if (path === "/dashboard") return <DashboardPage />;
  if (path === "/chart-studio") return <ChartStudio />;
  if (path === "/defi-fees") return <ContextWorkspace key="defi-fees" module="defi-fees" />;
  if (slug[0] === "events" && slug.length === 2) return <EventDetail key={slug[1]} id={slug[1]} />;
  if (!navigation.some((section) => section.items.some((item) => item.href === path))) notFound();
  if (path === "/decision-lab") return <DecisionWorkspace />;
  if (path === "/backtest-studio") return <BacktestStudio />;
  if (path === "/quant-lab") return <QuantLabWorkspace />;
  if (path === "/assets") return <AssetWorkspace />;
  if (path === "/assets/tcs") return <AssetWorkspace overview />;
  if (path === "/events") return <div className="module-page"><div className="page-heading"><div><div className="eyebrow">READ THE MARKET</div><h1>Events</h1><p>Inspect source-backed discoveries and their explicitly supplied geographic references.</p></div></div><WorldWorkspace /></div>;
  if (path === "/macro-map") return <div className="module-page"><div className="page-heading"><div><div className="eyebrow">MACRO / COUNTRY LAYERS</div><h1>Macro Map</h1><p>Compare the latest annual World Bank indicator values available for each country.</p></div></div><MacroMapWorkspace /></div>;
  if (path === "/opportunities") return <OpportunityWorkspace />;
  if (path === "/support") return <SupportWorkspace />;
  if (path === "/onchain/wallets") return <WalletLookup />;
  if (["/indicators", "/correlations", "/seasonality"].includes(path)) {
    const kind = slug[0] as "indicators" | "correlations" | "seasonality";
    return <div className="module-page"><div className="page-heading"><div><div className="eyebrow">DATA & POSITIONING</div><h1>{kind[0].toUpperCase() + kind.slice(1)}</h1><p>Descriptive calculations from validated pre-holdout observations.</p></div></div><AnalyticsWorkspace kind={kind} />{kind === "indicators" && <ContextWorkspace key={kind} module={kind} />}</div>;
  }
  return <ContextWorkspace key={path} module={slug[slug.length - 1]} />;
}
