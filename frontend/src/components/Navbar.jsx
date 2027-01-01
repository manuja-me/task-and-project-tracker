
import { Link, NavLink } from 'react-router-dom';

function Navbar({ user, onSignOut }) {
  return (
    <header className="navbar">
      <div className="navbar-container">

      
        <Link to="/" className="navbar-logo">
          TaskTracker
        </Link>

  
        <nav className="navbar-links" aria-label="Main navigation">
          {user && (
            <>
              <NavLink to="/projects">
                Projects
              </NavLink>

              <NavLink to="/tasks">
                My Tasks
              </NavLink>
            </>
          )}
        </nav>

       
        {user && (
          <div className="navbar-user">
            <span className="navbar-username">
              {user.name}
            </span>

            <button
              type="button"
              className="btn btn-secondary"
              onClick={onSignOut}
            >
              Sign Out
            </button>
          </div>
        )}

      </div>
    </header>
  );
}

export default Navbar;
