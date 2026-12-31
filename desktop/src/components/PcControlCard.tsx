import { useEffect, useState } from "react";
import { pc, type PcApp, type PcStatus } from "../native";

interface Props {
  status: PcStatus;
  granted: boolean;
  onStatus: (status: PcStatus) => void;
  onNotice: (text: string) => void;
}

export function PcControlCard({ status, granted, onStatus, onNotice }: Props) {
  const [apps, setApps] = useState<PcApp[] | null>(null);
  const [query, setQuery] = useState("");

  const attempt = (work: Promise<unknown>) =>
    void work.catch((e) => onNotice(typeof e === "string" ? e : "This PC refused the change."));

  useEffect(() => {
    attempt(pc.apps().then(setApps));
  }, []);

  const shown = (apps ?? [])
    .filter((a) => a.name.toLowerCase().includes(query.trim().toLowerCase()))
    .sort((a, b) => Number(b.allowed) - Number(a.allowed) || a.name.localeCompare(b.name));

  return (
    <section className="vayu-card">
      <h2 style={{ marginTop: 0 }}>Control this PC</h2>
      <p className="vayu-muted">
        While this is on, approved commands from your paired devices run here. It turns off when
        Vayu closes. Press {status.stop_key} to stop at any time, or Escape while an action runs.
      </p>
      <div className="setting-row">
        <strong>{status.enabled ? "On" : "Off"}</strong>
        <button
          type="button"
          className={`vayu-btn ${status.enabled ? "safe" : ""}`}
          aria-pressed={status.enabled}
          disabled={!status.supported || (!granted && !status.enabled)}
          onClick={() => attempt(pc.enable(!status.enabled).then(onStatus))}
        >
          {status.enabled ? "Turn off" : "Turn on"}
        </button>
      </div>
      {!granted && <p className="vayu-muted">Grant PC control above before turning this on.</p>}

      {(
        [
          ["Open the floating control", "open_key", status.open_keys],
          ["Stop and turn off", "stop_key", status.stop_keys],
        ] as const
      ).map(([label, field, choices]) => (
        <div className="setting-row" key={field}>
          <label className="plain" htmlFor={field}>{label}</label>
          <select
            id={field}
            value={status[field]}
            onChange={(e) => {
              const next = { ...status, [field]: e.target.value };
              attempt(pc.keys(next.open_key, next.stop_key).then(onStatus));
            }}
          >
            {choices.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
        </div>
      ))}
      {status.key_errors.map((error) => (
        <p role="alert" key={error}>
          {error}
        </p>
      ))}

      <h3>Allowed apps</h3>
      <p className="vayu-muted">Vayu can only open and control the apps you allow here.</p>
      <input
        type="search"
        className="settings-search"
        aria-label="Find an app"
        placeholder="Find an app"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
      />
      {!apps && <p className="vayu-muted">Reading installed apps…</p>}
      <div style={{ maxHeight: 280, overflowY: "auto" }}>
        {shown.map((app) => (
          <label className="setting-row plain" key={app.id}>
            {app.name}
            <input
              type="checkbox"
              checked={app.allowed}
              onChange={(e) =>
                attempt(pc.allow(app.id, e.target.checked).then(() => pc.apps()).then(setApps))
              }
            />
          </label>
        ))}
      </div>
    </section>
  );
}
