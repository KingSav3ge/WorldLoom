import { useEffect, useRef, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Sparkle, Menu, X } from "lucide-react";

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
  const [mobileOpen, setMobileOpen] = useState(false);
  const menuToggleRef = useRef(null);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 40);
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    const closeOnEscape = (event) => {
      if (event.key === "Escape" && mobileOpen) {
        setMobileOpen(false);
        menuToggleRef.current?.focus();
      }
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [mobileOpen]);

  const closeMenu = () => setMobileOpen(false);

  return (
    <motion.header
      initial={{ y: -80, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: 0.9, ease: [0.16, 1, 0.3, 1], delay: 0.2 }}
      className={`fixed top-0 z-50 w-full px-6 md:px-12 py-4 flex items-center justify-between backdrop-blur-xl border-b transition-colors duration-500 ${
        scrolled || mobileOpen ? "bg-[#080a10]/95 border-amber-400/15" : "bg-transparent border-transparent"
      }`}
    >
      <a href="/" data-testid="nav-logo" onClick={closeMenu} className="flex items-center gap-3">
        <img src="/tidemarch-logo.webp" alt="T!DEMarch Studios logo" className="h-9 w-9 rounded-full border border-gold/30 object-cover" />
        <span className="font-heading tracking-[0.08em] text-base md:text-lg text-slate-100 font-bold">
          <span className="text-gold">T!</span><span style={{textTransform: "none"}}>DEMarch</span>
          <span className="hidden sm:inline text-[10px] font-mono font-normal text-slate-500 tracking-[0.3em] ml-3 align-middle" style={{textTransform: "none"}}>Studios</span>
        </span>
      </a>

      <nav aria-label="Main navigation" className="hidden lg:flex items-center gap-8">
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

      <div className="flex items-center gap-3">
        <div className="hidden md:flex items-center gap-2 rounded-full border border-amber-400/25 bg-black/40 px-4 py-1.5">
          <span className="beacon h-1.5 w-1.5 rounded-full bg-gold" />
          <span className="text-[10px] font-mono tracking-[0.25em] text-amber-200/80">WORLDLOOM // 01</span>
        </div>
        <a
          href="/#waitlist"
          onClick={closeMenu}
          data-testid="nav-cta-button"
          className="hidden sm:inline-flex btn-sheen items-center gap-2 rounded-full border border-gold/60 bg-gold/10 px-5 py-2 text-[11px] font-mono uppercase tracking-[0.2em] text-gold hover:bg-gold hover:text-[#06070B] transition-colors duration-300"
        >
          <Sparkle className="h-3.5 w-3.5" />
          Access the Loom
        </a>
        <button
          ref={menuToggleRef}
          type="button"
          className="inline-flex lg:hidden h-10 w-10 items-center justify-center rounded-full border border-gold/40 text-gold hover:bg-gold/10 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-gold"
          aria-label={mobileOpen ? "Close navigation menu" : "Open navigation menu"}
          aria-expanded={mobileOpen}
          aria-controls="mobile-navigation"
          onClick={() => setMobileOpen((open) => !open)}
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      <AnimatePresence>
        {mobileOpen && (
          <motion.nav
            id="mobile-navigation"
            aria-label="Mobile navigation"
            initial={{ opacity: 0, y: -8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            transition={{ duration: 0.18 }}
            className="absolute left-0 right-0 top-full border-b border-amber-400/15 bg-[#080a10]/98 px-6 py-5 shadow-2xl lg:hidden"
          >
            <div className="mx-auto flex max-w-xl flex-col">
              {links.map((l) => (
                <a
                  key={l.href}
                  href={l.href}
                  data-testid={`mobile-${l.testid}`}
                  onClick={closeMenu}
                  className="border-b border-slate-800/70 py-4 text-xs font-mono uppercase tracking-[0.22em] text-slate-300 transition-colors hover:text-gold"
                >
                  {l.label}
                </a>
              ))}
              <a
                href="/#waitlist"
                onClick={closeMenu}
                className="mt-5 inline-flex items-center justify-center gap-2 rounded-full border border-gold/60 bg-gold/10 px-5 py-3 text-xs font-mono uppercase tracking-[0.2em] text-gold"
              >
                <Sparkle className="h-3.5 w-3.5" />
                Access the Loom
              </a>
            </div>
          </motion.nav>
        )}
      </AnimatePresence>
    </motion.header>
  );
};
