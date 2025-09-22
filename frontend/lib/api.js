export const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

async function parseError(res) {
  let detail = `HTTP ${res.status}`;
  try {
    const data = await res.json();
    if (data?.detail) {
      detail = data.detail;
    } else if (data?.message) {
      detail = data.message;
    }
  } catch (err) {
    const text = await res.text();
    if (text) detail = text;
  }
  return detail;
}

async function handle(res) {
  if (!res.ok) {
    const detail = await parseError(res);
    throw new Error(detail);
  }
  return res.json();
}

export async function fetchHealth() {
  const res = await fetch(`${API_BASE}/healthz`, { cache: "no-store" });
  return handle(res);
}

export async function fetchSuggestions({ query, mode = "personal", page_size = 3, ...rest } = {}) {
  const body = { query, mode, page_size, ...rest };
  const res = await fetch(`${API_BASE}/api/v1/suggestions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return handle(res);
}

export const AFFILIATE_NOTICE = "Nos liens sont affiliés Amazon : nous pouvons recevoir une commission.";
