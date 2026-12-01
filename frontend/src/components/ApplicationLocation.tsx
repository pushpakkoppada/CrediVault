import axios from "axios";
import { useEffect, useState } from "react";

type Locations = {
  states: [number, string, string][];
  districts: [number, number, string][];
  subdistricts: [number, number, number, string][];
};

export function ApplicationLocation() {
  const [locations, setLocations] = useState<Locations>();
  const [state, setState] = useState("");
  const [district, setDistrict] = useState("");
  const [error, setError] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    axios.get<Locations>("/api/v1/application-locations", { signal: controller.signal, timeout: 12000 })
      .then(({ data }) => setLocations(data))
      .catch(() => { if (!controller.signal.aborted) setError(true); });
    return () => controller.abort();
  }, []);

  return <>
    {error && <p role="alert">Application locations could not be loaded. Reload the page to try again.</p>}
    <label>State or union territory<select required value={state} onChange={event => {
      setState(event.target.value);
      setDistrict("");
    }}>
      <option value="">{locations ? "Select state" : error ? "Locations unavailable" : "Loading locations…"}</option>
      {locations?.states.map(([code, name]) => <option key={code} value={code}>{name}</option>)}
    </select></label>
    <label>District<select required disabled={!state} value={district} onChange={event => setDistrict(event.target.value)}>
      <option value="">Select district</option>
      {locations?.districts.filter(([, parent]) => String(parent) === state)
        .map(([code, , name]) => <option key={code} value={code}>{name}</option>)}
    </select></label>
    <label>Mandal or subdistrict<select required disabled={!district} key={district} name="subdistrict_code" defaultValue="">
      <option value="">Select mandal or subdistrict</option>
      {locations?.subdistricts.filter(([, parent]) => String(parent) === district)
        .map(([code, , , name]) => <option key={code} value={code}>{name}</option>)}
    </select></label>
  </>;
}
