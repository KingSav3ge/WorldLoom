import { useEffect } from "react";
import Lenis from "lenis";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import "@/App.css";
import { Navbar } from "./components/Navbar";
import { Hero } from "./components/Hero";
import { Marquee } from "./components/Marquee";
import { WorldLoom } from "./components/WorldLoom";
import { EngineShowcase } from "./components/EngineShowcase";
import { Manifesto } from "./components/Manifesto";
import { Waitlist } from "./components/Waitlist";
import { Footer } from "./components/Footer";
import { KickstarterBlock, DevlogTeaser, TryItNowBlock } from "./components/Extras";
import Admin from "./components/Admin";
import DevlogList from "./pages/DevlogList";
import DevlogPost from "./pages/DevlogPost";
import Press from "./pages/Press";
import Privacy from "./pages/Privacy";
import Unsubscribe from "./pages/Unsubscribe";

function Landing() {
  useEffect(() => {
    const lenis = new Lenis({ lerp: 0.09, wheelMultiplier: 1.05 });
    let raf;
    const loop = (time) => {
      lenis.raf(time);
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);

    const onAnchor = (e) => {
      const a = e.target.closest('a[href^="#"]');
      if (!a) return;
      const el = document.querySelector(a.getAttribute("href"));
      if (el) {
        e.preventDefault();
        lenis.scrollTo(el, { offset: -70, duration: 1.4 });
      }
    };
    document.addEventListener("click", onAnchor);

    return () => {
      cancelAnimationFrame(raf);
      document.removeEventListener("click", onAnchor);
      lenis.destroy();
    };
  }, []);

  return (
    <div className="grain min-h-screen bg-[#06070B] text-slate-100">
      <Navbar />
      <main>
        <Hero />
        <Marquee />
        <WorldLoom />
        <EngineShowcase />
        <Manifesto />
        <Waitlist />
        <TryItNowBlock />
        <KickstarterBlock />
        <DevlogTeaser />
      </main>
      <Footer />
    </div>
  );
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/admin" element={<Admin />} />
        <Route path="/devlog" element={<DevlogList />} />
        <Route path="/devlog/:slug" element={<DevlogPost />} />
        <Route path="/press" element={<Press />} />
        <Route path="/privacy" element={<Privacy />} />
        <Route path="/unsubscribe" element={<Unsubscribe />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
