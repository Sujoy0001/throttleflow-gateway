"use client";

import { useCallback, useMemo, useState } from "react";
import type { FormEvent } from "react";
import type {
  AnalyticsPoint,
  AnalyticsSummary,
  ApiKey,
  CreatedApiKey,
} from "@/lib/types";

const WINDOWS = [
  { label: "Last hour", minutes: 60 },
  { label: "24 hours", minutes: 1440 },
];

async function requestJson<T>(
  path: string,
  token: string,
  init: RequestInit = {},
): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("authorization", `Bearer ${token}`);
  if (init.body) headers.set("content-type", "application/json");
  const response = await fetch(path, {
    ...init,
    headers,
    cache: "no-store",
  });
  let payload: { detail?: string } | undefined;
  if (response.status !== 204) {
    const body = await response.text();
    if (body) {
      try {
        payload = JSON.parse(body) as { detail?: string };
      } catch {
        payload = { detail: `Server returned a non-JSON error (${response.status}).` };
      }
    }
  }
  if (!response.ok) {
    throw new Error(payload?.detail ?? `Request failed (${response.status}).`);
  }
  return payload as T;
}

function formatNumber(value: number, maximumFractionDigits = 0) {
  return new Intl.NumberFormat("en-US", { maximumFractionDigits }).format(value);
}

