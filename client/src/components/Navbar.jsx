import { useState } from "react";

import {
    Link,
    NavLink,
    useNavigate
} from "react-router-dom";

import { useAuth } from "../context/AuthContext";
import NotificationBell from "./NotificationBell";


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

                <span className="brand-symbol">

                    <svg
                        width="29"
                        height="29"
                        viewBox="0 0 40 40"
                        fill="none"
                        aria-hidden="true"
                    >
                        <path
                            d="M3 29 L15 10 L22 21 L28 14 L37 29 Z"
                            stroke="currentColor"
                            strokeWidth="1.5"
                            strokeLinejoin="round"
                        />

                        <path
                            d="M11 17 L15 10 L19 17"
                            stroke="currentColor"
                            strokeWidth="1.5"
                        />

                        <path
                            d="M4 33 H36"
                            stroke="currentColor"
                            strokeWidth="1"
                        />
                    </svg>

                </span>

                <span>
                    <span className="brand-name">
                        TRAG.
                    </span>

                    <span className="brand-subtitle">
                        PLANINARSKI ATLAS
                    </span>
                </span>

            </Link>

            {!loading && (

                <div className="navbar-links">

                    {isAuthenticated ? (

                        <>
                            <NavLink to="/" end>
                                Početna
                            </NavLink>

                            <NavLink to="/trails" end>
                                Istraži staze
                            </NavLink>

                            {user.role === "author" && (

                                <NavLink to="/trails/new">
                                    + Nova staza
                                </NavLink>

                            )}

                            {["hiker", "author"].includes(
                            user.role
                            ) && (
                                <>
                                    <NavLink to="/favorites">
                                        Omiljene staze
                                    </NavLink>

                                    <NavLink to="/diary">
                                        Moj dnevnik
                                    </NavLink>

                                    <NavLink to="/following">
                                        Praćene staze
                                    </NavLink>
                                </>
                            )}

                            {user.role === "admin" ? (

                                <NavLink to="/admin">
                                    Administracija
                                </NavLink>

                            ) : (

                                <NavLink to="/profile">
                                    Moj profil
                                </NavLink>

                            )}

                            {["hiker", "author"].includes(
                                user.role
                            ) && (
                                <NotificationBell />
                            )}

                            <div className="nav-user">

                                <strong>
                                    {user.first_name}{" "}
                                    {user.last_name}
                                </strong>

                                <span className="role-label">
                                    {roleNames[user.role]}
                                </span>

                            </div>

                            <button onClick={handleLogout}>
                                Odjavi se
                            </button>
                        </>

                    ) : (

                        <>
                            <NavLink to="/login">
                                Prijava
                            </NavLink>

                            <NavLink to="/register">
                                Registracija
                            </NavLink>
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
