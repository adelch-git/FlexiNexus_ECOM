"use client";

import { useState } from "react";
import { AFFILIATE_NOTICE, fetchSuggestions } from "../lib/api";

const DEFAULT_QUERY =
  "Cadeau pour mon pere de 75 ans qui aime la peche et le caviar, budget 150\u20ac";

function formatError(message) {
  if (!message) return "Une erreur est survenue.";
  const lower = message.toLowerCase();
  if (lower.includes("quota") || lower.includes("limit")) {
    return "Quota Amazon atteint : reessayez dans quelques minutes.";
  }
  if (lower.includes("timeout")) {
    return "Le service met plus de temps que prevu. Reessayez.";
  }
  return message;
}

function Timings({ timings }) {
  if (!timings) return null;
  const entries = [
    timings.llm_ms != null && { label: "LLM", value: timings.llm_ms },
    timings.paapi_ms != null && { label: "PA-API", value: timings.paapi_ms },
    timings.total_ms != null && { label: "Total", value: timings.total_ms },
  ].filter(Boolean);
  if (!entries.length) return null;
  return (
    <p className="hint">
      {entries.map((entry, idx) => (
        <span key={entry.label}>
          {idx > 0 ? " · " : ""}
          {entry.label}: {Math.round(entry.value)} ms
        </span>
      ))}
    </p>
  );
}

export default function HomePage() {
  const [query, setQuery] = useState(DEFAULT_QUERY);
  const [mode, setMode] = useState("gift");
  const [pageSize, setPageSize] = useState(3);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [data, setData] = useState(null);

  async function handleSearch(e) {
    e.preventDefault();
    if (!query.trim()) {
      setError("Merci de decrire votre besoin.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const json = await fetchSuggestions({ query, mode, page_size: pageSize });
      setData(json);
    } catch (err) {
      setData(null);
      setError(formatError(err?.message));
    } finally {
      setLoading(false);
    }
  }

  return (
    <section>
      <form className="card" onSubmit={handleSearch}>
        <label className="label">Decrivez votre besoin</label>
        <textarea
          className="input"
          rows={3}
          value={query}
          placeholder="Cadeau pour..."
          onChange={(e) => setQuery(e.target.value)}
        />
        <div className="row">
          <div className="row-item">
            <label className="label">Mode</label>
            <select
              className="input"
              value={mode}
              onChange={(e) => setMode(e.target.value)}
            >
              <option value="personal">Personnel</option>
              <option value="gift">Cadeau</option>
            </select>
          </div>
          <div className="row-item">
            <label className="label">Nombre de suggestions</label>
            <input
              className="input"
              type="number"
              min={1}
              max={10}
              value={pageSize}
              onChange={(e) => setPageSize(Math.max(1, Math.min(10, Number(e.target.value) || 3)))}
            />
          </div>
          <div className="row-item end">
            <button className="button" type="submit" disabled={loading}>
              {loading ? "Recherche..." : "Rechercher"}
            </button>
          </div>
        </div>
        {error && <p className="error">{error}</p>}
        {!error && <Timings timings={data?.timings_ms} />}
      </form>

      {data?.items?.length ? (
        <div className="grid">
          {data.items.map((it) => (
            <article className="card" key={it.product.asin}>
              <div className="product">
                <div className="thumb">
                  {it.product.image ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img src={it.product.image} alt={it.product.title} />
                  ) : (
                    <div className="placeholder" />
                  )}
                </div>
                <div className="info">
                  <h3 className="title">
                    {it.product.url ? (
                      <a href={it.product.url} target="_blank" rel="noreferrer">
                        {it.product.title}
                      </a>
                    ) : (
                      it.product.title
                    )}
                  </h3>
                  {it.badges?.length ? (
                    <div className="badges">
                      {it.badges.slice(0, 3).map((b) => (
                        <span className="badge" key={b}>
                          {b}
                        </span>
                      ))}
                    </div>
                  ) : null}
                  <p className="meta">
                    {it.product.price != null ? (
                      <>
                        {it.product.price.toFixed(2)} {it.product.currency || ""}
                      </>
                    ) : (
                      <>Prix indisponible</>
                    )}
                    {" · Note: "}
                    {it.product.rating ?? "N/A"}
                  </p>
                  {it.bullets?.length ? (
                    <ul className="bullets">
                      {it.bullets.slice(0, 2).map((m, i) => (
                        <li key={i}>{m}</li>
                      ))}
                    </ul>
                  ) : (
                    <p className="reason">{it.reason}</p>
                  )}
                </div>
              </div>
            </article>
          ))}
        </div>
      ) : (
        !loading && !error && (
          <p className="hint">Aucune suggestion pour le moment. Essayez un autre besoin.</p>
        )
      )}

      {data?.gift_notes && <p className="hint">{data.gift_notes}</p>}
      {data?.note && <p className="hint">{data.note}</p>}
      <p className="hint">{AFFILIATE_NOTICE}</p>
    </section>
  );
}
