"use client";
import { useState } from "react";

export default function Workspace({ api, id }: { api: string; id: number }) {
  const [columns, setColumns] = useState<string[]>([]);
  const [x, setX] = useState("");
  const [y, setY] = useState("");
  const [steps, setSteps] = useState<string[]>([]);
  const [r, setR] = useState<Record<string, number> | null>(null);
  const [report, setReport] = useState("");
  const [runId, setRunId] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function addData(path: string, body?: FormData) {
    try {
      const res = await fetch(`${api}/api/projects/${id}/${path}`, { method: "POST", body });
      const json = await res.json();
      if (!res.ok) return setError(String(json.detail));
      setColumns(json.numeric);
      setX(json.numeric[0] ?? "");
      setY(json.numeric[1] ?? "");
      setError("");
    } catch {
      setError("Could not reach the backend.");
    }
  }

  function run() {
    setSteps([]); setR(null); setReport(""); setError(""); setBusy(true);
    const source = new EventSource(`${api}/api/projects/${id}/run?${new URLSearchParams({ x, y })}`);
    const stop = () => { source.close(); setBusy(false); };
    source.onmessage = (m) => {
      const e = JSON.parse(m.data);
      if (e.event === "completed") setSteps((s) => [...s, e.agent]);
      if (e.data.results) setR(e.data.results);
      if (e.data.report) setReport(e.data.report);
      if (e.event === "done") { setRunId(e.run_id); stop(); }
      if (e.event === "error") { setError(e.data.message); stop(); }
    };
    source.onerror = () => { setError("Connection lost."); stop(); };
  }

  const btn = "rounded bg-teal-800 px-3 py-1 text-white disabled:opacity-50";
  return (
    <div className="mt-3 grid gap-3">
      <div className="flex flex-wrap gap-2">
        <input type="file" accept=".csv" aria-label="Upload CSV" onChange={(e) => {
          const file = e.target.files?.[0];
          if (!file) return;
          const form = new FormData();
          form.append("file", file);
          addData("dataset", form);
        }} />
        <button className={btn} onClick={() => addData("sample")}>Use sample data</button>
      </div>
      {columns.length > 1 && (
        <div className="flex flex-wrap gap-2">
          {([["X", x, setX], ["Y", y, setY]] as const).map(([label, value, set]) => (
            <label key={label}>{label}{" "}
              <select className="border bg-white p-1" value={value} onChange={(e) => set(e.target.value)}>
                {columns.map((c) => <option key={c}>{c}</option>)}
              </select>
            </label>
          ))}
          <button className={btn} disabled={busy || x === y} onClick={run}>{busy ? "Running…" : "Run agents"}</button>
        </div>
      )}
      {error && <p role="alert" className="text-red-700">{error}</p>}
      <ol className="flex flex-wrap gap-2">{steps.map((s, i) => <li key={i} className="rounded bg-teal-100 px-2">{s}</li>)}</ol>
      {r && ["pearson_r", "spearman_r", "r_squared"].map((k) => (
        <div key={k}>{k}: {r[k].toFixed(3)}
          <div className="h-2 bg-teal-700" style={{ width: `${Math.abs(r[k]) * 100}%` }} />
        </div>
      ))}
      {report && <pre className="overflow-x-auto whitespace-pre-wrap rounded border bg-white p-3 text-sm">{report}</pre>}
      {runId > 0 && report && <a className="underline" href={`${api}/api/runs/${runId}/report`}>Download report</a>}
    </div>
  );
}
