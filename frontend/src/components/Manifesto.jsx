import { motion } from "framer-motion";
import { Crosshair, Gem, Layers, Swords } from "lucide-react";

const STUDIO_IMG =
  "https://images.unsplash.com/photo-1760902419069-466f6f82c8b2?crop=entropy&cs=srgb&fm=jpg&q=85&w=1400";

const PILLARS = [
  {
    icon: Layers,
    title: "Generative Architecture",
    desc: "Systems that build worlds with us — procedural foundations under authored intent, never noise for its own sake.",
    accent: "#F5C451",
  },
  {
    icon: Swords,
    title: "Embodied RPG Systems",
    desc: "Role-playing where mechanics are the story. Stats, oaths and physics you can feel in your hands.",
    accent: "#9D4EDD",
  },
  {
    icon: Gem,
    title: "Indie Craft, AAA Polish",
    desc: "A small studio with a cinematic bar. Every frame, sound and line of dialogue earns its place.",
    accent: "#00F0FF",
  },
];

export const Manifesto = () => (
  <section id="manifesto" className="relative px-6 md:px-16 py-24 md:py-36">
    <div className="grid gap-16 lg:grid-cols-[1.1fr_1fr] items-start">
      <div>
        <motion.p
          initial={{ opacity: 0, y: 14 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.7 }}
          className="text-[11px] font-mono uppercase tracking-[0.35em] text-amber-400"
        >
          The Studio — Manifesto
        </motion.p>
        <motion.h2
          initial={{ opacity: 0, y: 24 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.9, delay: 0.1, ease: [0.16, 1, 0.3, 1] }}
          className="mt-5 font-display text-3xl sm:text-4xl lg:text-5xl font-bold uppercase tracking-tight text-slate-50"
        >
          Craft is the<br /><span className="text-gold gold-glow">only shortcut</span>
        </motion.h2>
        <motion.p
          initial={{ opacity: 0, y: 24 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.9, delay: 0.2, ease: [0.16, 1, 0.3, 1] }}
          className="mt-6 max-w-lg text-sm md:text-base leading-relaxed text-slate-400"
        >
          T!DEMarch Studios builds software and games at the seam of engineering and myth.
          We write engines, then we write legends on top of them. WorldLoom is where that
          philosophy ships first.
        </motion.p>

        <div className="mt-12 flex flex-col gap-5">
          {PILLARS.map((p, i) => (
            <motion.div
              key={p.title}
              initial={{ opacity: 0, x: -24 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true, margin: "-40px" }}
              transition={{ duration: 0.7, delay: i * 0.1, ease: [0.16, 1, 0.3, 1] }}
              whileHover={{ x: 6 }}
              className="group glass-card relative flex gap-5 rounded-xl p-6"
              data-testid={`pillar-card-${i + 1}`}
            >
              <Crosshair className="absolute right-4 top-4 h-4 w-4 text-slate-700 opacity-0 transition-opacity duration-300 group-hover:opacity-100" />
              <div
                className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg border"
                style={{ borderColor: `${p.accent}55`, color: p.accent, background: `${p.accent}12` }}
              >
                <p.icon className="h-5 w-5" />
              </div>
              <div>
                <h3 className="font-heading text-lg font-semibold text-slate-100">{p.title}</h3>
                <p className="mt-1 text-sm leading-relaxed text-slate-400">{p.desc}</p>
              </div>
            </motion.div>
          ))}
        </div>
      </div>

      <motion.div
        initial={{ opacity: 0, scale: 0.96 }}
        whileInView={{ opacity: 1, scale: 1 }}
        viewport={{ once: true, margin: "-80px" }}
        transition={{ duration: 1, ease: [0.16, 1, 0.3, 1] }}
        className="relative lg:sticky lg:top-28"
      >
        <div className="absolute -inset-4 rounded-3xl border border-gold/15" />
        <div className="relative overflow-hidden rounded-2xl border border-amber-400/20">
          <img src={STUDIO_IMG} alt="T!DEMarch Studios craft" loading="lazy" className="aspect-[4/5] w-full object-cover" />
          <div className="absolute inset-0 bg-gradient-to-t from-[#06070B]/85 via-transparent to-transparent" />
          <div className="absolute bottom-0 p-8">
            <p className="font-mono text-[10px] uppercase tracking-[0.3em] text-gold">EST. MMXXIV — Independent</p>
            <p className="mt-2 font-heading text-lg font-medium text-slate-100">
              Software studio. Game studio. One loom.
            </p>
          </div>
        </div>
      </motion.div>
    </div>
  </section>
);
