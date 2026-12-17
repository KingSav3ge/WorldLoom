import { motion } from "framer-motion";
import {
  Users, Landmark, Rabbit, Coins, HeartHandshake, Package,
  MessagesSquare, Backpack, Globe2, BookOpen, GitBranch, Dices, Percent, Brain,
} from "lucide-react";

const ENGINE_IMG =
  "https://images.unsplash.com/photo-1773983113801-8de6f26ec049?crop=entropy&cs=srgb&fm=jpg&q=85&w=1600";

const TRACKS = [
  { icon: Users, label: "People", accent: "#F5C451" },
  { icon: Landmark, label: "Settlements", accent: "#F5C451" },
  { icon: Rabbit, label: "Animals", accent: "#10B981" },
  { icon: Coins, label: "Finances", accent: "#F5C451" },
  { icon: HeartHandshake, label: "Relationships", accent: "#FF2A54" },
  { icon: Package, label: "Resources", accent: "#00F0FF" },
  { icon: MessagesSquare, label: "What you said — and what was said to you", accent: "#9D4EDD" },
  { icon: Backpack, label: "Inventory", accent: "#00F0FF" },
  { icon: Globe2, label: "Persistent worlds", accent: "#F5C451" },
  { icon: BookOpen, label: "Knowledge", accent: "#9D4EDD" },
  { icon: GitBranch, label: "Causality", accent: "#FF2A54" },
  { icon: Percent, label: "Probability", accent: "#00F0FF" },
  { icon: Dices, label: "Dice rolls & combat rules", accent: "#F5C451" },
  { icon: Brain, label: "Personalities", accent: "#9D4EDD" },
];

export const EngineShowcase = () => (
  <section id="fulcrum" className="relative overflow-hidden px-6 md:px-16 py-24 md:py-36">
    <div className="absolute inset-0 -z-10">
      <img src={ENGINE_IMG} alt="" loading="lazy" className="h-full w-full object-cover opacity-[0.13]" />
      <div className="absolute inset-0 bg-gradient-to-b from-[#06070B] via-[#06070B]/70 to-[#06070B]" />
    </div>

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
          Not just A.I.<br /><span className="text-gold gold-glow">a real engine</span>
        </motion.h2>
        <motion.p
          initial={{ opacity: 0, y: 24 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.9, delay: 0.2, ease: [0.16, 1, 0.3, 1] }}
          className="mt-6 text-sm md:text-base leading-relaxed text-slate-400"
        >
          Unlike other generative A.I. "games" out now, WorldLoom runs on an actual game engine
          under the hood — not just A.I. instructions and the internet. The Fulcrum Engine is a
          deterministic simulation core: stats, dice rolls and combat rules, a persistent world
          where places, characters and consequences stick. And it tracks everything below, in
          real time, for every player.
        </motion.p>
        <motion.p
          initial={{ opacity: 0, y: 24 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.9, delay: 0.3, ease: [0.16, 1, 0.3, 1] }}
          className="mt-5 font-mono text-[11px] uppercase tracking-[0.25em] text-slate-500"
        >
          &gt; fulcrum.core --registry :: <span className="text-prism-emerald">14 systems live</span>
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
          <span className="font-mono text-[11px] uppercase tracking-[0.3em] text-slate-500">…and more, woven continuously</span>
        </motion.div>
      </div>
    </div>
  </section>
);
