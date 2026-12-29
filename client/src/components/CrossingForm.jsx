import { useState } from "react";
import api from "../services/api";
import "./Crossings.css";

export const weatherNames = {
    sunny: "Sunčano",
    cloudy: "Oblačno",
    rain: "Kiša",
    snow: "Snijeg",
    fog: "Magla"
};

export function formatDuration(minutes) {
    return `${Math.floor(minutes / 60)} h ${minutes % 60} min`;
}

function today() {
    const date = new Date();

    return [
        date.getFullYear(),
        String(date.getMonth() + 1).padStart(2, "0"),
        String(date.getDate()).padStart(2, "0")
    ].join("-");
}

export default function CrossingForm({
    trailId,
    crossing = null,
    onSaved,
    onCancel
}) {
    const [form, setForm] = useState({
        crossing_date: crossing?.crossing_date || today(),
        hours: crossing
            ? Math.floor(crossing.duration_minutes / 60)
            : "",
        minutes: crossing
            ? crossing.duration_minutes % 60
            : 0,
        distance_km: crossing?.distance_km || "",
        weather: crossing?.weather || "sunny"
    });

    const [image, setImage] = useState(null);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState("");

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

        const duration =
            Number(form.hours) * 60 +
            Number(form.minutes);

        if (duration <= 0) {
            setError("Trajanje mora biti veće od nule.");
            return;
        }

        if (image && image.size > 5 * 1024 * 1024) {
            setError("Fotografija ne smije biti veća od 5 MB.");
            return;
        }

        const data = {
            crossing_date: form.crossing_date,
            duration_minutes: duration,
            distance_km: Number(form.distance_km),
            weather: form.weather
        };

        setBusy(true);

        try {
            if (crossing) {
                await api.put(
                    `/crossings/${crossing.id}`,
                    data
                );
            } else {
                const body = new FormData();

                body.append("data", JSON.stringify(data));

                if (image) {
                    body.append("image", image);
                }

                await api.post(
                    `/trails/${trailId}/crossings`,
                    body,
                    {
                        headers: {
                            "Content-Type": "multipart/form-data"
                        }
                    }
                );
            }

            await onSaved();

        } catch (error) {
            setError(
                error.response?.data?.message ||
                "Čuvanje prelaska nije uspjelo."
            );
        } finally {
            setBusy(false);
        }
    }

    return (
        <form
            className="crossing-form"
            onSubmit={handleSubmit}
        >
            <h3>
                {crossing
                    ? "Izmijeni prelazak"
                    : "Evidentiraj prelazak"}
            </h3>

            {error && (
                <p className="error-message">{error}</p>
            )}

            <div className="crossing-form-grid">

                <label>
                    Datum prelaska
                    <input
                        type="date"
                        name="crossing_date"
                        value={form.crossing_date}
                        max={today()}
                        onChange={handleChange}
                        required
                    />
                </label>

                <label>
                    Trajanje – sati
                    <input
                        type="number"
                        name="hours"
                        min="0"
                        step="1"
                        value={form.hours}
                        onChange={handleChange}
                        required
                    />
                </label>

                <label>
                    Trajanje – minuti
                    <input
                        type="number"
                        name="minutes"
                        min="0"
                        max="59"
                        step="1"
                        value={form.minutes}
                        onChange={handleChange}
                        required
                    />
                </label>

                <label>
                    Pređena udaljenost (km)
                    <input
                        type="number"
                        name="distance_km"
                        min="0.001"
                        step="any"
                        value={form.distance_km}
                        onChange={handleChange}
                        required
                    />
                </label>

                <label>
                    Vremenski uslovi
                    <select
                        name="weather"
                        value={form.weather}
                        onChange={handleChange}
                    >
                        {Object.entries(weatherNames).map(
                            ([value, label]) => (
                                <option key={value} value={value}>
                                    {label}
                                </option>
                            )
                        )}
                    </select>
                </label>

                {!crossing && (
                    <label>
                        Fotografija (opciono)
                        <input
                            type="file"
                            accept="image/jpeg,image/png,image/webp"
                            onChange={event =>
                                setImage(
                                    event.target.files[0] || null
                                )
                            }
                        />
                    </label>
                )}

            </div>

            <div className="crossing-actions">
                <button
                    type="submit"
                    className="primary-button"
                    disabled={busy}
                >
                    {busy ? "Čuvanje..." : "Sačuvaj prelazak"}
                </button>

                <button
                    type="button"
                    disabled={busy}
                    onClick={onCancel}
                >
                    Otkaži
                </button>
            </div>
        </form>
    );
}