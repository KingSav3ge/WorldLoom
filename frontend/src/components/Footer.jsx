import { ArrowUpRight } from "lucide-react";
import { site } from "../siteConfig";

export const Footer = () => (
  <footer className="relative overflow-hidden border-t border-amber-400/10 bg-[#040507] px-6 md:px-16 pt-20 pb-10">
    <div
      data-testid="footer-brand-title"
      aria-hidden
      className="pointer-events-none select-none text-center font-heading font-extrabold leading-none text-slate-50/[0.06] text-[15vw] md:text-[11vw] tracking-tight"
    >
      {"T!DEMarch"}
    </div>

    <div className="relative -mt-6 md:-mt-12 flex flex-col md:flex-row items-start md:items-end justify-between gap-8">
      <div>
        <div className="flex items-center gap-3">
          <img src="/tidemarch-logo.webp" alt="T!DEMarch Studios logo" className="h-10 w-10 rounded-full border border-gold/30 object-cover" />
          <p className="font-heading font-bold tracking-[0.08em] text-slate-200">
            <span className="text-gold">T!</span><span style={{textTransform: "none"}}>DEMarch</span> <span className="text-[10px] font-mono font-normal text-slate-500 tracking-[0.3em] ml-2" style={{textTransform: "none"}}>Studios</span>
          </p>
        </div>
        <p className="mt-3 max-w-sm text-xs leading-relaxed text-slate-500">
          A software & game studio weaving living worlds. WorldLoom — Developed by T!DEMarch Studios. Powered by Fulcrum Engine.
        </p>
      </div>
      <div className="flex flex-col gap-3 text-xs font-mono tracking-[0.15em]">
        <a href="/#worldloom" className="text-slate-400 hover:text-gold transition-colors duration-300">WorldLoom</a>
        <a href="/#manifesto" className="text-slate-400 hover:text-gold transition-colors duration-300">Manifesto</a>
        <a href="/#waitlist" className="text-slate-400 hover:text-gold transition-colors duration-300">Waitlist</a>
        <a href="/devlog" className="text-slate-400 hover:text-gold transition-colors duration-300">Devlog</a>
        <a href="/press" className="text-slate-400 hover:text-gold transition-colors duration-300">Press</a>
        <a href="/privacy" className="text-slate-400 hover:text-gold transition-colors duration-300">Privacy</a>
        <a
          href={site.WORLDLOOM_SITE_URL}
          target="_blank"
          rel="noopener noreferrer"
          data-testid="footer-worldloom-link"
          className="inline-flex items-center gap-1.5 text-gold/80 hover:text-gold transition-colors duration-300"
        >
          worldloom site <ArrowUpRight className="h-3 w-3" />
        </a>
      </div>
    </div>

    <div className="relative mt-14 flex flex-col md:flex-row items-start md:items-center justify-between gap-3 border-t border-slate-800/60 pt-6 text-[10px] font-mono uppercase tracking-[0.25em] text-slate-600">
      <span>© {new Date().getFullYear()} T!DEMarch STUDIOS — ALL THREADS RESERVED</span>
      <span>Woven on the Fulcrum Engine</span>
    </div>
  </footer>
);
