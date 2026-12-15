import {
    BrowserRouter,
    Routes,
    Route
} from "react-router-dom";

import { AuthProvider } from "./context/AuthContext";

import Navbar from "./components/Navbar";
import ProtectedRoute from "./components/ProtectedRoute";

import HomePage from "./pages/HomePage";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import ProfilePage from "./pages/ProfilePage";
import TrailsPage from "./pages/TrailsPage";
import CreateTrailPage from "./pages/CreateTrailPage";
import NotFoundPage from "./pages/NotFoundPage";

import "./App.css";

export default function App() {
    return (
        <BrowserRouter>
            <AuthProvider>
                <Navbar />

                <Routes>
                    <Route
                        path="/login"
                        element={<LoginPage />}
                    />

                    <Route
                        path="/register"
                        element={<RegisterPage />}
                    />

                    <Route
                        path="/"
                        element={
                            <ProtectedRoute>
                                <HomePage />
                            </ProtectedRoute>
                        }
                    />

                    <Route
                        path="/profile"
                        element={
                            <ProtectedRoute
                                allowedRoles={[
                                    "hiker",
                                    "author"
                                ]}
                            >
                                <ProfilePage />
                            </ProtectedRoute>
                        }
                    />

                    <Route
                        path="/trails"
                        element={
                            <ProtectedRoute>
                                <TrailsPage />
                            </ProtectedRoute>
                        }
                    />

                    <Route
                        path="/trails/new"
                        element={
                            <ProtectedRoute
                                allowedRoles={["author"]}
                            >
                                <CreateTrailPage />
                            </ProtectedRoute>
                        }
                    />

                    <Route
                        path="*"
                        element={<NotFoundPage />}
                    />
                </Routes>
            </AuthProvider>
        </BrowserRouter>
    );
}