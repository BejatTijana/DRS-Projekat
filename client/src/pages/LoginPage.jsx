import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function LoginPage() {
    const { login } = useAuth();

    const navigate = useNavigate();

    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    async function handleSubmit(event) {
        event.preventDefault();

        setError("");
        setLoading(true);

        try {
            await login(email, password);

            navigate("/", {
                replace: true
            });

        } catch (error) {
            if (error.response?.status === 429) {
                const seconds =
                    error.response.data.retry_after || 900;

                const minutes = Math.ceil(seconds / 60);

                setError(
                    `Nalog je privremeno blokiran. ` +
                    `Pokušajte ponovo za ${minutes} min.`
                );
            } else {
                setError(
                    error.response?.data?.message ||
                    "Prijava nije uspjela."
                );
            }
        } finally {
            setLoading(false);
        }
    }

    return (
        <section className="form-card">
            <h1>Prijava</h1>

            <p>
                Dobro došli na platformu
                za planinarske staze.
            </p>

            {error && (
                <p className="error-message">
                    {error}
                </p>
            )}

            <form onSubmit={handleSubmit}>
                <label>
                    Email

                    <input
                        type="email"
                        value={email}
                        onChange={event =>
                            setEmail(event.target.value)
                        }
                        autoComplete="email"
                        required
                    />
                </label>

                <label>
                    Lozinka

                    <input
                        type="password"
                        value={password}
                        onChange={event =>
                            setPassword(event.target.value)
                        }
                        autoComplete="current-password"
                        required
                    />
                </label>

                <button
                    type="submit"
                    disabled={loading}
                >
                    {loading
                        ? "Prijavljivanje..."
                        : "Prijavi se"}
                </button>
            </form>

            <p>
                Nemate nalog?{" "}
                <Link to="/register">
                    Registrujte se
                </Link>
            </p>
        </section>
    );
}