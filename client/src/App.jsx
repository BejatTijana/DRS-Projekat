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
import TrailDetailsPage from "./pages/TrailDetailsPage";
import FavoritesPage from "./pages/FavoritesPage";
import FollowingPage from "./pages/FollowingPage";
import AuthorProfilePage from "./pages/AuthorProfilePage";
import AdminPage from "./pages/AdminPage";
import NotFoundPage from "./pages/NotFoundPage";

import "./App.css";
import "./AtlasTheme.css";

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
                                allowedRoles={["hiker", "author"]}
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
                        path="/trails/:id"
                        element={
                            <ProtectedRoute>
                                <TrailDetailsPage />
                            </ProtectedRoute>
                        }
                    />

                    <Route
                        path="/trails/:id/edit"
                        element={
                            <ProtectedRoute
                                allowedRoles={["author"]}
                            >
                                <CreateTrailPage />
                            </ProtectedRoute>
                        }
                    />

                    <Route
                        path="/favorites"
                        element={
                            <ProtectedRoute
                                allowedRoles={["hiker", "author"]}
                            >
                                <FavoritesPage />
                            </ProtectedRoute>
                        }
                    />

                    <Route
                        path="/following"
                        element={
                            <ProtectedRoute
                                allowedRoles={["hiker", "author"]}
                            >
                                <FollowingPage />
                            </ProtectedRoute>
                        }
                    />

                    <Route
                        path="/authors/:id"
                        element={
                            <ProtectedRoute>
                                <AuthorProfilePage />
                            </ProtectedRoute>
                        }
                    />

                    <Route
                        path="/admin"
                        element={
                            <ProtectedRoute
                                allowedRoles={["admin"]}
                            >
                                <AdminPage />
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