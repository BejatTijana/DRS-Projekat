import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function ProtectedRoute({
    children,
    allowedRoles
}) {
    const {
        user,
        loading,
        isAuthenticated
    } = useAuth();

    if (loading) {
        return (
            <main className="page-container">
                <p>Učitavanje...</p>
            </main>
        );
    }

    if (!isAuthenticated) {
        return <Navigate to="/login" replace />;
    }

    if (
        allowedRoles &&
        !allowedRoles.includes(user.role)
    ) {
        return (
            <main className="page-container">
                <section className="panel">
                    <h1>403</h1>

                    <h2>Pristup nije dozvoljen</h2>

                    <p>
                        Nemate odgovarajuću ulogu
                        za pristup ovoj stranici.
                    </p>
                </section>
            </main>
        );
    }

    return children;
}