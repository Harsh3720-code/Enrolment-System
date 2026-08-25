import { useCallback, useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { admin } from "../api";
import StatusBadge from "../components/StatusBadge";

const DECISIONS = ["under_review", "documents_pending", "approved", "rejected", "waitlisted"];

export default function AdminApplicationDetail() {
  const { id } = useParams();
  const [app, setApp] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [decision, setDecision] = useState("approved");
  const [reason, setReason] = useState("");
  const [message, setMessage] = useState("");

  const load = useCallback(async () => {
    const res = await admin.getApplication(id);
    setApp(res.data);
    setLoading(false);
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  async function runAgent() {
    setBusy(true);
    setMessage("");
    try {
      await admin.runAgent(id);
      await load();
      setMessage("Automated review re-run complete.");
    } finally {
      setBusy(false);
    }
  }

  async function submitDecision(e) {
    e.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      await admin.decide(id, decision, reason);
      await load();
      setMessage("Decision recorded and student notified.");
      setReason("");
    } finally {
      setBusy(false);
    }
  }

  async function verifyDoc(docId, status) {
    setBusy(true);
    try {
      await admin.verifyDocument(docId, status, "");
      await load();
    } finally {
      setBusy(false);
    }
  }

  if (loading || !app) return <div className="page-loading">Loading...</div>;

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Application #{app.id}</h1>
          <p className="muted">
            {app.student.full_name} ({app.student.email}) - {app.program.name}
          </p>
        </div>
        <StatusBadge status={app.status} />
      </div>

      {message && <div className="alert alert-info">{message}</div>}

      <div className="card">
        <h3>Details</h3>
        <p>Previous school: {app.previous_school || "-"}</p>
        <p>Previous score: {app.previous_score}</p>
        <p>Eligibility score (agent-computed): {app.eligibility_score ?? "-"}</p>
        <p>Courses: {app.courses.map((c) => c.code).join(", ") || "none selected"}</p>
        <p className="muted">Latest review notes: {app.decision_reason || "none yet"}</p>
        <button className="btn btn-ghost" onClick={runAgent} disabled={busy}>
          Re-run automated review agent
        </button>
      </div>

      <div className="card">
        <h3>Documents</h3>
        <table className="table">
          <thead>
            <tr>
              <th>Type</th>
              <th>File</th>
              <th>Status</th>
              <th>Notes</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {app.documents.map((d) => (
              <tr key={d.id}>
                <td>{d.doc_type}</td>
                <td>{d.original_filename}</td>
                <td>
                  <StatusBadge status={d.status} />
                </td>
                <td className="muted">{d.verification_notes}</td>
                <td>
                  <button className="btn btn-ghost" onClick={() => verifyDoc(d.id, "verified")} disabled={busy}>
                    Verify
                  </button>
                  <button className="btn btn-ghost" onClick={() => verifyDoc(d.id, "rejected")} disabled={busy}>
                    Reject
                  </button>
                </td>
              </tr>
            ))}
            {app.documents.length === 0 && (
              <tr>
                <td colSpan={5} className="muted">
                  No documents uploaded.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="card">
        <h3>Manual decision override</h3>
        <form onSubmit={submitDecision}>
          <label>
            Decision
            <select value={decision} onChange={(e) => setDecision(e.target.value)}>
              {DECISIONS.map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>
          </label>
          <label>
            Reason (sent to student)
            <textarea value={reason} onChange={(e) => setReason(e.target.value)} rows={3} />
          </label>
          <button className="btn btn-primary" type="submit" disabled={busy}>
            Apply decision
          </button>
        </form>
      </div>
    </div>
  );
}
