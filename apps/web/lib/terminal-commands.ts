import { navigation } from "./navigation";

export type TerminalCommand = { code: string; label: string; href: string; aliases: string[] };

const featured: TerminalCommand[] = [
  { code: "MON", label: "Market monitor", href: "/dashboard", aliases: ["dashboard", "home", "monitor"] },
  { code: "CHART", label: "Chart Studio", href: "/chart-studio", aliases: ["chart", "technical chart", "tcs chart"] },
  { code: "DES", label: "TCS security description", href: "/assets/tcs", aliases: ["tcs", "tcs equity", "tcs des", "description"] },
  { code: "DEC", label: "Decision Lab", href: "/decision-lab", aliases: ["decision", "factors"] },
  { code: "BT", label: "Backtest Studio", href: "/backtest-studio", aliases: ["backtest", "backtest studio"] },
  { code: "NEWS", label: "Event monitor", href: "/events", aliases: ["events", "event monitor"] },
  { code: "MAP", label: "World Pulse", href: "/macro-map", aliases: ["world pulse", "macro map"] },
  { code: "HELP", label: "Terminal command guide", href: "/terminal-help", aliases: ["help", "commands"] },
];

const moduleCodes: Record<string, string> = {
  "/macro-drivers": "MAC", "/market-regime": "REG", "/recaps": "RCP", "/calendar": "CAL",
  "/indicators": "IND", "/correlations": "COR", "/currency-strength": "FXS", "/cot": "COT",
  "/rates": "RATES", "/bonds": "BOND", "/seasonality": "SEAS", "/research": "RES",
  "/prediction-markets": "PRED", "/onchain": "CHAIN", "/onchain/flows": "FLOW",
  "/onchain/wallets": "WAL", "/onchain/stablecoins": "STBL", "/onchain/defi": "DEFI",
  "/defi-fees": "FEES",
  "/onchain/dex": "DEX", "/onchain/bridges": "BRG", "/onchain/contracts": "CON",
  "/quant-lab": "QL",
  "/opportunities": "OPP", "/assets": "ASSETS", "/support": "SUP",
};

export const terminalCommands: TerminalCommand[] = [
  ...featured,
  ...navigation.flatMap(section => section.items)
    .filter(item => !featured.some(command => command.href === item.href))
    .map(item => ({ code: moduleCodes[item.href] ?? "", label: item.label, href: item.href, aliases: [item.label.toLowerCase(), item.href.slice(1)] })),
];

export function findTerminalCommands(query: string): TerminalCommand[] {
  const normalized = query.trim().toLowerCase().replace(/\s+go$/, "").trim();
  if (!normalized) return featured;
  const exact = terminalCommands.filter(command => [command.code, command.label, ...command.aliases].some(value => value.toLowerCase() === normalized));
  if (exact.length) return exact;
  return terminalCommands.filter(command => [command.code, command.label, ...command.aliases].some(value => value.toLowerCase().includes(normalized)));
}

export function terminalPageLabel(path: string): string {
  return terminalCommands.find(command => command.href === path)?.label ?? (path.startsWith("/events/") ? "Event detail" : path.slice(1).replaceAll("-", " "));
}
