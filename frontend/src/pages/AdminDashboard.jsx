import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { admin } from "../api";
import StatusBadge from "../components/StatusBadge";

const STATUSES = [
  "draft",
  "submitted",
  "under_review",
  "documents_pending",
  "approved",
  "rejected",
  "waitlisted",
  "enrolled",
];

export default function AdminDashboard() {
  const [stats, setStats] = useState(null);
  const [apps, setApps] = useState([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([admin.stats(), admin.listApplications(statusFilter ? { status: statusFilter } : {})]).then(
      ([statsRes, appsRes]) => {
        setStats(statsRes.data);
        setApps(appsRes.data);
        setLoading(false);
      }
    );
  }, [statusFilter]);

  if (loading) return <div className="page-loading">Loading...</div>;

  return (
    <div className="page">
      <h1>Admin Dashboard</h1>

      <div className="grid">
        <div className="card stat-card">
          <span className="stat-value">{stats.total_applications}</span>
          <span className="muted">Total applications</span>
        </div>
        {Object.entries(stats.by_status).map(([status, count]) => (
          <div className="card stat-card" key={status}>
            <span className="stat-value">{count}</span>
            <StatusBadge status={status} />
          </div>
        ))}
      </div>

      <h2>Seat utilization</h2>
      <table className="table">
        <thead>
          <tr>
            <th>Program</th>
            <th>Seats taken</th>
            <th>Total seats</th>
            <th>Pending review</th>
          </tr>
        </thead>
        <tbody>
          {stats.programs.map((p) => (
            <tr key={p.program_id}>
              <td>{p.program_name}</td>
              <td>{p.seats_taken}</td>
              <td>{p.total_seats}</td>
              <td>{p.pending}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <div className="page-header">
        <h2>Applications</h2>
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="">All statuses</option>
          {STATUSES.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
      </div>

      <table className="table">
        <thead>
          <tr>
            <th>ID</th>
            <th>Student</th>
            <th>Program</th>
            <th>Status</th>
            <th>Eligibility score</th>
            <th>Submitted</th>
          </tr>
        </thead>
        <tbody>
          {apps.map((a) => (
            <tr key={a.id}>
              <td>
                <Link to={`/admin/applications/${a.id}`}>#{a.id}</Link>
              </td>
              <td>{a.student_name}</td>
              <td>{a.program_name}</td>
              <td>
                <StatusBadge status={a.status} />
              </td>
              <td>{a.eligibility_score ?? "-"}</td>
              <td>{a.submitted_at ? new Date(a.submitted_at).toLocaleString() : "-"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
