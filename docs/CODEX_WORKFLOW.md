# Codex Workflow and Workstream Prompts

Codex reads repository guidance from `AGENTS.md` before working. Keep the root file concise and put long, task-specific instructions in `docs/` and `prompts/`.

Recommended operating procedure:

1. Open the repository root in Codex.
2. Ask Codex to summarize the loaded project rules and the five-factor competition boundary.
3. Paste `prompts/00_MASTER_ORCHESTRATOR.md`.
4. Run one numbered prompt at a time; inspect its diff and tests before continuing.
5. Keep one owner per workstream and integrate through the API contracts.
6. At every milestone, require a truthful completion report with commands and test results.

The prompts are deliberately specific. They do not authorize Codex to invent data, report performance from the synthetic fixture, expand the five-factor core, or add real-money capabilities.

Official reference: https://learn.chatgpt.com/docs/agent-configuration/agents-md
