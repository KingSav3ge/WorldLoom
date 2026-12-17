import { motion } from "framer-motion";
import { BookOpen, Clock3, Leaf, PackageOpen, ScrollText, Vote, Wheat, Users, Landmark, Rabbit, Coins, HeartHandshake, Package, MessagesSquare, Backpack, Globe2 } from "lucide-react";

const TRACKS = [
  { icon: Wheat, label: "Food, water, fuel and goods, counted in real amounts", accent: "#F5C451" },
  { icon: Users, label: "People and households", accent: "#F5C451" },
  { icon: Coins, label: "Jobs, wages and treasuries", accent: "#F5C451" },
  { icon: Landmark, label: "Settlements and their councils", accent: "#00F0FF" },
  { icon: Vote, label: "Council votes", accent: "#00F0FF" },
  { icon: Rabbit, label: "Animals and livestock", accent: "#10B981" },
  { icon: HeartHandshake, label: "Standing between people", accent: "#FF2A54" },
  { icon: MessagesSquare, label: "What you said, and what was said to you", accent: "#9D4EDD" },
  { icon: Backpack, label: "What you carry, down to the packed lunch", accent: "#00F0FF" },
  { icon: Package, label: "Stores, harvests and trade", accent: "#F5C451" },
  { icon: Clock3, label: "The time of day, kept as you speak and work", accent: "#9D4EDD" },
  { icon: Globe2, label: "A persistent world that stays when you leave", accent: "#F5C451" },
  { icon: ScrollText, label: "The reason behind every result", accent: "#FF2A54" },
  { icon: BookOpen, label: "What your character has seen and been told", accent: "#9D4EDD" },
  { icon: PackageOpen, label: "Saved games that travel between devices", accent: "#10B981" },
];

export const EngineShowcase = () => (
  <section id="fulcrum" className="relative overflow-hidden px-6 md:px-16 py-24 md:py-36">
    <div className="grid gap-14 lg:grid-cols-[1fr_1.25fr] items-start">
      <div className="lg:sticky lg:top-28">
        <motion.p
          initial={{ opacity: 0, y: 14 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.7 }}
          className="text-[11px] font-mono uppercase tracking-[0.35em] text-prism-cyan"
        >
          The Fulcrum Engine — Showcase
        </motion.p>
        <motion.h2
          initial={{ opacity: 0, y: 24 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.9, delay: 0.1, ease: [0.16, 1, 0.3, 1] }}
          className="mt-5 font-display text-3xl sm:text-4xl lg:text-5xl font-bold uppercase tracking-tight text-slate-50"
        >
          A world that keeps<br /><span className="text-gold gold-glow">its own books</span>
        </motion.h2>
        <motion.p
          initial={{ opacity: 0, y: 24 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.9, delay: 0.2, ease: [0.16, 1, 0.3, 1] }}
          className="mt-6 text-sm md:text-base leading-relaxed text-slate-400"
        >
          You play by saying what you attempt, in your own words. The Fulcrum Engine — the
          studio's own simulation core — decides what actually happens: other people can step in,
          the attempt can fail, and the game tells you why. Food and goods are counted, people
          work and remember, villages vote, and nothing appears from nowhere. No AI decides
          anything, and a given game replays to the same results.
        </motion.p>
        <motion.p
          initial={{ opacity: 0, y: 24 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.9, delay: 0.3, ease: [0.16, 1, 0.3, 1] }}
          className="mt-5 font-mono text-[11px] uppercase tracking-[0.25em] text-slate-500"
        >
          &gt; fulcrum.core --status :: <span className="text-prism-emerald">pre-alpha 4.1.1</span>
        </motion.p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4" data-testid="engine-tracking-grid">
        {TRACKS.map((t, i) => (
          <motion.div
            key={t.label}
            initial={{ opacity: 0, y: 24 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, margin: "-40px" }}
            transition={{ duration: 0.6, delay: (i % 4) * 0.07, ease: [0.16, 1, 0.3, 1] }}
            whileHover={{ y: -4 }}
            data-testid={`engine-track-${i + 1}`}
            className="glass-card group flex items-center gap-4 rounded-xl px-5 py-4"
          >
            <div
              className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border"
              style={{ borderColor: `${t.accent}44`, color: t.accent, background: `${t.accent}10` }}
            >
              <t.icon className="h-4 w-4" />
            </div>
            <span className="text-sm font-heading font-medium text-slate-200 leading-snug">{t.label}</span>
          </motion.div>
        ))}
        <motion.div
          initial={{ opacity: 0, y: 24 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, margin: "-40px" }}
          transition={{ duration: 0.6, delay: 0.3, ease: [0.16, 1, 0.3, 1] }}
          className="sm:col-span-2 rounded-xl border border-dashed border-slate-700/70 px-5 py-4 text-center"
        >
          <span className="font-mono text-[11px] uppercase tracking-[0.3em] text-slate-500">…and more, kept in the books</span>
        </motion.div>
      </div>
    </div>
  </section>
);
