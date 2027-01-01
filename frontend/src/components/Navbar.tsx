import { Link, NavLink } from "react-router-dom";
import type { User } from "../api/types";

export interface NavbarProps {
  user: User | null;
  onSignOut: () => void;
  isSigningOut?: boolean;
}

export function Navbar({ user, onSignOut, isSigningOut = false }: NavbarProps) {
  return (
    <header className="navbar">
      <div className="navbar-container">
        <Link to="/" className="navbar-logo">
          TaskTracker
        </Link>

        {user && (
          <nav className="navbar-links" aria-label="Main navigation">
            <NavLink to="/projects">Projects</NavLink>
            <NavLink to="/my-tasks">My Tasks</NavLink>
          </nav>
        )}

        {user && (
          <div className="navbar-user">
            <span className="navbar-username">{user.username}</span>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={onSignOut}
              disabled={isSigningOut}
            >
              {isSigningOut ? "Signing Out..." : "Sign Out"}
            </button>
          </div>
        )}
      </div>
    </header>
  );
}

export default Navbar;
