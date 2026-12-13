const ITEMS = [
  "T!DEMARCH STUDIOS",
  "FULCRUM ENGINE 2.4",
  "WORLDLOOM PROTOCOL",
  "GENERATIVE GAME MASTER",
  "REAL-TIME CONVERGENT NARRATIVE",
  "EMBODIED ROLE-PLAYING",
];

export const Marquee = () => (
  <div
    data-testid="editorial-marquee"
    className="relative overflow-hidden border-y border-amber-400/15 bg-black/40 py-5"
  >
    <div className="marquee-track">
      {[0, 1].map((dup) => (
        <div key={dup} className="flex shrink-0 items-center" aria-hidden={dup === 1}>
          {ITEMS.map((item) => (
            <span
              key={`${dup}-${item}`}
              className="flex items-center text-xs md:text-sm font-mono uppercase tracking-[0.3em] text-amber-200/70"
            >
              <span className="px-8">{item}</span>
              <span className="text-gold/60">+</span>
            </span>
          ))}
        </div>
      ))}
    </div>
  </div>
);
