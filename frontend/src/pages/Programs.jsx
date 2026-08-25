import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { programs as programsApi, applications as applicationsApi } from "../api";

export default function Programs() {
  const [programs, setPrograms] = useState([]);
  const [loading, setLoading] = useState(true);
  const [creatingId, setCreatingId] = useState(null);
  const navigate = useNavigate();

  useEffect(() => {
    programsApi
      .list()
      .then((res) => setPrograms(res.data))
      .finally(() => setLoading(false));
  }, []);

  async function apply(programId) {
    setCreatingId(programId);
    try {
      const res = await applicationsApi.create({ program_id: programId, course_ids: [] });
      navigate(`/applications/${res.data.id}`);
    } finally {
      setCreatingId(null);
    }
  }

  if (loading) return <div className="page-loading">Loading programs...</div>;

  return (
    <div className="page">
      <h1>Available Programs</h1>
      <div className="grid">
        {programs.map((p) => {
          const seatsLeft = p.total_seats - p.seats_taken;
          return (
            <div className="card" key={p.id}>
              <h2>{p.name}</h2>
              <p className="muted">{p.code}</p>
              <p>{p.description}</p>
              <ul className="fact-list">
                <li>Min. eligibility score: {p.min_eligibility_score}</li>
                <li>Fee: ${p.fee_amount}</li>
                <li>
                  Seats: {p.seats_taken}/{p.total_seats} filled ({seatsLeft} left)
                </li>
                <li>Courses: {p.courses.map((c) => c.code).join(", ")}</li>
              </ul>
              <button className="btn btn-primary" onClick={() => apply(p.id)} disabled={creatingId === p.id}>
                {creatingId === p.id ? "Starting application..." : "Start Application"}
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
}
