import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Dices, Scroll } from "lucide-react";

const EXCHANGES = [
  {
    id: 1,
    testid: "gamemaster-prompt-btn-1",
    prompt: "Cast Leyline Flare at the obsidian gate",
    response:
      "The Loom shudders. Threads of gold peel from your fingertips and stitch themselves into the gate's seam — the stone remembers being light, and opens. Somewhere deep in the Weft, something ancient turns its head toward you.",
  },
  {
    id: 2,
    testid: "gamemaster-prompt-btn-2",
    prompt: "Pledge an oath to the Loom",
    response:
      "You speak the vow and the world leans in to listen. Your thread in the great tapestry brightens — the Fulcrum Engine re-weaves three fates to make room for yours. The Game Master notes: oaths here are not flavor. They are physics.",
  },
  {
    id: 3,
    testid: "gamemaster-prompt-btn-3",
    prompt: "Inquire about the Fulcrum Core",
    response:
      "The Archivist's lantern flickers violet. 'Beneath every choice,' she whispers, 'the Core spins — balancing ten thousand living storylines on a single point of light. Ask again at the Shattered Spires, and the answer may be different. It always is.'",
  },
];

export const GameMasterCard = () => {
  const [active, setActive] = useState(EXCHANGES[0]);

  return (
    <motion.div
      whileHover={{ y: -6 }}
      transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
      className="glass-card relative overflow-hidden rounded-2xl p-8 md:p-10 flex flex-col"
    >
      <div className="absolute -bottom-24 -left-24 h-64 w-64 rounded-full bg-prism-violet/10 blur-[80px]" />
      <div className="flex items-center gap-3">
        <Dices className="h-4 w-4 text-gold" />
        <p className="text-[10px] font-mono uppercase tracking-[0.3em] text-amber-400">The A.I. Game Master</p>
      </div>
      <h3 className="mt-4 font-heading text-xl md:text-2xl font-semibold text-slate-50">
        Every action, woven in real time
      </h3>
      <p className="mt-2 text-sm text-slate-400 leading-relaxed">
        Choose an action — the generative game master narrates the world's response through the Fulcrum Engine.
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
          Game Master // Weaving response
        </div>
        <AnimatePresence mode="wait">
          <motion.p
            key={active.id}
            data-testid="gamemaster-response-text"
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
