import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../AuthContext";

export default function NavBar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/login");
  }

  return (
    <nav className="navbar">
      <Link to="/" className="brand">
        College Enrollment
      </Link>
      <div className="nav-links">
        {user && user.role !== "admin" && (
          <>
            <Link to="/programs">Programs</Link>
            <Link to="/applications">My Applications</Link>
          </>
        )}
        {user && user.role === "admin" && <Link to="/admin">Admin Dashboard</Link>}
        {user ? (
          <>
            <span className="nav-user">{user.full_name}</span>
            <button className="btn btn-ghost" onClick={handleLogout}>
              Log out
            </button>
          </>
        ) : (
          <>
            <Link to="/login">Log in</Link>
            <Link to="/register" className="btn btn-primary">
              Sign up
            </Link>
          </>
        )}
      </div>
    </nav>
  );
}
