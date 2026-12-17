import { useEffect } from "react";
import { Link, useParams } from "react-router-dom";
import { motion } from "framer-motion";
import { allPosts, findPost, formatDate } from "../devlog";
import { site } from "../siteConfig";

export default function DevlogPost() {
  const { slug } = useParams();
  const post = findPost(slug);

  useEffect(() => {
    if (post) document.title = `${post.title} — T!DEMarch Studios`;
    return () => { document.title = "T!DEMarch Studios — We Weave Living Worlds"; };
  }, [post]);

  if (!post) {
    return (
      <div className="grain min-h-screen bg-[#06070B] text-slate-100 px-6 md:px-16 py-24">
        <div className="mx-auto max-w-3xl text-center">
          <h1 className="font-display text-4xl font-bold text-slate-50">Not found</h1>
          <p className="mt-4 text-slate-400">This devlog entry does not exist, or has not been published.</p>
          <Link to="/devlog" className="mt-6 inline-block text-gold hover:underline">Back to the devlog</Link>
        </div>
      </div>
    );
  }

  const idx = allPosts.findIndex((p) => p.slug === slug);
  const prev = allPosts[idx - 1];
  const next = allPosts[idx + 1];

  return (
    <div className="grain min-h-screen bg-[#06070B] text-slate-100 px-6 md:px-16 py-24">
      <article className="mx-auto max-w-3xl">
        <Link to="/devlog" className="text-[11px] font-mono uppercase tracking-[0.25em] text-slate-500 hover:text-gold transition-colors duration-300">
          ← All devlog posts
        </Link>
        <motion.header
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7 }}
          className="mt-8"
        >
          <div className="flex items-center gap-3 text-[10px] font-mono uppercase tracking-[0.25em] text-amber-400">
            <span>{formatDate(post.date)}</span>
            <span className="rounded-full border border-gold/30 px-3 py-1">edition {post.edition}</span>
          </div>
          <h1 className="mt-4 font-heading text-3xl md:text-4xl font-bold tracking-tight text-slate-50">
            {post.title}
          </h1>
        </motion.header>

        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7, delay: 0.1 }}
          className="mt-8 space-y-6 text-base leading-relaxed text-slate-300"
        >
          {post.intro && <p>{post.intro}</p>}
          {post.sections.map((s) => (
            <section key={s.key} className="space-y-3">
              {s.key === "notworking" && !site.SHOW_NOT_WORKING_YET ? null : (
                <>
                  {s.heading && (
                    <h2 className="pt-4 font-heading text-xl font-semibold text-slate-50">
                      {s.heading}
                    </h2>
                  )}
                  {s.content.split(/\n{2,}/).map((para, j) => {
                    if (para.startsWith("- ")) {
                      return (
                        <ul key={j} className="list-disc space-y-2 pl-6">
                          {para.split("\n").filter(Boolean).map((li, k) => (
                            <li key={k}>{li.replace(/^- /, "").replace(/\*\*(.+?)\*\*/g, "$1")}</li>
                          ))}
                        </ul>
                      );
                    }
                    return <p key={j}>{para.replace(/\*\*(.+?)\*\*/g, "$1")}</p>;
                  })}
                </>
              )}
            </section>
          ))}
        </motion.div>

        <footer className="mt-14 border-t border-slate-800/60 pt-8">
          <p className="text-sm text-slate-500">
            WorldLoom is in Pre-Alpha. The surest way to hear when it opens is{" "}
            <Link to="/#waitlist" className="text-gold hover:underline">the waitlist</Link>.
          </p>
          <div className="mt-6 flex justify-between gap-4">
            {prev ? (
              <Link to={`/devlog/${prev.slug}`} className="text-sm text-slate-400 hover:text-gold transition-colors duration-300">
                ← {prev.title}
              </Link>
            ) : <span />}
            {next ? (
              <Link to={`/devlog/${next.slug}`} className="text-sm text-slate-400 hover:text-gold transition-colors duration-300">
                {next.title} →
              </Link>
            ) : <span />}
          </div>
        </footer>
      </article>
    </div>
  );
}
