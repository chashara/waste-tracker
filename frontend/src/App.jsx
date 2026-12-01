import { BrowserRouter, Navigate, NavLink, Route, Routes, useNavigate } from "react-router-dom";
import { logout } from "./api";
import { useLoggedIn } from "./auth";
import DashboardPage from "./pages/DashboardPage";
import EntryPage from "./pages/EntryPage";
import LoginPage from "./pages/LoginPage";
import ManagePage from "./pages/ManagePage";

const todayLabel = new Date().toLocaleDateString("en-GB", {
  weekday: "long",
  day: "numeric",
  month: "long",
  year: "numeric",
});

// Pages only the manager can open: everyone else is sent to the login page
function ManagerOnly({ children }) {
  const loggedIn = useLoggedIn();
  return loggedIn ? children : <Navigate to="/login" replace />;
}

function Nav() {
  const loggedIn = useLoggedIn();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/");
  }

  return (
    <nav className="site-nav">
      <div className="wrap">
        <NavLink to="/" end>
          Enter waste
        </NavLink>
        {loggedIn && <NavLink to="/dashboard">Dashboard</NavLink>}
        {loggedIn && <NavLink to="/manage">Manage</NavLink>}
        {loggedIn ? (
          <button type="button" className="nav-logout" onClick={handleLogout}>
            Log out
          </button>
        ) : (
          <NavLink to="/login" className="nav-logout">
            Manager login
          </NavLink>
        )}
      </div>
    </nav>
  );
}

function LoginRoute() {
  const loggedIn = useLoggedIn();
  return loggedIn ? <Navigate to="/dashboard" replace /> : <LoginPage />;
}

export default function App() {
  return (
    <BrowserRouter>
      <div className="site-strip">
        <div className="wrap">
          <span>Food waste tracking</span>
          <span>{todayLabel}</span>
        </div>
      </div>

      <header className="site-header">
        <div className="wrap">
          <span className="brand">Caffitella Waste Tracker</span>
        </div>
      </header>

      <Nav />

      <main className="container">
        <Routes>
          <Route path="/" element={<EntryPage />} />
          <Route path="/login" element={<LoginRoute />} />
          <Route
            path="/dashboard"
            element={
              <ManagerOnly>
                <DashboardPage />
              </ManagerOnly>
            }
          />
          <Route
            path="/manage"
            element={
              <ManagerOnly>
                <ManagePage />
              </ManagerOnly>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>

      <footer className="site-footer">Application Created By Chashara</footer>
    </BrowserRouter>
  );
}