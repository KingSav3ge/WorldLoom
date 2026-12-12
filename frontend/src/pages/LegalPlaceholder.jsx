import { Link, useParams } from "react-router-dom";
import { ScrollText } from "lucide-react";
import { SiteFooter } from "@/components/LegalLinks";

const TITLES = { terms: "Terms of Use", privacy: "Privacy Policy" };

export default function LegalPlaceholder() {
  const { doc } = useParams();
  const title = TITLES[doc] || "Terms of Use";
  return (
    <div className="min-h-screen bg-void grain flex flex-col">
      <main className="relative z-10 flex-1 mx-auto w-full max-w-3xl px-6 sm:px-10 py-24 space-y-8" data-testid="legal-placeholder-page">
        <p className="tactical-label" data-testid="legal-doc-name">{title}</p>
        <ScrollText size={28} className="text-gold" />
        <h1 className="font-heading text-4xl sm:text-5xl lg:text-6xl text-parchment leading-tight" data-testid="legal-placeholder-heading">
          Terms coming before launch
        </h1>
        <p className="text-ash text-base leading-relaxed max-w-xl">
          The WorldLoom {title} is still being reviewed. It will be published here before WorldLoom launches.
        </p>
        <Link to="/library" className="inline-block text-sm text-gold hover:text-parchment transition-colors" data-testid="legal-back-link">← Back to WorldLoom</Link>
      </main>
      <SiteFooter />
    </div>
  );
}
