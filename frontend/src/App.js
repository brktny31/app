import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { Toaster } from "@/components/ui/sonner";
import { AuthProvider, useAuth } from "@/context/AuthContext";
import Login from "@/pages/Login";
import Layout from "@/components/Layout";
import Dashboard from "@/pages/Dashboard";
import EmailPage from "@/pages/Email";
import VideoPage from "@/pages/Video";
import SocialPage from "@/pages/Social";
import ReviewsPage from "@/pages/Reviews";
import HouseFinderPage from "@/pages/HouseFinder";

function Protected({ children }) {
  const { user, ready } = useAuth();
  if (!ready) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-cream">
        <div className="font-serif text-2xl text-green-deep animate-pulse">Bürokratix</div>
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  return children;
}

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route
            path="/"
            element={
              <Protected>
                <Layout />
              </Protected>
            }
          >
            <Route index element={<Dashboard />} />
            <Route path="email" element={<EmailPage />} />
            <Route path="video" element={<VideoPage />} />
            <Route path="social" element={<SocialPage />} />
            <Route path="reviews" element={<ReviewsPage />} />
            <Route path="house" element={<HouseFinderPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
      <Toaster position="top-right" />
    </AuthProvider>
  );
}

export default App;
