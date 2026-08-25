import { useCallback, useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { applications as applicationsApi } from "../api";
import StatusBadge from "../components/StatusBadge";
import ChatWidget from "../components/ChatWidget";

const DOC_TYPES = ["transcript", "id_proof", "certificate", "photo", "other"];

export default function ApplicationDetail() {
  const { id } = useParams();
  const [app, setApp] = useState(null);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState({ previous_school: "", previous_score: "", course_ids: [] });
  const [docType, setDocType] = useState("transcript");
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");

  const load = useCallback(async () => {
    const res = await applicationsApi.get(id);
    setApp(res.data);
    setForm({
      previous_school: res.data.previous_school,
      previous_score: res.data.previous_score,
      course_ids: res.data.courses.map((c) => c.id),
    });
    setLoading(false);
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  async function saveDraft() {
    setBusy(true);
    setMessage("");
    try {
      await applicationsApi.update(id, {
        previous_school: form.previous_school,
        previous_score: Number(form.previous_score),
        course_ids: form.course_ids,
      });
      await load();
      setMessage("Draft saved.");
    } finally {
      setBusy(false);
    }
  }

  async function submit() {
    setBusy(true);
    setMessage("");
    try {
      await applicationsApi.update(id, {
        previous_school: form.previous_school,
        previous_score: Number(form.previous_score),
        course_ids: form.course_ids,
      });
      const res = await applicationsApi.submit(id);
      setApp(res.data);
      setMessage("Application submitted and automatically reviewed - see status below.");
    } catch (err) {
      setMessage(err.response?.data?.detail || "Submit failed");
    } finally {
      setBusy(false);
    }
  }

  async function uploadDoc(e) {
    e.preventDefault();
    if (!file) return;
    setBusy(true);
    try {
      await applicationsApi.uploadDocument(id, docType, file);
      setFile(null);
      await load();
    } finally {
      setBusy(false);
    }
  }

  async function pay() {
    setBusy(true);
    try {
      const existing = app.payments.find((p) => p.status !== "failed");
      const payment = existing || (await applicationsApi.createPayment(id)).data;
      await applicationsApi.confirmPayment(payment.id);
      await load();
    } finally {
      setBusy(false);
    }
  }

  function toggleCourse(courseId) {
    setForm((f) => ({
      ...f,
      course_ids: f.course_ids.includes(courseId)
        ? f.course_ids.filter((c) => c !== courseId)
        : [...f.course_ids, courseId],
    }));
  }

  if (loading || !app) return <div className="page-loading">Loading...</div>;

  const isDraft = app.status === "draft";
  const isApproved = ["approved", "enrolled"].includes(app.status);
  const paid = app.payments.some((p) => p.status === "paid");

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>{app.program.name}</h1>
          <p className="muted">Application #{app.id}</p>
        </div>
        <StatusBadge status={app.status} />
      </div>

      {message && <div className="alert alert-info">{message}</div>}

      {app.decision_reason && (
        <div className="card">
          <h3>Latest automated/admin review notes</h3>
          <p>{app.decision_reason}</p>
        </div>
      )}

      <div className="card">
        <h3>Applicant details</h3>
        <label>
          Previous school
          <input
            value={form.previous_school}
            disabled={!isDraft}
            onChange={(e) => setForm((f) => ({ ...f, previous_school: e.target.value }))}
          />
        </label>
        <label>
          Previous score (GPA / percentage)
          <input
            type="number"
            value={form.previous_score}
            disabled={!isDraft}
            onChange={(e) => setForm((f) => ({ ...f, previous_score: e.target.value }))}
          />
        </label>
        <label>Courses</label>
        <div className="checkbox-list">
          {app.program.courses.map((c) => (
            <label key={c.id} className="checkbox-item">
              <input
                type="checkbox"
                disabled={!isDraft}
                checked={form.course_ids.includes(c.id)}
                onChange={() => toggleCourse(c.id)}
              />
              {c.code} - {c.name}
            </label>
          ))}
        </div>
        {isDraft && (
          <div className="button-row">
            <button className="btn btn-ghost" onClick={saveDraft} disabled={busy}>
              Save draft
            </button>
            <button className="btn btn-primary" onClick={submit} disabled={busy}>
              Submit application
            </button>
          </div>
        )}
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
              </tr>
            ))}
            {app.documents.length === 0 && (
              <tr>
                <td colSpan={4} className="muted">
                  No documents uploaded yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
        <form className="upload-row" onSubmit={uploadDoc}>
          <select value={docType} onChange={(e) => setDocType(e.target.value)}>
            {DOC_TYPES.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
          <input type="file" onChange={(e) => setFile(e.target.files[0])} />
          <button className="btn btn-primary" type="submit" disabled={busy || !file}>
            Upload
          </button>
        </form>
      </div>

      {isApproved && (
        <div className="card">
          <h3>Enrollment Fee</h3>
          <p>
            Fee: ${app.program.fee_amount} - Status: <StatusBadge status={paid ? "paid" : "pending"} />
          </p>
          {!paid && (
            <button className="btn btn-primary" onClick={pay} disabled={busy}>
              Pay now (mock)
            </button>
          )}
        </div>
      )}

      <ChatWidget applicationId={app.id} />
    </div>
  );
}
