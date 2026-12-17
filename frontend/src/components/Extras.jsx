import { motion } from "framer-motion";
import { site } from "../siteConfig";
import { posts, formatDate } from "../devlog";
import { Link } from "react-router-dom";
import { Newspaper, Play } from "lucide-react";

const KICKSTARTER_LIVE_START = new Date(site.KICKSTARTER_LIVE_START || "2027-01-27T00:00:00Z");
const KICKSTARTER_LIVE_END = new Date(site.KICKSTARTER_LIVE_END || "2027-02-16T23:59:59Z");
const now = () => new Date();

const kickstarterState = () => {
  if (site.KICKSTARTER_STATE !== "auto") return site.KICKSTARTER_STATE;
  const t = now();
  if (t < KICKSTARTER_LIVE_START) return "before_launch";
  if (t <= KICKSTARTER_LIVE_END) return "live";
  return "ended";
};

const daysLeft = () => {
  const diff = Math.max(0, Math.ceil((KICKSTARTER_LIVE_END - now()) / (1000 * 60 * 60 * 24)));
  return diff;
};

export const TryItNowBlock = () => (
  <section id="try-it-now" className="relative px-6 md:px-16 py-20 md:py-28 border-t border-amber-400/10">
    <div className="mx-auto max-w-3xl text-center">
      <motion.p
        initial={{ opacity: 0, y: 14 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true }}
        transition={{ duration: 0.7 }}
        className="text-[11px] font-mono uppercase tracking-[0.35em] text-amber-400"
      >
        Try it now
      </motion.p>
      <motion.h2
        initial={{ opacity: 0, y: 24 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true }}
        transition={{ duration: 0.9, delay: 0.1, ease: [0.16, 1, 0.3, 1] }}
        className="mt-5 font-display text-3xl sm:text-4xl font-bold uppercase tracking-tight text-slate-50"
      >
        Step into the world<br /><span className="text-gold gold-glow">before you sign up</span>
      </motion.h2>
      <motion.p
        initial={{ opacity: 0, y: 24 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true }}
        transition={{ duration: 0.9, delay: 0.2, ease: [0.16, 1, 0.3, 1] }}
        className="mt-5 text-sm md:text-base leading-relaxed text-slate-400"
      >
        A guest game lives on this device's pass: sign up to keep it.
      </motion.p>
      <motion.div
        initial={{ opacity: 0, y: 24 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true }}
        transition={{ duration: 0.9, delay: 0.3, ease: [0.16, 1, 0.3, 1] }}
        className="mt-8"
      >
        <a
          href={site.WORLDLOOM_GUEST_URL}
          target="_blank"
          rel="noopener noreferrer"
          data-testid="try-it-now-btn"
          className="btn-sheen inline-flex items-center gap-2 rounded-full bg-gold px-8 py-3.5 text-xs font-mono uppercase tracking-[0.2em] font-medium text-[#06070B] hover:bg-gold-hover transition-colors duration-300"
        >
          <Play className="h-4 w-4" />
          Try it now
        </a>
      </motion.div>
    </div>
  </section>
);

