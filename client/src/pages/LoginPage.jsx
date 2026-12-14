import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function LoginPage() {
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    const { login } = useAuth();
    const navigate = useNavigate();

    async function handleSubmit(event) {
        event.preventDefault();

        setError("");
        setLoading(true);

        try {
            await login(email, password);
            navigate("/");
        } catch (err) {
            if (err.response?.status === 429) {
                const seconds =
                    err.response.data.retry_after || 0;

                setError(
                    `Nalog je privremeno zaključan. Pokušajte za ${Math.ceil(seconds / 60)} min.`
                );
            } else {
                setError(
                    err.response?.data?.message ||
                    "Prijava nije uspjela."
                );
            }
        } finally {
            setLoading(false);
        }
    }

    return (
        <div>
            <h1>Prijava</h1>

            <form onSubmit={handleSubmit}>
                <div>
                    <label>Email</label>

                    <input
                        type="email"
                        value={email}
                        onChange={(e) =>
                            setEmail(e.target.value)
                        }
                        required
                    />
                </div>

                <div>
                    <label>Lozinka</label>

                    <input
                        type="password"
                        value={password}
                        onChange={(e) =>
                            setPassword(e.target.value)
                        }
                        required
                    />
                </div>

                {error && (
                    <p style={{ color: "red" }}>
                        {error}
                    </p>
                )}

                <button type="submit" disabled={loading}>
                    {loading ? "Prijavljivanje..." : "Prijavi se"}
                </button>
            </form>
        </div>
    );
}