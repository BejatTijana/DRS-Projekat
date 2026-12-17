
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import AuthLayout from "../components/AuthLayout";

export default function LoginPage() {
    const { login } = useAuth();
    const navigate = useNavigate();

    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [showPassword, setShowPassword] = useState(false);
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
        <AuthLayout mode="login">

            <div className="auth-form-content">

                <div className="auth-heading">
                    <span className="auth-kicker">
                        NASTAVI SVOJE PUTOVANJE
                    </span>

                    <h1>
                        Dobro došli
                        <em>nazad.</em>
                    </h1>

                    <p>
                        Tvoj sljedeći pravac čeka da ga otkriješ.
                    </p>
                </div>

                {error && (
                    <p
                        className="error-message auth-error"
                        role="alert"
                    >
                        {error}
                    </p>
                )}

                <form
                    className="auth-fields"
                    onSubmit={handleSubmit}
                >
                    <label>
                        Email adresa

                        <input
                            type="email"
                            value={email}
                            onChange={event =>
                                setEmail(event.target.value)
                            }
                            placeholder="ime@email.com"
                            autoComplete="email"
                            required
                        />
                    </label>

                    <label>
                        Lozinka

                        <div className="auth-password">
                            <input
                                type={
                                    showPassword
                                        ? "text"
                                        : "password"
                                }
                                value={password}
                                onChange={event =>
                                    setPassword(event.target.value)
                                }
                                placeholder="Unesite lozinku"
                                autoComplete="current-password"
                                required
                            />

                            <button
                                type="button"
                                className="password-toggle"
                                aria-pressed={showPassword}
                                onClick={() =>
                                    setShowPassword(previous =>
                                        !previous
                                    )
                                }
                            >
                                {showPassword
                                    ? "Sakrij"
                                    : "Prikaži"}
                            </button>
                        </div>
                    </label>

                    <button
                        className="auth-submit"
                        type="submit"
                        disabled={loading}
                    >
                        <span>
                            {loading
                                ? "Prijavljivanje..."
                                : "Prijavi se"}
                        </span>

                        <span>↗</span>
                    </button>

                </form>

                <div className="auth-switch">
                    <p>Još nemaš svoj nalog?</p>

                    <Link to="/register">
                        Postani dio zajednice ↗
                    </Link>
                </div>

            </div>

        </AuthLayout>
    );
}
