// Authenticated VYBE -> Render ML gateway. Never expose the Render service token in the browser.
const ACTIONS = {
  metrics: { path: "/metrics", method: "POST" },
  segment: { path: "/segment", method: "POST" },
  predictResponse: { path: "/predict-response", method: "POST" },
  predictRevenue: { path: "/predict-revenue", method: "POST" },
};

export default async (req) => {
  if (req.method !== "POST") return Response.json({ error: "Method not allowed" }, { status: 405 });
  const supabaseUrl = process.env.SUPABASE_URL;
  const supabaseKey = process.env.SUPABASE_PUBLISHABLE_KEY || process.env.SUPABASE_ANON_KEY;
  const mlUrl = process.env.ML_API_URL;
  const mlToken = process.env.ML_SERVICE_TOKEN;
  if (!supabaseUrl || !supabaseKey) return Response.json({ error: "Supabase authentication is not configured on Netlify." }, { status: 500 });
  if (!mlUrl || !mlToken) return Response.json({ error: "Set ML_API_URL and ML_SERVICE_TOKEN in Netlify environment variables." }, { status: 503 });
  const authHeader = req.headers.get("authorization") || "";
  const token = authHeader.startsWith("Bearer ") ? authHeader.slice(7) : "";
  if (!token) return Response.json({ error: "Sign in is required to use ML features." }, { status: 401 });
  try {
    const verified = await fetch(`${supabaseUrl.replace(/\/$/, "")}/auth/v1/user`, {
      headers: { apikey: supabaseKey, Authorization: `Bearer ${token}` }
    });
    if (!verified.ok) return Response.json({ error: "Your session is invalid or expired. Please sign in again." }, { status: 401 });
    const raw = await req.text();
    if (new TextEncoder().encode(raw).length > 500_000) return Response.json({ error: "ML request is too large (500 KB maximum)." }, { status: 413 });
    let body;
    try { body = JSON.parse(raw); } catch { return Response.json({ error: "Request body must be valid JSON." }, { status: 400 }); }
    const action = ACTIONS[body?.action];
    if (!action) return Response.json({ error: "Unknown ML action." }, { status: 400 });
    const upstream = await fetch(`${mlUrl.replace(/\/$/, "")}${action.path}`, {
      method: action.method,
      headers: { "Content-Type": "application/json", "X-ML-Service-Token": mlToken },
      body: JSON.stringify(body.payload || {})
    });
    const result = await upstream.json().catch(() => ({ detail: "ML service returned an invalid response." }));
    if (!upstream.ok) return Response.json({ error: result.detail || result.error || "ML service request failed." }, { status: upstream.status });
    return Response.json(result);
  } catch (error) {
    return Response.json({ error: error.message || "Could not reach the ML service." }, { status: 502 });
  }
};
