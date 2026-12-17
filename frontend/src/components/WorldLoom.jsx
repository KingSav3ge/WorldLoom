import { motion } from "framer-motion";
import { EmblemCard } from "./EmblemCard";
import { AttemptCard } from "./AttemptCard";
import { FulcrumCard } from "./FulcrumCard";
import { RealmsGallery } from "./RealmsGallery";

export const WorldLoom = () => (
  <section id="worldloom" className="relative px-6 md:px-16 py-24 md:py-36">
    <div className="mb-16 md:mb-20 max-w-3xl">
      <motion.p
        initial={{ opacity: 0, y: 14 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true }}
        transition={{ duration: 0.7 }}
        className="text-[11px] font-mono uppercase tracking-[0.35em] text-amber-400"
      >
        Project // 01 — Pre-Alpha
      </motion.p>
      <motion.h2
        initial={{ opacity: 0, y: 24 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true }}
        transition={{ duration: 0.9, delay: 0.1, ease: [0.16, 1, 0.3, 1] }}
        className="mt-5 font-display text-3xl sm:text-4xl lg:text-5xl font-bold uppercase tracking-tight text-slate-50"
      >
        A world that <span className="text-gold gold-glow">answers back</span>
      </motion.h2>
      <motion.p
        initial={{ opacity: 0, y: 24 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true }}
        transition={{ duration: 0.9, delay: 0.2, ease: [0.16, 1, 0.3, 1] }}
        className="mt-6 text-sm md:text-base leading-relaxed text-slate-400"
      >
        WorldLoom runs on the Fulcrum Engine — the studio's own simulation core. You play by
        saying what you attempt, in your own words; the engine decides what actually happens,
        and the game tells you why. Designed to welcome all players.
      </motion.p>
    </div>

    <div className="grid gap-6 lg:grid-cols-3">
      <motion.div
        initial={{ opacity: 0, y: 40 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, margin: "-60px" }}
        transition={{ duration: 0.8, ease: [0.16, 1, 0.3, 1] }}
      >
        <EmblemCard />
      </motion.div>
      <motion.div
        initial={{ opacity: 0, y: 40 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, margin: "-60px" }}
        transition={{ duration: 0.8, delay: 0.12, ease: [0.16, 1, 0.3, 1] }}
      >
        <AttemptCard />
      </motion.div>
      <motion.div
        id="fulcrum"
        initial={{ opacity: 0, y: 40 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, margin: "-60px" }}
        transition={{ duration: 0.8, delay: 0.24, ease: [0.16, 1, 0.3, 1] }}
      >
        <FulcrumCard />
      </motion.div>
    </div>

    <div className="mt-20">
      <div className="mb-10 flex items-end justify-between">
        <h3 className="font-heading text-xl md:text-2xl font-semibold text-slate-100">Realms in the weave</h3>
        <span className="hidden md:block text-[10px] font-mono uppercase tracking-[0.3em] text-slate-600">
          Living Realm Visualizer
        </span>
      </div>
      <RealmsGallery />
    </div>
  </section>
);
