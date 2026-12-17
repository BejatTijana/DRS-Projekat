
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api from "../services/api";
import AuthLayout from "../components/AuthLayout";

const initialForm = {
    first_name: "",
    last_name: "",
    email: "",
    password: "",
    birth_date: "",
    gender: "",
    country: "",
    street: "",
    street_number: ""
};

const fields = [
    ["first_name", "Ime", "text", 100],
    ["last_name", "Prezime", "text", 100],
    ["email", "Email adresa", "email", 255],
    ["birth_date", "Datum rođenja", "date"],
    ["country", "Država", "text", 100],
    ["street", "Ulica", "text", 150],
    ["street_number", "Broj", "text", 20]
];

export default function RegisterPage() {
    const [form, setForm] = useState(initialForm);

    const [confirmPassword, setConfirmPassword] =
        useState("");

    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    const [showPassword, setShowPassword] =
        useState(false);

    const navigate = useNavigate();

    function handleChange(event) {
        const { name, value } = event.target;

        setForm(previous => ({
            ...previous,
            [name]: value
        }));
    }

    async function handleSubmit(event) {
        event.preventDefault();
        setError("");

        if (
            form.password.length < 8 ||
            form.password.length > 128
        ) {
            setError(
                "Lozinka mora imati između 8 i 128 karaktera."
            );
            return;
        }

        if (form.password !== confirmPassword) {
            setError("Lozinke se ne podudaraju.");
            return;
        }

        setLoading(true);

        try {
            await api.post("/auth/register", form);

            navigate("/login", {
                replace: true
            });

        } catch (error) {
            setError(
                error.response?.data?.message ||
                "Registracija nije uspjela."
            );
        } finally {
            setLoading(false);
        }
    }

    return (
        <AuthLayout mode="register">

            <div className="auth-form-content">

                <div className="auth-heading">

                    <span className="auth-kicker">
                        POČETAK NOVOG PUTOVANJA
                    </span>

                    <h1>
                        Tvoj prvi
                        <em>trag.</em>
                    </h1>

                    <p>
                        Kreiraj nalog i postani dio zajednice
                        koja bira prirodu.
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

                    <div className="auth-section-title">
                        <span>01</span>
                        Lični podaci
                    </div>

                    <div className="auth-form-grid">

                        {fields.map(
                            ([name, label, type, maxLength]) => (
                                <label
                                    key={name}
                                    className={
                                        name === "email"
                                            ? "auth-full-width"
                                            : ""
                                    }
                                >
                                    {label}

                                    <input
                                        name={name}
                                        type={type}
                                        value={form[name]}
                                        onChange={handleChange}
                                        maxLength={maxLength}
                                        max={
                                            type === "date"
                                                ? new Date()
                                                    .toISOString()
                                                    .split("T")[0]
                                                : undefined
                                        }
                                        required
                                    />
                                </label>
                            )
                        )}

                        <label>
                            Pol

                            <select
                                name="gender"
                                value={form.gender}
                                onChange={handleChange}
                                required
                            >
                                <option value="">
                                    Izaberite pol
                                </option>

                                <option value="female">
                                    Ženski
                                </option>

                                <option value="male">
                                    Muški
                                </option>

                                <option value="other">
                                    Ostalo
                                </option>
                            </select>
                        </label>

                    </div>

                    <div className="auth-section-title">
                        <span>02</span>
                        Sigurnost naloga
                    </div>

                    <div className="auth-form-grid">

                        <label>
                            Lozinka

                            <input
                                name="password"
                                type={
                                    showPassword
                                        ? "text"
                                        : "password"
                                }
                                value={form.password}
                                onChange={handleChange}
                                minLength={8}
                                maxLength={128}
                                autoComplete="new-password"
                                placeholder="Min. 8 karaktera"
                                required
                            />
                        </label>

                        <label>
                            Potvrdi lozinku

                            <input
                                type={
                                    showPassword
                                        ? "text"
                                        : "password"
                                }
                                value={confirmPassword}
                                onChange={event =>
                                    setConfirmPassword(
                                        event.target.value
                                    )
                                }
                                maxLength={128}
                                autoComplete="new-password"
                                required
                            />
                        </label>

                    </div>

                    <label className="auth-checkbox">
                        <input
                            type="checkbox"
                            checked={showPassword}
                            onChange={event =>
                                setShowPassword(
                                    event.target.checked
                                )
                            }
                        />

                        Prikaži lozinke
                    </label>

                    <button
                        className="auth-submit"
                        type="submit"
                        disabled={loading}
                    >
                        <span>
                            {loading
                                ? "Registracija..."
                                : "Kreiraj nalog"}
                        </span>

                        <span>↗</span>
                    </button>

                </form>

                <div className="auth-switch">
                    <p>Već imaš svoj nalog?</p>

                    <Link to="/login">
                        Prijavi se ↗
                    </Link>
                </div>

            </div>

        </AuthLayout>
    );
}
