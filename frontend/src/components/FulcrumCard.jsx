import { useEffect, useRef, useState } from "react";
import { motion, useInView } from "framer-motion";
import { Cpu } from "lucide-react";

const ENGINE_IMG =
  "https://images.unsplash.com/photo-1773983113801-8de6f26ec049?crop=entropy&cs=srgb&fm=jpg&q=85&w=1200";

const METRICS = [
  { label: "Deterministic Coherence", value: 99.2, suffix: "%", color: "#F5C451" },
  { label: "World Seed Divergence", value: 41.7, suffix: "k", color: "#9D4EDD" },
  { label: "Real-Time Lore Synthesis", value: 8.4, suffix: "ms", color: "#00F0FF" },
];

const Dial = ({ metric, start }) => {
  const [display, setDisplay] = useState(0);
  useEffect(() => {
    if (!start) return;
    const t0 = performance.now();
    const dur = 1600;
    let raf;
    const tick = (t) => {
      const p = Math.min((t - t0) / dur, 1);
      const eased = 1 - Math.pow(1 - p, 3);
      setDisplay(metric.value * eased);
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [start, metric.value]);

  return (
    <div>
      <div className="flex items-baseline justify-between">
        <span className="text-[10px] font-mono uppercase tracking-[0.2em] text-slate-500">{metric.label}</span>
        <span className="font-mono text-sm" style={{ color: metric.color }}>
          {display.toFixed(1)}{metric.suffix}
        </span>
      </div>
      <div className="mt-2 h-1 overflow-hidden rounded-full bg-slate-800">
        <motion.div
          initial={{ width: "0%" }}
          animate={start ? { width: "100%" } : {}}
          transition={{ duration: 1.6, ease: [0.16, 1, 0.3, 1] }}
          className="h-full rounded-full"
          style={{ background: metric.color, boxShadow: `0 0 12px ${metric.color}` }}
        />
      </div>
    </div>
  );
};

export const FulcrumCard = () => {
  const ref = useRef(null);
  const inView = useInView(ref, { once: true, margin: "-80px" });

  return (
    <motion.div
      ref={ref}
      whileHover={{ y: -6 }}
      transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
      className="glass-card relative overflow-hidden rounded-2xl p-8 md:p-10 flex flex-col"
    >
      <div className="absolute inset-0 -z-0 opacity-25">
        <img src={ENGINE_IMG} alt="" className="h-full w-full object-cover" />
        <div className="absolute inset-0 bg-gradient-to-t from-[#0a0d14] via-[#0a0d14]/80 to-transparent" />
      </div>
      <div className="relative">
        <div className="flex items-center gap-3">
          <Cpu className="h-4 w-4 text-prism-cyan" />
          <p className="text-[10px] font-mono uppercase tracking-[0.3em] text-prism-cyan">Fulcrum Engine // Core Telemetry</p>
        </div>
        <h3 className="mt-4 font-heading text-xl md:text-2xl font-semibold text-slate-50">
          The machinery beneath the story
        </h3>
        <p className="mt-2 text-sm text-slate-400 leading-relaxed">
          A deterministic world-simulation core that keeps thousands of lives, ledgers and seasons coherent — while you play in your own words, and every result comes with its reason.
          {" "}<a href="#fulcrum" data-testid="fulcrum-showcase-link" className="text-prism-cyan hover:text-gold transition-colors duration-300">See everything it tracks →</a>
        </p>
        <div className="mt-8 flex flex-col gap-6">
          {METRICS.map((m) => (
            <Dial key={m.label} metric={m} start={inView} />
          ))}
        </div>
        <p className="mt-8 font-mono text-[10px] tracking-[0.2em] text-slate-600">
          &gt; fulcrum.core --status :: <span className="text-prism-emerald">WEAVING</span>
        </p>
      </div>
    </motion.div>
  );
};