export const KickstarterBlock = () => {
  const state = kickstarterState();
  if (state === "before_launch") {
    return (
      <section id="kickstarter" className="relative px-6 md:px-16 py-20 md:py-28">
        <div className="mx-auto max-w-3xl text-center">
          <motion.p
            initial={{ opacity: 0, y: 14 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.7 }}
            className="text-[11px] font-mono uppercase tracking-[0.35em] text-amber-400"
          >
            Kickstarter — coming soon
          </motion.p>
          <motion.h2
            initial={{ opacity: 0, y: 24 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.9, delay: 0.1, ease: [0.16, 1, 0.3, 1] }}
            className="mt-5 font-display text-3xl sm:text-4xl font-bold uppercase tracking-tight text-slate-50"
          >
            The campaign opens<br /><span className="text-gold gold-glow">27 January 2027</span>
          </motion.h2>
          <motion.p
            initial={{ opacity: 0, y: 24 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.9, delay: 0.2, ease: [0.16, 1, 0.3, 1] }}
            className="mt-5 text-sm md:text-base leading-relaxed text-slate-400"
          >
            Twenty days, all or nothing, goal CA$15,000. The waitlist below is the surest way to
            hear the moment it goes live.
          </motion.p>
        </div>
      </section>
    );
  }
  if (state === "live") {
    return (
      <section id="kickstarter" className="relative px-6 md:px-16 py-20 md:py-28">
        <div className="mx-auto max-w-3xl text-center">
          <motion.p
            initial={{ opacity: 0, y: 14 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.7 }}
            className="text-[11px] font-mono uppercase tracking-[0.35em] text-amber-400"
          >
            Kickstarter — live now
          </motion.p>
          <motion.h2
            initial={{ opacity: 0, y: 24 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.9, delay: 0.1, ease: [0.16, 1, 0.3, 1] }}
            className="mt-5 font-display text-3xl sm:text-4xl font-bold uppercase tracking-tight text-slate-50"
          >
            The campaign is <span className="text-gold gold-glow">live</span>
          </motion.h2>
          <motion.p
            initial={{ opacity: 0, y: 24 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.9, delay: 0.2, ease: [0.16, 1, 0.3, 1] }}
            className="mt-5 text-sm md:text-base leading-relaxed text-slate-400"
          >
            Goal CA$15,000, all or nothing. {daysLeft()} days left.
          </motion.p>
          <motion.div
            initial={{ opacity: 0, y: 24 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.9, delay: 0.3, ease: [0.16, 1, 0.3, 1] }}
            className="mt-8"
          >
            {site.KICKSTARTER_URL ? (
              <a
                href={site.KICKSTARTER_URL}
                target="_blank"
                rel="noopener noreferrer"
                data-testid="kickstarter-live-btn"
                className="btn-sheen inline-flex items-center gap-2 rounded-full bg-gold px-8 py-3.5 text-xs font-mono uppercase tracking-[0.2em] font-medium text-[#06070B] hover:bg-gold-hover transition-colors duration-300"
              >
                Back WorldLoom on Kickstarter
              </a>
            ) : (
              <p className="text-sm text-slate-400">The official campaign link will be published here when available.</p>
            )}
          </motion.div>
        </div>
      </section>
    );
  }
  if (state === "ended") {
    return (
      <section id="kickstarter" className="relative px-6 md:px-16 py-20 md:py-28">
        <div className="mx-auto max-w-3xl text-center">
          <motion.p
            initial={{ opacity: 0, y: 14 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.7 }}
            className="text-[11px] font-mono uppercase tracking-[0.35em] text-amber-400"
          >
            Kickstarter — ended
          </motion.p>
          <motion.h2
            initial={{ opacity: 0, y: 24 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.9, delay: 0.1, ease: [0.16, 1, 0.3, 1] }}
            className="mt-5 font-display text-3xl sm:text-4xl font-bold uppercase tracking-tight text-slate-50"
          >
            The campaign has <span className="text-gold gold-glow">ended</span>
          </motion.h2>
          <motion.p
            initial={{ opacity: 0, y: 24 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.9, delay: 0.2, ease: [0.16, 1, 0.3, 1] }}
            className="mt-5 text-sm md:text-base leading-relaxed text-slate-400"
          >
            Thank you to everyone who backed WorldLoom. The waitlist below is the surest way to
            hear what comes next.
          </motion.p>
        </div>
      </section>
    );
  }
  return null;
};

export const DevlogTeaser = () => {
  if (!posts.length) return null;
  const latest = posts[0];
  return (
    <section id="devlog-teaser" className="relative px-6 md:px-16 py-16 border-t border-amber-400/10">
      <div className="mx-auto flex max-w-4xl flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div className="flex items-center gap-4">
          <div className="flex h-11 w-11 items-center justify-center rounded-lg border border-gold/40 bg-gold/10">
            <Newspaper className="h-5 w-5 text-gold" />
          </div>
          <div>
            <p className="text-[10px] font-mono uppercase tracking-[0.3em] text-amber-400">Latest from the devlog</p>
            <Link to="/devlog" data-testid="devlog-teaser-link" className="mt-1 block font-heading text-lg font-semibold text-slate-50 hover:text-gold transition-colors duration-300">
              {latest.title}
            </Link>
            <p className="mt-1 text-xs font-mono text-slate-500">{formatDate(latest.date)} — edition {latest.edition}</p>
          </div>
        </div>
        <Link to="/devlog" className="btn-sheen inline-flex shrink-0 items-center gap-2 rounded-full border border-gold/50 px-6 py-2.5 text-[11px] font-mono uppercase tracking-[0.2em] text-gold hover:bg-gold/10 transition-colors duration-300">
          Read the devlog
        </Link>
      </div>
    </section>
  );
};
