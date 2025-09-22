"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { AFFILIATE_NOTICE, API_BASE, fetchSuggestions } from "../../lib/api";

const DEFAULT_MODE = "gift";
const MIN_RESULTS = 1;
const MAX_RESULTS = 10;

function formatMicroError(error) {
  if (!error) return "";
  if (error === "not-allowed") {
    return "Accès au micro refusé : autorisez l'utilisation du micro dans votre navigateur.";
  }
  if (error === "no-speech") {
    return "Aucun signal vocal détecté, réessayez en parlant clairement.";
  }
  if (error === "aborted") {
    return "Capture interrompue.";
  }
  return `Erreur micro: ${error}`;
}

export default function VoicePage() {
  const [query, setQuery] = useState("");
  const [mode, setMode] = useState(DEFAULT_MODE);
  const [pageSize, setPageSize] = useState(3);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [speechError, setSpeechError] = useState("");
  const [listening, setListening] = useState(false);
  const [interimTranscript, setInterimTranscript] = useState("");
  const [data, setData] = useState(null);

  const recognitionRef = useRef(null);
  const finalTranscriptRef = useRef("");

  const supportsSpeech = useMemo(() => {
    if (typeof window === "undefined") {
      return false;
    }
    return "SpeechRecognition" in window || "webkitSpeechRecognition" in window;
  }, []);

  const performSearch = useCallback(
    async (rawText) => {
      const text = (rawText ?? "").trim();
      if (!text) {
        setError("Merci de décrire votre besoin.");
        return;
      }
      setLoading(true);
      setError("");
      try {
        const result = await fetchSuggestions({
          query: text,
          mode,
          page_size: pageSize,
        });
        setData(result);
      } catch (err) {
        setData(null);
        setError(err?.message || "Une erreur est survenue.");
      } finally {
        setLoading(false);
      }
    },
    [mode, pageSize]
  );

  const handleSubmit = useCallback(
    async (event) => {
      if (event) {
        event.preventDefault();
      }
      await performSearch(query);
    },
    [performSearch, query]
  );

  const handleVoiceFinal = useCallback(
    (text) => {
      const cleaned = text.trim();
      if (!cleaned) {
        return;
      }
      setQuery(cleaned);
      performSearch(cleaned);
    },
    [performSearch]
  );

  useEffect(() => {
    if (!supportsSpeech || typeof window === "undefined") {
      return undefined;
    }
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    const recognition = new Recognition();
    recognition.lang = (navigator.language || "fr-FR").startsWith("fr") ? "fr-FR" : navigator.language || "en-US";
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;

    recognition.onstart = () => {
      setListening(true);
      setSpeechError("");
      setInterimTranscript("");
      finalTranscriptRef.current = "";
    };

    recognition.onresult = (event) => {
      let interim = "";
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const result = event.results[i];
        const transcript = result[0]?.transcript ?? "";
        if (result.isFinal) {
          finalTranscriptRef.current = `${finalTranscriptRef.current} ${transcript}`.trim();
        } else {
          interim += transcript;
        }
      }
      setInterimTranscript(interim.trim());
    };

    recognition.onerror = (event) => {
      setListening(false);
      setInterimTranscript("");
      const formatted = formatMicroError(event.error);
      if (formatted) {
        setSpeechError(formatted);
      }
    };

    recognition.onend = () => {
      setListening(false);
      setInterimTranscript("");
      const finalText = finalTranscriptRef.current.trim();
      if (finalText) {
        finalTranscriptRef.current = "";
        handleVoiceFinal(finalText);
      }
    };

    recognitionRef.current = recognition;

    return () => {
      recognition.onstart = null;
      recognition.onresult = null;
      recognition.onerror = null;
      recognition.onend = null;
      try {
        recognition.stop();
      } catch (err) {
        // ignore stop errors on cleanup
      }
    };
  }, [handleVoiceFinal, supportsSpeech]);

  const toggleListening = useCallback(() => {
    const recognition = recognitionRef.current;
    if (!recognition) {
      return;
    }
    try {
      recognition.stop();
    } catch (err) {
      // ignore, safe to proceed
    }
    finalTranscriptRef.current = "";
    setSpeechError("");
    try {
      recognition.start();
    } catch (err) {
      setSpeechError(formatMicroError(err?.message || err?.name || "start"));
    }
  }, []);

  const renderedItems = data?.items ?? [];

  return (
    <section className="voice-page">
      <header className="card">
        <h1>Assistant vocal Gift Genie</h1>
        <p className="hint">
          Appuyez sur "Parler" puis formulez votre besoin. Le moteur contactera
          l&apos;API <code>{`${API_BASE}/api/v1/suggestions`}</code> et affichera les résultats
          enrichis.
        </p>
        {!supportsSpeech && (
          <p className="error">
            Votre navigateur ne supporte pas l&apos;API Web Speech. Utilisez Chrome ou
            Edge sur desktop, ou testez la version statique (voir README).
          </p>
        )}
        {speechError && <p className="error">{speechError}</p>}
        <div className="voice-controls">
          <button
            type="button"
            className="button"
            onClick={toggleListening}
            disabled={!supportsSpeech || listening || loading}
          >
            {listening ? "🎙️ Écoute en cours..." : "🎤 Parler"}
          </button>
          <div className="voice-status">
            <label className="label" htmlFor="mode">
              Mode
            </label>
            <select
              id="mode"
              className="input"
              value={mode}
              onChange={(event) => setMode(event.target.value)}
              disabled={loading}
            >
              <option value="personal">Personnel</option>
              <option value="gift">Cadeau</option>
            </select>
          </div>
          <div className="voice-status">
            <label className="label" htmlFor="results">
              Nombre de suggestions
            </label>
            <input
              id="results"
              className="input"
              type="number"
              min={MIN_RESULTS}
              max={MAX_RESULTS}
              value={pageSize}
              disabled={loading}
              onChange={(event) => {
                const value = Number(event.target.value) || MIN_RESULTS;
                const clamped = Math.max(MIN_RESULTS, Math.min(MAX_RESULTS, value));
                setPageSize(clamped);
              }}
            />
          </div>
        </div>
        <form className="voice-form" onSubmit={handleSubmit}>
          <label className="label" htmlFor="query">
            Requête reconnue
          </label>
          <textarea
            id="query"
            className="input"
            rows={3}
            placeholder="Décrivez votre besoin ou utilisez le micro..."
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
          {interimTranscript && (
            <p className="hint">
              Interprétation en cours: <em>{interimTranscript}</em>
            </p>
          )}
          <div className="voice-actions">
            <button className="button" type="submit" disabled={loading}>
              {loading ? "Analyse..." : "Analyser la requête"}
            </button>
          </div>
        </form>
        {error && <p className="error">{error}</p>}
        {!error && data?.timings_ms && (
          <p className="hint">
            {data.timings_ms.llm_ms != null && `LLM: ${Math.round(data.timings_ms.llm_ms)} ms · `}
            {data.timings_ms.paapi_ms != null && `PA-API: ${Math.round(data.timings_ms.paapi_ms)} ms · `}
            {data.timings_ms.price_ms != null && `Prix: ${Math.round(data.timings_ms.price_ms)} ms · `}
            {data.timings_ms.total_ms != null && `Total: ${Math.round(data.timings_ms.total_ms)} ms`}
          </p>
        )}
      </header>

      {renderedItems.length ? (
        <div className="grid">
          {renderedItems.map((item) => (
            <article className="card" key={item.product.asin}>
              <div className="product">
                <div className="thumb">
                  {item.product.image ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img src={item.product.image} alt={item.product.title} />
                  ) : (
                    <div className="placeholder" />
                  )}
                </div>
                <div className="info">
                  <h3 className="title">
                    {item.product.url ? (
                      <a href={item.product.url} target="_blank" rel="noreferrer">
                        {item.product.title}
                      </a>
                    ) : (
                      item.product.title
                    )}
                  </h3>
                  {item.badges?.length ? (
                    <div className="badges">
                      {item.badges.slice(0, 3).map((badge) => (
                        <span className="badge" key={badge}>
                          {badge}
                        </span>
                      ))}
                    </div>
                  ) : null}
                  <p className="meta">
                    {item.product.price != null ? (
                      <>
                        {item.product.price.toFixed(2)} {item.product.currency || ""}
                      </>
                    ) : (
                      <>Prix indisponible</>
                    )}
                    {" · Note: "}
                    {item.product.rating ?? "N/A"}
                  </p>
                  {item.bullets?.length ? (
                    <ul className="bullets">
                      {item.bullets.map((bullet, index) => (
                        <li key={`${item.product.asin}-${index}`}>{bullet}</li>
                      ))}
                    </ul>
                  ) : (
                    <p className="reason">{item.reason}</p>
                  )}
                </div>
              </div>
            </article>
          ))}
        </div>
      ) : (
        !loading && !error && (
          <p className="hint">Aucune suggestion pour le moment. Essayez une nouvelle requête.</p>
        )
      )}

      {data?.gift_notes && <p className="hint">{data.gift_notes}</p>}
      {data?.note && <p className="hint">{data.note}</p>}
      <p className="hint">{AFFILIATE_NOTICE}</p>
    </section>
  );
}
