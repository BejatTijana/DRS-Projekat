import axios from "axios";

const api = axios.create({
    baseURL:
        import.meta.env.VITE_API_URL ||
        "http://localhost:5000/api",

    headers: {
        "Content-Type": "application/json"
    }
});

api.interceptors.request.use((config) => {
    const token = sessionStorage.getItem("access_token");

    if (
        token &&
        config.url !== "/auth/login" &&
        config.url !== "/auth/register"
    ) {
        config.headers.Authorization = `Bearer ${token}`;
    }

    return config;
});

api.interceptors.response.use(
    (response) => response,

    (error) => {
        const status = error.response?.status;
        const url = error.config?.url;

        const requestAuthorization =
            error.config?.headers?.Authorization;

        const currentToken =
            sessionStorage.getItem("access_token");

        if (
            (status === 401 || status === 422) &&
            url !== "/auth/login" &&
            url !== "/auth/register" &&
            currentToken &&
            requestAuthorization === `Bearer ${currentToken}`
        ) {
            sessionStorage.removeItem("access_token");
            sessionStorage.removeItem("user");

            window.dispatchEvent(
                new Event("auth-expired")
            );
        }

        return Promise.reject(error);
    }
);

export default api;