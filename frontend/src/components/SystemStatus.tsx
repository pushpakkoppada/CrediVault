import { useEffect, useState } from "react";
import axios from "axios";
import { RefreshCw } from "lucide-react";

const api = axios.create({ baseURL: "./api/v1/", timeout: 3500 });
type State = "checking" | "online" | "unavailable";
type Services = { api: State; database: State };

async function probe(endpoint: string, expected: string, signal: AbortSignal): Promise<State> {
  if (window.location.protocol === "file:") return "unavailable";
  try {
    const { data } = await api.get(endpoint, { signal });
    return data?.service === "credivault" && data.status === expected ? "online" : "unavailable";
  } catch { return "unavailable"; }
}

export function SystemStatus() {
  const [attempt, setAttempt] = useState(0);
  const [status, setStatus] = useState<Services>({ api: "checking", database: "checking" });
  useEffect(() => {
    const controller = new AbortController();
    setStatus({ api: "checking", database: "checking" });
    Promise.all([probe("health/live", "ok", controller.signal), probe("health/ready", "ready", controller.signal)])
      .then(([apiState, dbState]) => { if (!controller.signal.aborted) setStatus({ api: apiState, database: dbState }); });
    return () => controller.abort();
  }, [attempt]);

  const label = { checking: "Checking", online: "Connected", unavailable: "Unavailable" };
  return (
    <>
      <p>Checks whether the CrediVault server is responding and its database is ready to use.</p>
      <dl className="service-list" aria-live="polite">
        <div><dt>FastAPI service</dt><dd className={status.api}>{label[status.api]}</dd></div>
        <div><dt>PostgreSQL schema</dt><dd className={status.database}>{label[status.database]}</dd></div>
      </dl>
      {status.api === "unavailable" && <p className="status-note">The standalone preview works offline. Start the full stack to connect these services.</p>}
      {status.api === "online" && status.database === "unavailable" && <p className="status-note">Check the database connection and apply any pending database migrations.</p>}
      <button className="text-button" disabled={status.api === "checking"} onClick={() => setAttempt(attempt + 1)}>
        <RefreshCw size={15} /> Check again
      </button>
    </>
  );
}
