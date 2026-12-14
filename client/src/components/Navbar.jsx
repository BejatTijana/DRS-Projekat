import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function Navbar() {
    const { user, isAuthenticated, logout } = useAuth();
    const navigate = useNavigate();

    const [error, setError] = useState("");

    async function handleLogout() {
        setError("");

        try {
            await logout();
            navigate("/login", { replace: true });
        } catch {
            setError("Odjava nije uspjela. Pokušajte ponovo.");
        }
    }

    return (
        <nav>
            <Link to="/">Početna</Link>

            {isAuthenticated ? (
                <>
                    <span>
                        {user.first_name} {user.last_name}
                    </span>

                    <span>Uloga: {user.role}</span>

                    <button onClick={handleLogout}>
                        Odjavi se
                    </button>
                </>
            ) : (
                <Link to="/login">Prijavi se</Link>
            )}

            {error && (
                <p style={{ color: "red" }}>{error}</p>
            )}
        </nav>
    );
}