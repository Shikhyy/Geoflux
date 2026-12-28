export type NavItem = { label: string; href: string; phase: "core" | "context" | "extension" };
export type NavSection = { title: string; items: NavItem[] };

export const navigation: NavSection[] = [
  {
    title: "READ THE MARKET",
    items: [
      { label: "Macro Drivers", href: "/macro-drivers", phase: "context" },
      { label: "Market Regime", href: "/market-regime", phase: "context" },
      { label: "Recaps", href: "/recaps", phase: "extension" },
      { label: "Events", href: "/events", phase: "context" },
      { label: "Macro Map", href: "/macro-map", phase: "context" },
    ],
  },
  {
    title: "DATA & POSITIONING",
    items: [
      { label: "Calendar", href: "/calendar", phase: "context" },
      { label: "Indicators", href: "/indicators", phase: "context" },
      { label: "Asset Overview", href: "/assets/tcs", phase: "core" },
      { label: "Correlations", href: "/correlations", phase: "context" },
      { label: "Currency Strength", href: "/currency-strength", phase: "extension" },
      { label: "COT Positioning", href: "/cot", phase: "extension" },
      { label: "Interest Rates", href: "/rates", phase: "extension" },
      { label: "Bonds", href: "/bonds", phase: "extension" },
      { label: "Seasonality", href: "/seasonality", phase: "extension" },
    ],
  },
  {
    title: "RESEARCH & EXPECTATIONS",
    items: [
      { label: "Bank Research", href: "/research", phase: "extension" },
      { label: "Prediction Markets", href: "/prediction-markets", phase: "extension" },
    ],
  },
  {
    title: "ON-CHAIN INTELLIGENCE",
    items: [
      { label: "Chain Overview", href: "/onchain", phase: "extension" },
      { label: "Capital Flows", href: "/onchain/flows", phase: "extension" },
      { label: "Wallet Intelligence", href: "/onchain/wallets", phase: "extension" },
      { label: "Stablecoins", href: "/onchain/stablecoins", phase: "extension" },
      { label: "DeFi Protocols", href: "/onchain/defi", phase: "extension" },
      { label: "DeFi Fees", href: "/defi-fees", phase: "extension" },
      { label: "DEX Liquidity", href: "/onchain/dex", phase: "extension" },
      { label: "Bridges", href: "/onchain/bridges", phase: "extension" },
      { label: "Contract Intelligence", href: "/onchain/contracts", phase: "extension" },
    ],
  },
  {
    title: "ACT",
    items: [
      { label: "Dashboard", href: "/dashboard", phase: "core" },
      { label: "Chart Studio", href: "/chart-studio", phase: "core" },
      { label: "Decision Lab", href: "/decision-lab", phase: "core" },
      { label: "Backtest Studio", href: "/backtest-studio", phase: "core" },
      { label: "Quant Lab", href: "/quant-lab", phase: "extension" },
      { label: "Opportunities", href: "/opportunities", phase: "core" },
      { label: "Assets", href: "/assets", phase: "core" },
      { label: "Support", href: "/support", phase: "core" },
    ],
  },
];
