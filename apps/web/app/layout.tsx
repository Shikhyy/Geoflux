import type { Metadata } from "next";
import "./globals.css";
import "./visual-system.css";
import "./terminal-system.css";

export const metadata: Metadata = {
  title: "GEOFLUX — Global Market Intelligence",
  description: "A research terminal for global market context and reproducible TCS strategy simulation.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
