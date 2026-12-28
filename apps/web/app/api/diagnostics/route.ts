import { API_BASE } from "@/lib/api";

export async function POST(request: Request) {
  try {
    const { kind, split } = await request.json() as { kind: string; split: string };
    if (kind !== "ablation" && kind !== "slippage") return Response.json({ detail: "Unknown diagnostic." }, { status: 422 });
    const response = await fetch(`${API_BASE}/api/v1/diagnostics/${kind}`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ split }), cache: "no-store",
    });
    return Response.json(await response.json(), { status: response.status });
  } catch {
    return Response.json({ detail: "Diagnostic service unavailable." }, { status: 503 });
  }
}
