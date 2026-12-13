import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";

// General explanations only: the tour states no game fact (REQ-148). Targets are Household tab sections.
const STEPS = [
  { id: "needs", title: "Needs", text: "Each person in your household shows the needs the engine keeps for them, such as hunger, tiredness and work since rest. They change only when the engine records time passing or an action.",
    target: () => document.querySelector('[data-testid="household-members"]') || document.querySelector('[data-testid="household-needs"]') },
  { id: "ledger", title: "Ledger", text: "The ledger lists what your household owes and the goods that came in or went out, exactly as the engine recorded them.",
    target: () => document.querySelector('[data-testid="household-ledger"]') },
  { id: "provisions", title: "Provisions", text: "Provisions show the latest time the engine fed your household from its stores: what was delivered, what was needed and any shortfall.",
    target: () => document.querySelector('[data-testid="household-provision-delivered"]')?.closest("dl") },
];
const GAP = 12, EDGE = 16;

const useTargetRect = (step, open) => {
  const [rect, setRect] = useState(null);
  useLayoutEffect(() => {
    if (!open) return undefined;
    const el = STEPS[step].target();
    if (!el) { setRect(null); return undefined; }
    window.scrollBy({ top: el.getBoundingClientRect().top - 88, behavior: "instant" });  // just below the sticky header
    const measure = () => { const r = el.getBoundingClientRect(); setRect(r.width && r.height ? r : null); };
    measure();
    window.addEventListener("scroll", measure, true);
    window.addEventListener("resize", measure);
    return () => { window.removeEventListener("scroll", measure, true); window.removeEventListener("resize", measure); };
  }, [step, open]);
  return rect;
};

// Card position for a target rect and the card's measured height; it always stays inside the viewport.
const place = (rect, h) => {
  const vw = window.innerWidth, vh = window.innerHeight, w = Math.min(352, vw - 2 * EDGE);
  const left = Math.min(Math.max(EDGE, rect.left + rect.width / 2 - w / 2), vw - w - EDGE);
  const fitsBelow = vh - rect.bottom - GAP >= h + EDGE, fitsAbove = rect.top - GAP >= h + EDGE;
  const side = fitsBelow ? "below" : fitsAbove ? "above" : "over";
  const top = side === "below" ? rect.bottom + GAP : side === "above" ? rect.top - GAP - h : Math.max(EDGE, vh - h - EDGE);
  const arrow = Math.min(Math.max(16, rect.left + rect.width / 2 - left - 6), w - 28);
  return { style: { left, width: w, top }, side, arrow };
};

export const HouseholdTour = ({ active }) => {
  const qc = useQueryClient();
  const { data } = useQuery({ queryKey: ["household-tour"], queryFn: () => api.get("/ww/household-tour").then((r) => r.data) });
  const [step, setStep] = useState(0);
  const open = !!(active && data?.show);
  useEffect(() => { if (open) setStep(0); }, [open]);
  const rect = useTargetRect(step, open);
  const card = useRef(null);
  const [cardH, setCardH] = useState(240);
  useLayoutEffect(() => { if (card.current) setCardH(card.current.offsetHeight); }, [step, open, rect]);
  const done = useCallback(async (how) => {
    qc.setQueryData(["household-tour"], { ...data, show: false, status: "seen" });
    try { qc.setQueryData(["household-tour"], (await api.post("/ww/household-tour/seen", { how })).data); } catch { /* shown as seen locally; saved next time */ }
  }, [qc, data]);
  if (!open) return null;
  const s = STEPS[step], last = step === STEPS.length - 1, pos = rect && place(rect, cardH);
  return createPortal(
    <div className="fixed inset-0 z-[60]" data-testid="household-tour" role="dialog" aria-modal="true" aria-labelledby="household-tour-title">
      {!rect && <div className="absolute inset-0 bg-void/70" />}
      {rect && <div className="absolute border-2 border-gold pointer-events-none" data-testid="household-tour-highlight"
        style={{ left: rect.left - 6, top: rect.top - 6, width: rect.width + 12, height: rect.height + 12, boxShadow: "0 0 0 9999px rgba(10,8,7,0.7)" }} />}
      <div ref={card} data-testid="household-tour-card" data-placement={pos ? pos.side : "centred"}
        className={`absolute bg-tome border border-gold/70 p-5 space-y-3 shadow-2xl ${pos ? "" : "left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2"}`}
        style={pos ? pos.style : { width: "min(22rem, calc(100vw - 2rem))" }}>
        {pos && pos.side !== "over" && <span aria-hidden className={`absolute w-3 h-3 bg-tome border-gold/70 rotate-45 ${pos.side === "below" ? "-top-[7px] border-l border-t" : "-bottom-[7px] border-r border-b"}`} style={{ left: pos.arrow }} data-testid="household-tour-pointer" />}
        <p className="tactical-label" data-testid="household-tour-progress">Household tour · {step + 1} of {STEPS.length}</p>
        <h3 id="household-tour-title" className="font-heading text-xl text-parchment" data-testid="household-tour-title">{s.title}</h3>
        <p className="text-sm text-ash leading-relaxed" data-testid="household-tour-text">{s.text}</p>
        <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
          <button type="button" onClick={() => done("skipped")} className="text-sm text-dust hover:text-parchment" data-testid="household-tour-skip">Skip</button>
          <Button onClick={() => (last ? done("finished") : setStep(step + 1))} className="bg-gold text-void hover:bg-parchment" data-testid="household-tour-next">{last ? "Done" : "Next"}</Button>
        </div>
      </div>
    </div>,
    document.body,
  );
};
