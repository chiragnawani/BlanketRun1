
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";

import Login from "./pages/Login";
import Register from "./pages/Register";

import VolunteerDashboard from "./pages/VolunteerDashboard";
import ShelterDashboard from "./pages/ShelterDashboard";
import CollectionPointDashboard from "./pages/CollectionPointDashboard";

import ProtectedRoute from "./components/ProtectedRoute";

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/login" />} />

        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />

        <Route
          path="/volunteer"
          element={
            <ProtectedRoute allowedRoles={["volunteer"]}>
              <VolunteerDashboard />
            </ProtectedRoute>
          }
        />

        <Route
          path="/shelter"
          element={
            <ProtectedRoute allowedRoles={["shelter"]}>
              <ShelterDashboard />
            </ProtectedRoute>
          }
        />

        <Route
          path="/collection-point"
          element={
            <ProtectedRoute allowedRoles={["collection_point"]}>
              <CollectionPointDashboard />
            </ProtectedRoute>
          }
        />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
