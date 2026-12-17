import { motion } from "framer-motion";
import { ArrowUpRight } from "lucide-react";
import { WORLDLOOM_SITE_URL, WORLDLOOM_EMBLEM_URL } from "../config";

export const EmblemCard = () => (
  <motion.div
    whileHover={{ y: -6 }}
    transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
    className="glass-card relative overflow-hidden rounded-2xl p-8 md:p-10 flex flex-col justify-between min-h-[420px]"
  >
    <div className="absolute -top-24 -right-24 h-64 w-64 rounded-full bg-gold/10 blur-[80px]" />
    <div>
      <p className="text-[10px] font-mono uppercase tracking-[0.3em] text-amber-400">Flagship Project // 01</p>
      <div className="relative mt-10 mb-8 mx-auto h-44 w-44 md:h-52 md:w-52">
        <div className="halo-ring absolute -inset-5 rounded-full opacity-70" />
        <img
          src={WORLDLOOM_EMBLEM_URL}
          alt="WorldLoom gold emblem"
          data-testid="worldloom-emblem-badge"
          className="drift-float relative h-full w-full rounded-[28%] border border-gold/40 object-cover shadow-[0_0_60px_-10px_rgba(245,196,81,0.5)]"
        />
      </div>
      <h3 className="font-display text-2xl md:text-3xl font-bold tracking-wide text-slate-50 text-center">
        WORLD<span className="text-gold">LOOM</span>
      </h3>
      <p className="mt-3 text-center text-sm leading-relaxed text-slate-400">
        A living world you play as a story. You say what your character attempts; the Fulcrum
        Engine decides what actually happens, and the game tells you why.
      </p>
    </div>
    <div className="mt-8 flex flex-col items-center gap-3">
      <a
        href={WORLDLOOM_SITE_URL}
        target="_blank"
        rel="noopener noreferrer"
        data-testid="worldloom-external-link"
        className="btn-sheen inline-flex items-center gap-2 rounded-full border border-gold/50 px-6 py-2.5 text-[11px] font-mono uppercase tracking-[0.2em] text-gold hover:bg-gold/10 transition-colors duration-300"
      >
        Visit worldloom site
        <ArrowUpRight className="h-3.5 w-3.5" />
      </a>
      <span className="text-[10px] font-mono tracking-[0.15em] text-slate-600">{WORLDLOOM_SITE_URL}</span>
    </div>
  </motion.div>
);