function formatRpsAxis(value: number) {
  return new Intl.NumberFormat("en-US", { maximumSignificantDigits: 2 }).format(value);
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat("en-US", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

export function Dashboard() {
  const [token, setToken] = useState("");
  const [tokenInput, setTokenInput] = useState("");
  const [summary, setSummary] = useState<AnalyticsSummary | null>(null);
  const [series, setSeries] = useState<AnalyticsPoint[]>([]);
  const [keys, setKeys] = useState<ApiKey[]>([]);
  const [windowMinutes, setWindowMinutes] = useState(60);
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [newKey, setNewKey] = useState<CreatedApiKey | null>(null);

  const loadDashboard = useCallback(async (adminToken: string, minutes: number) => {
    setLoading(true);
    setError("");
    try {
      const query = `minutes=${minutes}`;
      const [nextSummary, nextSeries, nextKeys] = await Promise.all([
        requestJson<AnalyticsSummary>(`/api/analytics/summary?${query}`, adminToken),
        requestJson<AnalyticsPoint[]>(`/api/analytics/timeseries?${query}`, adminToken),
        requestJson<ApiKey[]>("/api/admin/keys", adminToken),
      ]);
      setSummary(nextSummary);
      setSeries(nextSeries);
      setKeys(nextKeys);
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : "Unable to load dashboard data.";
      setError(message);
      if (message.includes("401") || message.includes("Invalid admin credentials")) {
        setToken("");
      }
    } finally {
      setLoading(false);
    }
  }, []);

  const chart = useMemo(() => {
    const pointCount = Math.min(series.length, 48);
    const points = pointCount === series.length
      ? series
      : Array.from({ length: pointCount }, (_, index) =>
        series[Math.round((index / (pointCount - 1)) * (series.length - 1))],
      );
    const maxRps = Math.max(...points.map((point) => point.rps), 0);
    const maxValue = maxRps > 0 ? maxRps * 1.1 : 1;
    const plottedPoints = points.map((point, index) => ({
      ...point,
      x: points.length > 1 ? 62 + (index / (points.length - 1)) * 926 : 525,
      y: 14 + (1 - point.rps / maxValue) * 180,
    }));
    const linePath = plottedPoints
      .map((point, index) => `${index === 0 ? "M" : "L"} ${point.x} ${point.y}`)
      .join(" ");
    const areaPath = plottedPoints.length
      ? `${linePath} L ${plottedPoints[plottedPoints.length - 1].x} 202 L ${plottedPoints[0].x} 202 Z`
      : "";
    return { points: plottedPoints, maxValue, linePath, areaPath };
  }, [series]);

  async function connect(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const candidate = tokenInput.trim();
    if (!candidate) return;
    setSubmitting(true);
    setError("");
    try {
      await requestJson<ApiKey[]>("/api/admin/keys", candidate);
      setToken(candidate);
      setTokenInput("");
      void loadDashboard(candidate, windowMinutes);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not connect to the gateway.");
    } finally {
      setSubmitting(false);
    }
  }

  async function createKey(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token) return;
    const form = event.currentTarget;
    const formData = new FormData(form);
    const hourlyValue = String(formData.get("rate_limit_per_hour") ?? "").trim();
    setSubmitting(true);
    setError("");
    try {
      const created = await requestJson<CreatedApiKey>("/api/admin/keys", token, {
        method: "POST",
        body: JSON.stringify({
          client_name: String(formData.get("client_name") ?? "").trim(),
          rate_limit_per_minute: Number(formData.get("rate_limit_per_minute")),
          rate_limit_per_hour: hourlyValue ? Number(hourlyValue) : null,
        }),
      });
      setNewKey(created);
      form.reset();
      await loadDashboard(token, windowMinutes);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not create API key.");
    } finally {
      setSubmitting(false);
    }
  }

  async function revokeKey(key: ApiKey) {
    if (!token || !window.confirm(`Revoke the key for ${key.client_name}?`)) return;
    setError("");
    try {
      await requestJson<void>(`/api/admin/keys/${encodeURIComponent(key.id)}`, token, {
        method: "DELETE",
      });
      setKeys((current) => current.map((item) =>
        item.id === key.id ? { ...item, is_active: false } : item,
      ));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not revoke API key.");
    }
  }

  async function permanentlyDeleteKey(key: ApiKey) {
    const message = `Permanently delete the key for ${key.client_name}? This cannot be undone.`;
    if (!token || !window.confirm(message)) return;
    setError("");
    try {
      await requestJson<void>(
        `/api/admin/keys/${encodeURIComponent(key.id)}/permanent`,
        token,
        { method: "DELETE" },
      );
      setKeys((current) => current.filter((item) => item.id !== key.id));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Could not permanently delete API key.");
    }
  }

  async function copyCreatedKey() {
    if (!newKey) return;
    try {
      await navigator.clipboard.writeText(newKey.api_key);
      setNewKey(null);
    } catch {
      setError("Clipboard access failed. Select and copy the key manually.");
    }
  }

  function disconnect() {
    setToken("");
    setSummary(null);
    setSeries([]);
    setKeys([]);
    setNewKey(null);
    setError("");
  }

  if (!token) {
    return (
      <main className="auth-page">
        <section className="auth-card">
          <div className="brand-mark">T</div>
          <p className="eyebrow">THROTTLEFLOW GATEWAY</p>
          <h1>Gateway control center</h1>
          <p className="muted">Connect with your admin bearer token to view traffic and manage API keys.</p>
          <form className="auth-form" onSubmit={connect}>
            <label htmlFor="admin-token">Admin bearer token</label>
            <input
              id="admin-token"
              type="password"
              autoComplete="current-password"
              placeholder="Paste your admin API key"
              value={tokenInput}
              onChange={(event) => setTokenInput(event.target.value)}
              required
            />
            {error && <p className="error-message" role="alert">{error}</p>}
            <button className="button button-primary full-button" disabled={submitting}>
              {submitting ? "Connecting…" : "Connect to gateway"}
            </button>
          </form>
          <p className="security-note">Your token stays in page memory until you disconnect or reload. It is never bundled into the app.</p>
        </section>
      </main>
    );
  }

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#" aria-label="ThrottleFlow home">
          <span className="brand-mark">T</span>
          <span>throttle<span className="brand-light">flow</span></span>
        </a>
        <div className="sidebar-label">WORKSPACE</div>
        <a className="nav-item active" href="#overview"><span className="nav-icon">◫</span> Overview</a>
        <a className="nav-item" href="#api-keys"><span className="nav-icon">⌘</span> API keys</a>
        <div className="sidebar-bottom">
          <div className="connection-indicator"><span className="status-dot" /> Connected to gateway</div>
          <button className="nav-item disconnect-button" onClick={disconnect}>
            <span className="nav-icon">↪</span> Disconnect
          </button>
        </div>
      </aside>

      <div className="main-content">
        <header className="topbar">
          <div className="breadcrumb">Workspace <span>/</span> Overview</div>
          <div className="topbar-right">
            <span className="environment-badge"><span className="status-dot" /> Gateway connected</span>
            <button
              className="button button-secondary refresh-button"
              onClick={() => void loadDashboard(token, windowMinutes)}
              disabled={loading}
            >
              <span aria-hidden="true">↻</span> {loading ? "Refreshing…" : "Refresh"}
            </button>
            <div className="avatar" aria-label="Admin">A</div>
          </div>
        </header>

        <section className="content" id="overview">
          <div className="page-heading">
            <div>
              <p className="eyebrow">MONITORING</p>
              <h1>Gateway overview</h1>
              <p className="muted">Monitor API traffic and rate limits across your gateway.</p>
            </div>
            <label className="select-wrap">
              <span className="visually-hidden">Analytics time range</span>
              <select
                value={windowMinutes}
                onChange={(event) => {
                  const minutes = Number(event.target.value);
                  setWindowMinutes(minutes);
                  void loadDashboard(token, minutes);
                }}
              >
                {WINDOWS.map((item) => <option key={item.minutes} value={item.minutes}>{item.label}</option>)}
              </select>
            </label>
          </div>

          {error && <div className="error-banner" role="alert">{error}</div>}

          <section className="metrics-grid" aria-label="Gateway metrics">
            <MetricCard label="Total requests" value={summary ? formatNumber(summary.total_requests) : "—"} detail={`${windowMinutes === 60 ? "Last hour" : "Last 24 hours"}`} icon="↗" />
            <MetricCard label="Average throughput" value={summary ? `${formatNumber(summary.avg_rps, 2)} req/s` : "—"} detail="Requests per second" icon="⌁" />
            <MetricCard label="P95 latency" value={summary ? `${formatNumber(summary.p95_ms, 1)} ms` : "—"} detail={summary ? `P50 ${formatNumber(summary.p50_ms, 1)} ms · P99 ${formatNumber(summary.p99_ms, 1)} ms` : "End-to-end latency"} icon="◷" />
            <MetricCard label="Rate limited" value={summary ? formatNumber(summary.throttled) : "—"} detail={summary ? `${formatNumber(summary.error_rate * 100, 2)}% server errors` : "Requests throttled"} icon="⛨" />
          </section>

          <section className="panel traffic-panel">
            <div className="panel-heading">
              <div><h2>Request traffic</h2><p className="muted">Requests per second over time</p></div>
              <div className="chart-legend"><span className="legend-dot" /> Requests / sec</div>
            </div>
            {chart.points.length > 0 ? (
              <div className="chart">
                <svg className="chart-svg" viewBox="0 0 1000 220" preserveAspectRatio="none" role="img" aria-label="Requests per second over time">
                  <defs>
                    <linearGradient id="traffic-area" x1="0" x2="0" y1="0" y2="1">
                      <stop offset="0%" stopColor="#6374f5" stopOpacity=".24" />
                      <stop offset="100%" stopColor="#6374f5" stopOpacity=".015" />
                    </linearGradient>
                  </defs>
                  {[0, 1, 2, 3].map((index) => {
                    const y = 14 + index * 60;
                    const value = chart.maxValue * (1 - index / 3);
                    return (
                      <g key={index}>
                        <line className="chart-gridline" x1="62" x2="988" y1={y} y2={y} />
                        <text className="chart-tick" x="0" y={y + 4}>{formatRpsAxis(value)}</text>
                      </g>
                    );
                  })}
                  <path d={chart.areaPath} fill="url(#traffic-area)" />
                  <path className="chart-line" d={chart.linePath} />
                  {chart.points.map((point) => (
                    <circle className="chart-point" key={point.bucket} cx={point.x} cy={point.y} r="3.5">
                      <title>{`${formatNumber(point.rps, 2)} req/s · ${formatDate(point.bucket)}`}</title>
                    </circle>
                  ))}
                </svg>
              </div>
            ) : (
              <div className="chart-empty">{loading ? "Loading traffic data…" : "No request traffic recorded in this time range."}</div>
            )}
            <div className="chart-axis">
              <span>{chart.points[0] ? formatDate(chart.points[0].bucket) : "Start of range"}</span>
              <span>{chart.points.length ? formatDate(chart.points[chart.points.length - 1].bucket) : "Now"}</span>
            </div>
          </section>

          <section className="panel keys-panel" id="api-keys">
            <div className="panel-heading keys-heading">
              <div><h2>API keys</h2><p className="muted">Manage credentials and client rate limits.</p></div>
              <span className="count-badge">{keys.filter((key) => key.is_active).length} active</span>
            </div>

            {newKey && (
              <div className="key-created" role="status">
                <div><strong>API key created — copy it now.</strong><p>This secret is shown only once and cannot be retrieved later.</p><code>{newKey.api_key}</code></div>
                <button className="button button-secondary" onClick={() => void copyCreatedKey()}>
                  Copy key
                </button>
                <button className="icon-button" aria-label="Dismiss new key" onClick={() => setNewKey(null)}>×</button>
              </div>
            )}

            <form className="create-key-form" onSubmit={createKey}>
              <label>Client name<input name="client_name" placeholder="e.g. mobile-app-prod" maxLength={100} required /></label>
              <label>Requests / min<input name="rate_limit_per_minute" type="number" min={1} max={1000000} defaultValue={60} required /></label>
              <label>Requests / hour <span className="optional">(optional)</span><input name="rate_limit_per_hour" type="number" min={1} placeholder="No limit" /></label>
              <button className="button button-primary create-button" disabled={submitting}>{submitting ? "Creating…" : "+ Create key"}</button>
            </form>

            <div className="table-scroll">
              <table>
                <thead><tr><th>CLIENT</th><th>KEY PREFIX</th><th>RATE LIMIT</th><th>CREATED</th><th>STATUS</th><th><span className="visually-hidden">Actions</span></th></tr></thead>
                <tbody>
                  {keys.map((key) => (
                    <tr key={key.id}>
                      <td className="client-cell"><span className="client-avatar">{key.client_name.slice(0, 1).toUpperCase()}</span><strong>{key.client_name}</strong></td>
                      <td><code>{key.key_prefix}••••••</code></td>
                      <td>{formatNumber(key.rate_limit_per_minute)} / min{key.rate_limit_per_hour ? ` · ${formatNumber(key.rate_limit_per_hour)} / hr` : ""}</td>
                      <td>{formatDate(key.created_at)}</td>
                      <td><span className={`key-status ${key.is_active ? "status-active" : "status-revoked"}`}><span />{key.is_active ? "Active" : "Revoked"}</span></td>
                      <td className="key-actions">
                        {key.is_active && <button className="revoke-button" onClick={() => void revokeKey(key)}>Revoke</button>}
                        <button className="delete-key-button" onClick={() => void permanentlyDeleteKey(key)}>Delete</button>
                      </td>
                    </tr>
                  ))}
                  {keys.length === 0 && <tr><td className="empty-table" colSpan={6}>{loading ? "Loading API keys…" : "No API keys yet. Create one above to get started."}</td></tr>}
                </tbody>
              </table>
            </div>
          </section>
          <footer className="footer-note">ThrottleFlow Gateway <span>·</span> Operational dashboard</footer>
        </section>
      </div>
    </main>
  );
}

function MetricCard({ label, value, detail, icon }: { label: string; value: string; detail: string; icon: string }) {
  return (
    <article className="metric-card">
      <div className="metric-topline"><span>{label}</span><span className="metric-icon">{icon}</span></div>
      <strong className="metric-value">{value}</strong>
      <span className="metric-detail">{detail}</span>
    </article>
  );
}
