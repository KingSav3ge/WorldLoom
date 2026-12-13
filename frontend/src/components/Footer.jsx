import { ArrowUpRight } from "lucide-react";
import { WORLDLOOM_SITE_URL } from "../config";

export const Footer = () => (
  <footer className="relative overflow-hidden border-t border-amber-400/10 bg-[#040507] px-6 md:px-16 pt-20 pb-10">
    <div
      data-testid="footer-brand-title"
      aria-hidden
      className="pointer-events-none select-none text-center font-display font-black uppercase leading-none text-slate-50/[0.06] text-[18vw] md:text-[13vw] tracking-tight"
    >
      T!DEMARCH
    </div>

    <div className="relative -mt-6 md:-mt-12 flex flex-col md:flex-row items-start md:items-end justify-between gap-8">
      <div>
        <div className="flex items-center gap-3">
          <img src="/tidemarch-logo.webp" alt="T!DEMARCH Studios logo" className="h-10 w-10 rounded-full border border-gold/30 object-cover" />
          <p className="font-display font-bold tracking-[0.18em] text-slate-200">
            T<span className="text-gold">!</span>DEMARCH <span className="text-[10px] font-mono font-normal text-slate-500 tracking-[0.3em] ml-2">STUDIOS</span>
          </p>
        </div>
        <p className="mt-3 max-w-sm text-xs leading-relaxed text-slate-500">
          A software & game studio weaving living worlds. Home of WorldLoom and the Fulcrum Engine.
        </p>
      </div>
      <div className="flex flex-col gap-3 text-xs font-mono tracking-[0.15em]">
        <a href="#worldloom" className="text-slate-400 hover:text-gold transition-colors duration-300">WorldLoom</a>
        <a href="#manifesto" className="text-slate-400 hover:text-gold transition-colors duration-300">Manifesto</a>
        <a href="#waitlist" className="text-slate-400 hover:text-gold transition-colors duration-300">Waitlist</a>
        <a
          href={WORLDLOOM_SITE_URL}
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
      <span>© {new Date().getFullYear()} T!DEMARCH Studios — All threads reserved</span>
      <span>Woven on the Fulcrum Engine</span>
    </div>
  </footer>
);
