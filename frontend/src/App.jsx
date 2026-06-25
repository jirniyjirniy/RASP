import { Routes, Route } from "react-router-dom";
import Storefront from "./pages/Storefront";
import AdminApp from "./admin/AdminApp";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Storefront />} />
      <Route path="/admin/*" element={<AdminApp />} />
    </Routes>
  );
}