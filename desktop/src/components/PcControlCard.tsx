import { useEffect, useState } from "react";
import { fillCopy, type Copy } from "../i18n";
import { pc, type PcApp, type PcStatus } from "../native";

interface Props {
  copy: Copy;
  status: PcStatus;
  granted: boolean;
  onStatus: (status: PcStatus) => void;
  onNotice: (text: string) => void;
}

export function PcControlCard({ copy, status, granted, onStatus, onNotice }: Props) {
  const [apps, setApps] = useState<PcApp[] | null>(null);
  const [appsFailed, setAppsFailed] = useState(false);
  const [query, setQuery] = useState("");

  const attempt = (work: Promise<unknown>) =>
    void work.catch((e) => onNotice(typeof e === "string" ? e : copy.pcRefusedChange));

  const readApps = (next: unknown) => {
    if (!Array.isArray(next)) {
      setApps([]);
      setAppsFailed(true);
      return;
    }
    setAppsFailed(false);
    setApps(next);
  };

  useEffect(() => {
    attempt(pc.apps().then(readApps).catch(() => {
      setApps([]);
      setAppsFailed(true);
    }));
  }, []);

  const shown = (apps ?? [])
    .filter((a) => a.name.toLowerCase().includes(query.trim().toLowerCase()))
    .sort((a, b) => Number(b.allowed) - Number(a.allowed) || a.name.localeCompare(b.name));

  return (
    <section className="vayu-card">
      <h2 style={{ marginTop: 0 }}>{copy.controlThisPc}</h2>
      <p className="vayu-muted">
        {fillCopy(copy.pcControlHelp, { stopKey: status.stop_key })}
      </p>
      <div className="setting-row">
        <strong>{status.enabled ? copy.pcOn : copy.pcOff}</strong>
        <button
          type="button"
          className={`vayu-btn ${status.enabled ? "safe" : ""}`}
          aria-pressed={status.enabled}
          disabled={!status.supported || (!granted && !status.enabled)}
          onClick={() => attempt(pc.enable(!status.enabled).then(onStatus))}
        >
          {status.enabled ? copy.turnOff : copy.turnOn}
        </button>
      </div>
      {!granted && <p className="vayu-muted">{copy.grantPcControlAbove}</p>}

      {(
        [
          [copy.openFloatingControl, "open_key", status.open_keys],
          [copy.stopAndTurnOff, "stop_key", status.stop_keys],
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
      {(status.key_errors ?? []).map((error) => (
        <p role="alert" key={error}>
          {error}
        </p>
      ))}

      <h3>{copy.allowedApps}</h3>
      <p className="vayu-muted">{copy.allowedAppsHelp}</p>
      <input
        type="search"
        className="settings-search"
        aria-label={copy.findAnApp}
        placeholder={copy.findAnApp}
        value={query}
        onChange={(e) => setQuery(e.target.value)}
      />
      {!apps && !appsFailed && <p className="vayu-muted">{copy.readingInstalledApps}</p>}
      {appsFailed && <p className="vayu-muted" role="status">{copy.installedAppsUnavailable}</p>}
      <div style={{ maxHeight: 280, overflowY: "auto" }}>
        {shown.map((app) => (
          <label className="setting-row plain" key={app.id}>
            {app.name}
            <input
              type="checkbox"
              checked={app.allowed}
              onChange={(e) =>
                attempt(pc.allow(app.id, e.target.checked).then(() => pc.apps()).then(readApps))
              }
            />
          </label>
        ))}
      </div>
    </section>
  );
}
