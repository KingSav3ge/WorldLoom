import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Sparkle } from "lucide-react";

const links = [
  { label: "Manifesto", href: "/#manifesto", testid: "nav-manifesto-link" },
  { label: "WorldLoom", href: "/#worldloom", testid: "nav-worldloom-link" },
  { label: "Engine", href: "/#fulcrum", testid: "nav-fulcrum-link" },
  { label: "Waitlist", href: "/#waitlist", testid: "nav-waitlist-link" },
  { label: "Devlog", href: "/devlog", testid: "nav-devlog-link" },
  { label: "Press", href: "/press", testid: "nav-press-link" },
];

export const Navbar = () => {
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 40);
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <motion.header
      initial={{ y: -80, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: 0.9, ease: [0.16, 1, 0.3, 1], delay: 0.2 }}
      className={`fixed top-0 z-50 w-full px-6 md:px-12 py-4 flex items-center justify-between backdrop-blur-xl border-b transition-colors duration-500 ${
        scrolled ? "bg-[#080a10]/85 border-amber-400/15" : "bg-transparent border-transparent"
      }`}
    >
      <a href="/" data-testid="nav-logo" className="flex items-center gap-3">
        <img src="/tidemarch-logo.webp" alt="T!DEMarch Studios logo" className="h-9 w-9 rounded-full border border-gold/30 object-cover" />
        <span className="font-heading tracking-[0.08em] text-base md:text-lg text-slate-100 font-bold">
          <span className="text-gold">T!</span><span style={{textTransform: "none"}}>DEMarch</span>
          <span className="hidden sm:inline text-[10px] font-mono font-normal text-slate-500 tracking-[0.3em] ml-3 align-middle" style={{textTransform: "none"}}>Studios</span>
        </span>
      </a>

      <nav className="hidden lg:flex items-center gap-8">
        {links.map((l) => (
          <a
            key={l.href}
            href={l.href}
            data-testid={l.testid}
            className="text-[11px] font-mono uppercase tracking-[0.25em] text-slate-400 hover:text-gold transition-colors duration-300"
          >
            {l.label}
          </a>
        ))}
      </nav>

      <div className="flex items-center gap-4">
        <div className="hidden md:flex items-center gap-2 rounded-full border border-amber-400/25 bg-black/40 px-4 py-1.5">
          <span className="beacon h-1.5 w-1.5 rounded-full bg-gold" />
          <span className="text-[10px] font-mono tracking-[0.25em] text-amber-200/80">WORLDLOOM // 01</span>
        </div>
        <a
          href="/#waitlist"
          data-testid="nav-cta-button"
          className="btn-sheen inline-flex items-center gap-2 rounded-full border border-gold/60 bg-gold/10 px-5 py-2 text-[11px] font-mono uppercase tracking-[0.2em] text-gold hover:bg-gold hover:text-[#06070B] transition-colors duration-300"
        >
          <Sparkle className="h-3.5 w-3.5" />
          Access the Loom
        </a>
      </div>
    </motion.header>
  );
};
