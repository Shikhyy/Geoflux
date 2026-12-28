import type { Metadata } from "next";
import { TerminalShell } from "@/components/terminal-shell";
import "./globals.css";

export const metadata: Metadata = {
  title: "GEOFLUX — Global Market Intelligence",
  description: "Evidence-linked market intelligence and five-factor trading research terminal.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body><TerminalShell>{children}</TerminalShell></body></html>;
}
