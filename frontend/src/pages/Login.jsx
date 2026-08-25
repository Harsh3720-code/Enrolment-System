import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { auth } from "../api";
import { useAuth } from "../AuthContext";

export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const { login } = useAuth();
  const navigate = useNavigate();

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    try {
      const res = await auth.login(email, password);
      login(res.data.access_token, res.data.user);
      navigate(res.data.user.role === "admin" ? "/admin" : "/programs");
    } catch (err) {
      setError(err.response?.data?.detail || "Login failed");
    }
  }

  return (
    <div className="auth-page">
      <form className="card auth-card" onSubmit={handleSubmit}>
        <h1>Log in</h1>
        {error && <div className="alert alert-error">{error}</div>}
        <label>
          Email
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        </label>
        <label>
          Password
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        </label>
        <button className="btn btn-primary" type="submit">
          Log in
        </button>
        <p className="muted">
          No account? <Link to="/register">Sign up</Link>
        </p>
        <p className="muted small">Demo admin: admin@college.edu / admin123</p>
      </form>
    </div>
  );
}
