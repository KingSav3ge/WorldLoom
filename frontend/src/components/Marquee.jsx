const ITEMS = [
  "T!DEMarch Studios",
  "FULCRUM ENGINE",
  "WORLDLOOM",
  "A WORLD THAT KEEPS ITS OWN BOOKS",
  "EVERY RESULT HAS ITS REASON",
  "PRE-ALPHA 4.1.1",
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
              className="flex items-center text-xs md:text-sm font-mono tracking-[0.3em] text-amber-200/70"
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
