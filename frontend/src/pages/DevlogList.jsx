import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { posts, formatDate } from "../devlog";
import { API } from "../config";

export default function DevlogList() {
  return (
    <div className="grain min-h-screen bg-[#06070B] text-slate-100 px-6 md:px-16 py-24">
      <div className="mx-auto max-w-3xl">
        <Link to="/" className="text-[11px] font-mono uppercase tracking-[0.25em] text-slate-500 hover:text-gold transition-colors duration-300">
          ← Back to the Loom
        </Link>
        <h1 className="mt-8 font-display text-4xl md:text-5xl font-bold tracking-tight text-slate-50">
          The Devlog
        </h1>
        <p className="mt-4 text-sm md:text-base leading-relaxed text-slate-400">
          One post per release: what changed, what it means when you play, and what is not
          working yet. Written from the real release notes.
        </p>
        <div className="mt-12 flex flex-col gap-6">
          {posts.map((p, i) => (
            <motion.article
              key={p.slug}
              initial={{ opacity: 0, y: 24 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.7, delay: i * 0.08, ease: [0.16, 1, 0.3, 1] }}
            >
              <Link
                to={`/devlog/${p.slug}`}
                data-testid={`devlog-row-${p.slug}`}
                className="glass-card group block rounded-2xl p-7 transition-colors duration-300 hover:border-gold/40"
              >
                <div className="flex items-center gap-3 text-[10px] font-mono uppercase tracking-[0.25em] text-amber-400">
                  <span>{formatDate(p.date)}</span>
                  <span className="rounded-full border border-gold/30 px-3 py-1">edition {p.edition}</span>
                </div>
                <h2 className="mt-3 font-heading text-xl md:text-2xl font-semibold text-slate-50 group-hover:text-gold transition-colors duration-300">
                  {p.title}
                </h2>
                <p className="mt-2 text-sm leading-relaxed text-slate-400">{p.summary}</p>
              </Link>
            </motion.article>
          ))}
        </div>
        <p className="mt-10 text-center text-xs font-mono tracking-[0.2em] text-slate-600">
          <a href={`${API}/devlog/feed.xml`} target="_blank" rel="noopener noreferrer" className="text-slate-500 hover:text-gold transition-colors duration-300">RSS feed</a>
        </p>
      </div>
    </div>
  );
}
