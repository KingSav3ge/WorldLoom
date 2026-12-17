import fm from "front-matter";

const files = {};
const req = require.context("!!raw-loader!./content/devlog", false, /\.md$/);
req.keys().forEach((k) => { files[k] = req(k); });

function parse(raw) {
  const { attributes, body } = fm(raw);
  const sections = [];
  const parts = body.split(/^## /m).filter(Boolean);
  for (const part of parts) {
    const nl = part.indexOf("\n");
    const heading = part.slice(0, nl).trim();
    const content = part.slice(nl + 1).trim();
    if (heading.toLowerCase().startsWith("not working yet")) {
      sections.push({ key: "notworking", heading: "Not working yet", content });
    } else if (heading.toLowerCase().startsWith("what changed")) {
      sections.push({ key: "changed", heading: "What changed", content });
    } else if (heading.toLowerCase().startsWith("what it means")) {
      sections.push({ key: "means", heading: "What it means when you play", content });
    } else {
      sections.push({ key: "intro", heading: null, content: part.trim() });
    }
  }
  const intro = body.split(/^## /m)[0].trim();
  return { ...attributes, intro: "", sections };
}

export const posts = Object.entries(files)
  .map(([path, raw]) => parse(raw.default ?? raw))
  .filter((p) => p.status === "published")
  .sort((a, b) => new Date(b.date) - new Date(a.date));

export const allPosts = Object.entries(files)
  .map(([path, raw]) => parse(raw.default ?? raw))
  .sort((a, b) => new Date(b.date) - new Date(a.date));

export function findPost(slug) {
  return allPosts.find((p) => p.slug === slug && p.status === "published") || null;
}

export function formatDate(d) {
  if (!d) return "";
  const dt = new Date(d);
  return dt.toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
}
