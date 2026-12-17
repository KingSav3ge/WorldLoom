import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Scroll, Terminal } from "lucide-react";

const EXCHANGES = [
  {
    id: 1,
    testid: "attempt-btn-1",
    prompt: "Ask Elin for a share of tomorrow's seed grain",
    response:
      "Elin weighs your words against the winter behind you both. 'A share, then — paid back at harvest, and not a grain of the sowing stock.' The engine records the debt. She will remember it, and so will the books.",
  },
  {
    id: 2,
    testid: "attempt-btn-2",
    prompt: "Work the south clearing until dark",
    response:
      "The sun is already past the ridge and the clearing lies an hour out. The attempt fails before it begins — the engine tells you why, in your character's own reckoning. Tomorrow, at first light, it is possible.",
  },
  {
    id: 3,
    testid: "attempt-btn-3",
    prompt: "Follow Oren to the miller's shed",
    response:
      "You go where he goes — two seconds a word, an hour a road. At the shed the miller names his price in front of witnesses. Nothing is decided for you. You may accept, refuse, or try to bargain, and the engine will rule on the attempt.",
  },
];

export const AttemptCard = () => {
  const [active, setActive] = useState(EXCHANGES[0]);

  return (
    <motion.div
      whileHover={{ y: -6 }}
      transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
      className="glass-card relative overflow-hidden rounded-2xl p-8 md:p-10 flex flex-col"
    >
      <div className="absolute -bottom-24 -left-24 h-64 w-64 rounded-full bg-prism-violet/10 blur-[80px]" />
      <div className="flex items-center gap-3">
        <Terminal className="h-4 w-4 text-gold" />
        <p className="text-[10px] font-mono uppercase tracking-[0.3em] text-amber-400">The attempt, in your own words</p>
      </div>
      <h3 className="mt-4 font-heading text-xl md:text-2xl font-semibold text-slate-50">
        Say what you try. The engine rules on it.
      </h3>
      <p className="mt-2 text-sm text-slate-400 leading-relaxed">
        Pick an attempt — the Fulcrum Engine decides what actually happens, and tells you why.
      </p>

      <div className="mt-6 flex flex-col gap-2">
        {EXCHANGES.map((ex) => (
          <button
            key={ex.id}
            type="button"
            data-testid={ex.testid}
            onClick={() => setActive(ex)}
            className={`rounded-lg border px-4 py-3 text-left text-xs font-mono tracking-wide transition-colors duration-300 ${
              active.id === ex.id
                ? "border-gold/60 bg-gold/10 text-gold"
                : "border-slate-700/60 text-slate-400 hover:border-gold/30 hover:text-slate-200"
            }`}
          >
            &gt; {ex.prompt}
          </button>
        ))}
      </div>

      <div className="mt-6 flex-1 rounded-xl border border-prism-violet/25 bg-black/50 p-5">
        <div className="flex items-center gap-2 text-[10px] font-mono uppercase tracking-[0.25em] text-prism-violet">
          <Scroll className="h-3.5 w-3.5" />
          The engine answers
        </div>
        <AnimatePresence mode="wait">
          <motion.p
            key={active.id}
            data-testid="engine-response-text"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            transition={{ duration: 0.45, ease: [0.16, 1, 0.3, 1] }}
            className="mt-3 text-sm leading-relaxed text-slate-300"
          >
            {active.response}
          </motion.p>
        </AnimatePresence>
      </div>
    </motion.div>
  );
};
