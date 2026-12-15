import {
    createContext,
    useContext,
    useState,
    useEffect
} from "react";

import api from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
    const [token, setToken] = useState(
        () => sessionStorage.getItem("access_token")
    );

    const [user, setUser] = useState(() => {
        try {
            return JSON.parse(
                sessionStorage.getItem("user")
            );
        } catch {
            return null;
        }
    });

    const [loading, setLoading] = useState(true);

    function clearSession() {
        sessionStorage.removeItem("access_token");
        sessionStorage.removeItem("user");

        setToken(null);
        setUser(null);
    }

    function updateUser(updatedUser) {
        sessionStorage.setItem(
            "user",
            JSON.stringify(updatedUser)
        );

        setUser(updatedUser);
    }

    useEffect(() => {
        window.addEventListener(
            "auth-expired",
            clearSession
        );

        return () => {
            window.removeEventListener(
                "auth-expired",
                clearSession
            );
        };
    }, []);

    useEffect(() => {
        let active = true;

        async function verifySession() {
            if (!sessionStorage.getItem("access_token")) {
                if (active) {
                    clearSession();
                    setLoading(false);
                }

                return;
            }

            try {
                const response = await api.get("/users/me");

                if (active) {
                    updateUser(response.data);
                }
            } catch {
                if (active) {
                    clearSession();
                }
            } finally {
                if (active) {
                    setLoading(false);
                }
            }
        }

        verifySession();

        return () => {
            active = false;
        };
    }, []);

    useEffect(() => {
        if (!token) return;

        const interval = setInterval(async () => {
            try {
                await api.get("/auth/verify");
            } catch {
                // Invalid tokens are handled by the interceptor.
            }
        }, 30000);

        return () => clearInterval(interval);
    }, [token]);

    async function login(email, password) {
        const response = await api.post("/auth/login", {
            email,
            password
        });

        const { access_token, user } = response.data;

        sessionStorage.setItem(
            "access_token",
            access_token
        );

        setToken(access_token);
        updateUser(user);

        return user;
    }

    async function logout() {
        if (token) {
            await api.post("/auth/logout");
        }

        clearSession();
    }

    return (
        <AuthContext.Provider
            value={{
                token,
                user,
                login,
                logout,
                updateUser,
                loading,
                isAuthenticated: Boolean(token && user)
            }}
        >
            {children}
        </AuthContext.Provider>
    );
}

export function useAuth() {
    return useContext(AuthContext);
}