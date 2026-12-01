import { useEffect, useState } from "react";
import { Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { Intro } from "./components/Intro";
import { Home } from "./components/Home";
import { LoanCategoryPage } from "./components/LoanCategoryPage";
import { EmiCalculatorPage } from "./components/EmiCalculatorPage";
import { FaqPage } from "./components/FaqPage";
import { Portal } from "./components/Portal";
import { Workspace } from "./components/Workspace";
import { PortalDemo } from "./components/PortalDemo";
import { CrediMate } from "./components/CrediMate";
import { ExpertSystemDemo } from "./components/ExpertSystemDemo";

const seenKey = "credivault.intro.v2.completed";

function hasSeenIntro() {
  try { return sessionStorage.getItem(seenKey) === "yes"; }
  catch { return false; }
}

export function App() {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [seen, setSeen] = useState(hasSeenIntro);
  const [chatPath, setChatPath] = useState<string | null>(null);
  const openChat = () => setChatPath(pathname);

  useEffect(() => {
    document.documentElement.scrollTop = 0;
  }, [pathname]);

  function enterPortal() {
    try { sessionStorage.setItem(seenKey, "yes"); } catch { /* The in-memory flag covers this visit. */ }
    setSeen(true);
    navigate("/login", { replace: true });
  }

  return (<>
    <Routes>
      <Route path="/" element={<Home onAskCrediMate={openChat} />} />
      <Route path="/loans/:slug" element={<LoanCategoryPage />} />
      <Route path="/emi-calculator" element={<EmiCalculatorPage />} />
      <Route path="/faqs" element={<FaqPage />} />
      <Route path="/expert-demo" element={<ExpertSystemDemo />} />
      <Route path="/intro" element={<Intro onDone={enterPortal} />} />
      <Route path="/login" element={seen
        ? <Portal onReplay={() => navigate("/intro")} />
        : <Navigate to="/intro" replace />} />
      <Route path="/workspace" element={<Workspace onAskCrediMate={openChat} />} />
      <Route path="/portal-preview/:role" element={<PortalDemo />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
    {pathname !== "/intro" && <CrediMate key={pathname} dialog={{ open: chatPath === pathname, onOpen: openChat, onClose: () => setChatPath(null) }} />}
  </>);
}
