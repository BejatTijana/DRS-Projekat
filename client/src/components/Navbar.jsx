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
            setError("Odjava nije uspjela.");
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
                            <Link to="/">
                                Početna
                            </Link>

                            <Link to="/trails">
                                Staze
                            </Link>

                            {user.role === "author" && (
                                <Link to="/trails/new">
                                    Nova staza
                                </Link>
                            )}

                            {["hiker", "author"].includes(user.role) && (
                                <Link to="/favorites">
                                    Omiljene staze
                                </Link>
                            )}

                            {user.role === "admin" ? (
                                <Link to="/admin">
                                    Administracija
                                </Link>
                            ) : (
                                <Link to="/profile">
                                    Moj profil
                                </Link>
                            )}

                            <span>
                                {user.first_name} {user.last_name}
                            </span>

                            <span className="role-label">
                                {roleNames[user.role]}
                            </span>

                            <button onClick={handleLogout}>
                                Odjavi se
                            </button>
                        </>
                    ) : (
                        <>
                            <Link to="/login">
                                Prijava
                            </Link>

                            <Link to="/register">
                                Registracija
                            </Link>
                        </>
                    )}
                </div>
            )}

            {error && (
                <p className="error-message">
                    {error}
                </p>
            )}
        </nav>
    );
}