import { createContext, useContext, useState } from "react";
import api from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
    const [token, setToken] = useState(
        () => sessionStorage.getItem("access_token")
    );

    const [user, setUser] = useState(() => {
        try {
            return JSON.parse(sessionStorage.getItem("user"));
        } catch {
            return null;
        }
    });

    async function login(email, password) {
        const response = await api.post("/auth/login", {
            email,
            password
        });

        const { access_token, user } = response.data;

        sessionStorage.setItem("access_token", access_token);
        sessionStorage.setItem("user", JSON.stringify(user));

        setToken(access_token);
        setUser(user);

        return user;
    }

    async function logout() {
        if (token) {
            await api.post("/auth/logout", {}, {
                headers: {
                    Authorization: `Bearer ${token}`
                }
            });
        }

        sessionStorage.removeItem("access_token");
        sessionStorage.removeItem("user");

        setToken(null);
        setUser(null);
    }

    return (
        <AuthContext.Provider
            value={{
                token,
                user,
                login,
                logout,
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