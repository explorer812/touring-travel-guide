import { BrowserRouter, Routes, Route } from "react-router-dom";
import AssistantHome from "./views/AssistantHome";
import PlanDetail from "./views/PlanDetail";

export default function App() {
  return (
    <div className="min-h-screen bg-gray-200 flex justify-center">
      <div className="w-full max-w-md min-h-screen h-screen bg-cream-gray relative shadow-2xl overflow-hidden">
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<AssistantHome />} />
            <Route path="/plan/:id" element={<PlanDetail />} />
          </Routes>
        </BrowserRouter>
      </div>
    </div>
  );
}
