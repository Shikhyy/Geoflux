import { TerminalShell } from "@/components/terminal-shell";

export default function WorkspaceLayout({ children }: { children: React.ReactNode }) {
  return <TerminalShell>{children}</TerminalShell>;
}
