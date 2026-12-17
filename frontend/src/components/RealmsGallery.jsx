import { motion } from "framer-motion";
import { MapPin } from "lucide-react";

const REALMS = [
  {
    name: "The Shattered Spires",
    img: "https://images.unsplash.com/photo-1758472712764-4b746ea18d9b?crop=entropy&cs=srgb&fm=jpg&q=85&w=1400",
    desc: "Colossal architecture split by a sundered weave — portals still humming with the old light.",
    tag: "Realm // 01",
  },
  {
    name: "The Weft of Thalor",
    img: "https://images.unsplash.com/photo-1678580331305-0bd76a730427?crop=entropy&cs=srgb&fm=jpg&q=85&w=1400",
    desc: "Radiant monolith gates reflecting on dark waters, where every choice forks the tapestry.",
    tag: "Realm // 02",
  },
  {
    name: "The Loom of Reality",
    img: "https://images.unsplash.com/photo-1764699782691-1b1b7cf1d851?crop=entropy&cs=srgb&fm=jpg&q=85&w=1400",
    desc: "Nebula threads of purple and gold — the raw stellar matter the Fulcrum Engine spins into fate.",
    tag: "Realm // 03",
  },
];

export const RealmsGallery = () => (
  <div className="grid gap-6 md:grid-cols-3">
    {REALMS.map((realm, i) => (
      <motion.figure
        key={realm.name}
        initial={{ opacity: 0, y: 40 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, margin: "-60px" }}
        transition={{ duration: 0.8, delay: i * 0.12, ease: [0.16, 1, 0.3, 1] }}
        whileHover={{ y: -8 }}
        className="group relative overflow-hidden rounded-2xl border border-amber-400/15"
        data-testid={`realm-card-${i + 1}`}
      >
        <div className="aspect-[4/5] overflow-hidden">
          <img
            src={realm.img}
            alt={realm.name}
            loading="lazy"
            className="h-full w-full object-cover transition-transform duration-700 ease-out group-hover:scale-105"
          />
        </div>
        <div className="absolute inset-0 bg-gradient-to-t from-[#06070B] via-[#06070B]/30 to-transparent" />
        <figcaption className="absolute bottom-0 p-6">
          <div className="flex items-center gap-2 text-[10px] font-mono uppercase tracking-[0.25em] text-gold">
            <MapPin className="h-3 w-3" />
            {realm.tag}
          </div>
          <h4 className="mt-2 font-heading text-lg font-semibold text-slate-50">{realm.name}</h4>
          <p className="mt-1 text-xs leading-relaxed text-slate-400 opacity-0 transition-opacity duration-500 group-hover:opacity-100">
            {realm.desc}
          </p>
        </figcaption>
      </motion.figure>
    ))}
  </div>
);
