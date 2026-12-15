import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const roleNames = {
    hiker: "Planinar",
    author: "Autor",
    admin: "Administrator"
};

export default function Navbar() {
    const {
        user,
        isAuthenticated,
        logout,
        loading
    } = useAuth();

    const navigate = useNavigate();

    const [error, setError] = useState("");

    async function handleLogout() {
        setError("");

        try {
            await logout();

            navigate("/login", {
                replace: true
            });
        } catch {
            setError(
                "Odjava nije uspjela. Pokušajte ponovo."
            );
        }
    }

    return (
        <nav className="navbar">
            <Link to="/" className="navbar-brand">
                Planinarske staze
            </Link>

            {!loading && (
                <div className="navbar-links">
                    {isAuthenticated ? (
                        <>
                            <Link to="/">Početna</Link>

                            <span>
                                {user.first_name} {user.last_name}
                            </span>

                            <span className="role-label">
                                {roleNames[user.role] || user.role}
                            </span>

                            <button onClick={handleLogout}>
                                Odjavi se
                            </button>
                        </>
                    ) : (
                        <Link to="/login">
                            Prijavi se
                        </Link>
                    )}
                </div>
            )}

            {error && (
                <p style={{ color: "red" }}>
                    {error}
                </p>
            )}
        </nav>
    );
}