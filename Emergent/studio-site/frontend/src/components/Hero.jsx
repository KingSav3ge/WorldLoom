import { useRef, useState } from "react";
import { motion, useMotionValue, useSpring, useTransform } from "framer-motion";
import { ArrowDown, ArrowUpRight, Volume2, VolumeX } from "lucide-react";

const HERO_IMG =
  "https://images.unsplash.com/photo-1708112292878-fff3740bef80?crop=entropy&cs=srgb&fm=jpg&q=85&w=1920";

const line = {
  hidden: { y: "115%" },
  show: (i) => ({
    y: "0%",
    transition: { duration: 1.0, ease: [0.16, 1, 0.3, 1], delay: 0.35 + i * 0.14 },
  }),
};

export const Hero = () => {
  const ref = useRef(null);
  const mx = useMotionValue(0);
  const my = useMotionValue(0);
  const sx = useSpring(mx, { stiffness: 50, damping: 20 });
  const sy = useSpring(my, { stiffness: 50, damping: 20 });
  const imgX = useTransform(sx, [-0.5, 0.5], ["-3%", "3%"]);
  const imgY = useTransform(sy, [-0.5, 0.5], ["-3%", "3%"]);
  const glowX = useTransform(sx, [-0.5, 0.5], ["6%", "-6%"]);
  const glowY = useTransform(sy, [-0.5, 0.5], ["6%", "-6%"]);
  const [soundOn, setSoundOn] = useState(false);

  const onMove = (e) => {
    const r = ref.current?.getBoundingClientRect();
    if (!r) return;
    mx.set((e.clientX - r.left) / r.width - 0.5);
    my.set((e.clientY - r.top) / r.height - 0.5);
  };

  return (
    <section
      id="top"
      ref={ref}
      onMouseMove={onMove}
      className="relative min-h-screen flex flex-col justify-center overflow-hidden px-6 md:px-16 pt-32 pb-24"
    >
      <motion.div style={{ x: imgX, y: imgY }} className="absolute -inset-[6%] -z-10">
        <img src={HERO_IMG} alt="" className="h-full w-full object-cover opacity-45" />
        <div className="absolute inset-0 bg-[#06070B]/55" />
        <div className="absolute inset-0 bg-gradient-to-b from-[#06070B]/70 via-transparent to-[#06070B]" />
      </motion.div>
      <motion.div
        style={{ x: glowX, y: glowY }}
        className="absolute -z-10 left-1/2 top-1/3 h-[60vh] w-[60vh] -translate-x-1/2 rounded-full bg-gold/10 blur-[120px]"
      />

      <div className="max-w-6xl">
        <motion.p
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.25, duration: 0.8 }}
          className="mb-8 text-[11px] md:text-xs font-mono uppercase tracking-[0.35em] text-amber-400"
        >
          T!DEMARCH STUDIOS — SOFTWARE / GAME STUDIO
        </motion.p>

        <h1
          data-testid="hero-heading"
          className="font-display font-black uppercase leading-[1.02] tracking-tight text-4xl sm:text-5xl lg:text-[5.2rem] text-slate-50"
        >
          <span className="mask-line"><motion.span custom={0} variants={line} initial="hidden" animate="show">We weave</motion.span></span>
          <span className="mask-line"><motion.span custom={1} variants={line} initial="hidden" animate="show" className="text-gold gold-glow">living worlds</motion.span></span>
          <span className="mask-line"><motion.span custom={2} variants={line} initial="hidden" animate="show" className="font-heading font-semibold text-slate-200 text-3xl sm:text-4xl lg:text-[3.4rem] tracking-tight normal-case">where AI becomes the narrative fulcrum</motion.span></span>
        </h1>

        <motion.p
          data-testid="hero-subheading"
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 1.05, duration: 0.9, ease: [0.16, 1, 0.3, 1] }}
          className="mt-8 max-w-xl text-sm md:text-base leading-relaxed text-slate-400"
        >
          Our first project, <span className="text-slate-200">WorldLoom</span>, is an interactive
          role-playing game narrated by a generative A.I. game master — the living go-between
          for the player and the <span className="text-gold">Fulcrum Engine</span> that runs the world.
          A real engine under the story. Built for every kind of player.
        </motion.p>

        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 1.2, duration: 0.9, ease: [0.16, 1, 0.3, 1] }}
          className="mt-10 flex flex-wrap items-center gap-4"
        >
          <a
            href="#waitlist"
            data-testid="hero-waitlist-btn"
            className="btn-sheen inline-flex items-center gap-2 rounded-full bg-gold px-7 py-3.5 text-xs font-mono uppercase tracking-[0.2em] font-medium text-[#06070B] hover:bg-gold-hover transition-colors duration-300"
          >
            Join the WorldLoom waitlist
            <ArrowDown className="h-4 w-4" />
          </a>
          <a
            href="#worldloom"
            data-testid="hero-external-link-btn"
            className="inline-flex items-center gap-2 rounded-full border border-slate-600/60 px-7 py-3.5 text-xs font-mono uppercase tracking-[0.2em] text-slate-300 hover:border-gold/60 hover:text-gold transition-colors duration-300"
          >
            Explore WorldLoom
            <ArrowUpRight className="h-4 w-4" />
          </a>

          <button
            type="button"
            data-testid="sound-toggle-btn"
            onClick={() => setSoundOn((v) => !v)}
            className="ml-2 inline-flex items-center gap-3 text-slate-500 hover:text-gold transition-colors duration-300"
            aria-label="Toggle ambience"
          >
            {soundOn ? <Volume2 className="h-4 w-4" /> : <VolumeX className="h-4 w-4" />}
            <span className="flex items-end gap-[3px] h-4">
              {[0, 1, 2, 3, 4].map((i) => (
                <span
                  key={i}
                  className={`w-[3px] rounded-full bg-current ${soundOn ? "wavebar" : "scale-y-[0.25]"}`}
                  style={{ height: "100%", animationDelay: `${i * 0.13}s`, transformOrigin: "bottom" }}
                />
              ))}
            </span>
          </button>
        </motion.div>
      </div>

      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 1.6, duration: 1 }}
        className="absolute bottom-8 left-6 md:left-16 flex items-center gap-3 text-[10px] font-mono uppercase tracking-[0.3em] text-slate-600"
      >
        <span className="h-px w-10 bg-slate-700" />
        Scroll to enter the Loom
      </motion.div>
    </section>
  );
};
