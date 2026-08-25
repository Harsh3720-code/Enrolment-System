import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { applications as applicationsApi } from "../api";
import StatusBadge from "../components/StatusBadge";

export default function MyApplications() {
  const [apps, setApps] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    applicationsApi
      .mine()
      .then((res) => setApps(res.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="page-loading">Loading...</div>;

  return (
    <div className="page">
      <h1>My Applications</h1>
      {apps.length === 0 && (
        <p className="muted">
          No applications yet. <Link to="/programs">Browse programs</Link> to get started.
        </p>
      )}
      <div className="list">
        {apps.map((a) => (
          <Link to={`/applications/${a.id}`} className="card list-item" key={a.id}>
            <div>
              <strong>{a.program.name}</strong>
              <p className="muted">Applied {new Date(a.created_at).toLocaleDateString()}</p>
            </div>
            <StatusBadge status={a.status} />
          </Link>
        ))}
      </div>
    </div>
  );
}
