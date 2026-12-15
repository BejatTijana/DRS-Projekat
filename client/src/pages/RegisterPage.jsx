import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api from "../services/api";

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

export default function RegisterPage() {
    const [form, setForm] = useState(initialForm);
    const [confirmPassword, setConfirmPassword] =
        useState("");
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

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

        if (form.password.length < 8) {
            setError(
                "Lozinka mora imati najmanje 8 karaktera."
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

    const fields = [
        ["first_name", "Ime", "text", 100],
        ["last_name", "Prezime", "text", 100],
        ["email", "Email", "email", 255],
        ["password", "Lozinka", "password", 128],
        ["birth_date", "Datum rođenja", "date"],
        ["country", "Država", "text", 100],
        ["street", "Ulica", "text", 150],
        ["street_number", "Broj", "text", 20]
    ];

    return (
        <section className="form-card">
            <h1>Registracija</h1>

            <p>Kreirajte svoj planinarski nalog.</p>

            {error && (
                <p className="error-message">
                    {error}
                </p>
            )}

            <form onSubmit={handleSubmit}>
                {fields.map(
                    ([name, label, type, maxLength]) => (
                        <label key={name}>
                            {label}

                            <input
                                name={name}
                                type={type}
                                value={form[name]}
                                onChange={handleChange}
                                maxLength={maxLength}
                                minLength={
                                    name === "password"
                                        ? 8
                                        : undefined
                                }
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

                <label>
                    Potvrdite lozinku

                    <input
                        type="password"
                        value={confirmPassword}
                        onChange={event =>
                            setConfirmPassword(
                                event.target.value
                            )
                        }
                        required
                    />
                </label>

                <button
                    type="submit"
                    disabled={loading}
                >
                    {loading
                        ? "Registracija..."
                        : "Registruj se"}
                </button>
            </form>

            <p>
                Već imate nalog?{" "}
                <Link to="/login">
                    Prijavite se
                </Link>
            </p>
        </section>
    );
}