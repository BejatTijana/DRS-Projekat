import { useEffect, useState } from "react";

import api from "../services/api";
import { getImageUrl } from "../services/images";
import { useAuth } from "../context/AuthContext";

import "./ProfilePage.css";

const fields = [
    ["first_name", "Ime", "text", 100],
    ["last_name", "Prezime", "text", 100],
    ["email", "Email", "email", 255],
    ["birth_date", "Datum rođenja", "date"],
    ["country", "Država", "text", 100],
    ["street", "Ulica", "text", 150],
    ["street_number", "Broj", "text", 20]
];

function getFormData(user) {
    return {
        first_name: user.first_name || "",
        last_name: user.last_name || "",
        email: user.email || "",
        birth_date: user.birth_date || "",
        gender: user.gender || "",
        country: user.country || "",
        street: user.street || "",
        street_number: user.street_number || ""
    };
}

export default function ProfilePage() {
    const { user, updateUser } = useAuth();

    const [form, setForm] = useState(
        getFormData(user)
    );

    const [image, setImage] = useState(null);
    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");
    const [busy, setBusy] = useState(false);

    useEffect(() => {
        setForm(getFormData(user));
    }, [user]);

    function handleChange(event) {
        const { name, value } = event.target;

        setForm(previous => ({
            ...previous,
            [name]: value
        }));
    }

    function clearMessages() {
        setError("");
        setSuccess("");
    }

    async function handleSave(event) {
        event.preventDefault();

        clearMessages();
        setBusy(true);

        try {
            const response = await api.put(
                "/users/me",
                form
            );

            updateUser(response.data.user);

            setSuccess(
                "Profil je uspješno ažuriran."
            );

        } catch (error) {
            setError(
                error.response?.data?.message ||
                "Izmjena profila nije uspjela."
            );
        } finally {
            setBusy(false);
        }
    }

    async function handleImageUpload(event) {
        event.preventDefault();

        clearMessages();

        if (!image) {
            setError("Izaberite sliku.");
            return;
        }

        if (image.size > 5 * 1024 * 1024) {
            setError(
                "Slika ne smije biti veća od 5 MB."
            );
            return;
        }

        const formData = new FormData();

        formData.append("image", image);

        setBusy(true);

        try {
            const response = await api.post(
                "/users/me/image",
                formData,
                {
                    headers: {
                        "Content-Type": "multipart/form-data"
                    }
                }
            );

            updateUser(response.data.user);

            setSuccess(
                "Profilna slika je uspješno postavljena."
            );

            setImage(null);

        } catch (error) {
            setError(
                error.response?.data?.message ||
                "Dodavanje slike nije uspjelo."
            );
        } finally {
            setBusy(false);
        }
    }

    async function requestAuthorRole() {
        clearMessages();
        setBusy(true);

        try {
            await api.post("/role-requests", {});

            setSuccess(
                "Zahtjev je uspješno poslat administratoru."
            );

        } catch (error) {
            setError(
                error.response?.data?.message ||
                "Slanje zahtjeva nije uspjelo."
            );
        } finally {
            setBusy(false);
        }
    }

    return (
        <main className="page-container">
            <h1>Moj profil</h1>

            {error && (
                <p className="error-message">
                    {error}
                </p>
            )}

            {success && (
                <p className="success-message">
                    {success}
                </p>
            )}

            <div className="profile-layout">
                <section className="panel profile-summary">

                    {user.profile_image ? (
                        <img
                            className="profile-avatar"
                            src={getImageUrl(
                                user.profile_image
                            )}
                            alt="Profilna slika"
                        />
                    ) : (
                        <div className="profile-avatar-placeholder">
                            {user.first_name?.[0]}
                            {user.last_name?.[0]}
                        </div>
                    )}

                    <h2>
                        {user.first_name} {user.last_name}
                    </h2>

                    <p>{user.email}</p>

                    <p>
                        {user.role === "author"
                            ? "Autor"
                            : "Planinar"}
                    </p>

                    <form onSubmit={handleImageUpload}>
                        <input
                            type="file"
                            accept="image/jpeg,image/png,image/webp"
                            onChange={event =>
                                setImage(
                                    event.target.files[0]
                                )
                            }
                        />

                        <button
                            className="primary-button"
                            type="submit"
                            disabled={busy || !image}
                        >
                            Promijeni sliku
                        </button>
                    </form>

                    {user.role === "hiker" && (
                        <div className="author-request">
                            <h3>Postani autor</h3>

                            <p>
                                Pošalji zahtjev administratoru
                                za objavljivanje novih staza.
                            </p>

                            <button
                                className="primary-button"
                                onClick={requestAuthorRole}
                                disabled={busy}
                            >
                                Pošalji zahtjev
                            </button>
                        </div>
                    )}
                </section>

                <section className="form-card profile-form">
                    <h2>Uredi podatke</h2>

                    <form onSubmit={handleSave}>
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

                        <button
                            type="submit"
                            disabled={busy}
                        >
                            Sačuvaj izmjene
                        </button>
                    </form>
                </section>
            </div>
        </main>
    );
}