import { API_BASE } from "@/lib/api";

export async function POST(request: Request) {
  try {
    const body: unknown = await request.json();
    const response = await fetch(`${API_BASE}/api/v1/backtests`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      cache: "no-store",
    });
    return Response.json(await response.json(), { status: response.status });
  } catch {
    return Response.json({ detail: "Simulation service unavailable." }, { status: 503 });
  }
}
