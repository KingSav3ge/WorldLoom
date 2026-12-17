import { useQuery } from "@tanstack/react-query";
import { StudioLogo, WorldLoomIcon } from "@/components/BrandMarks";
import { Link } from "react-router-dom";
import { api } from "@/lib/api";
import { SiteFooter } from "@/components/LegalLinks";

const Section = ({ title, testid, children }) => (
  <section className="space-y-4" data-testid={testid}>
    <h2 className="font-heading text-base md:text-lg text-gold tracking-wide">{title}</h2>
    {children}
  </section>
);

const Libraries = ({ libs }) => (
  <div className="border border-line divide-y divide-line" data-testid="credits-libraries">
    {libs.map((l) => (
      <div key={l.name} className="grid grid-cols-[1fr_auto_auto] gap-4 px-4 py-2 text-sm" data-testid={`credits-lib-${l.name}`}>
        <span className="text-parchment font-mono text-xs sm:text-sm break-all">{l.name}</span>
        <span className="text-dust font-mono text-xs">{l.version}</span>
        <span className="text-ash font-mono text-xs w-20 text-right">{l.licence}</span>
      </div>
    ))}
  </div>
);

export default function About() {
  const { data, isError } = useQuery({ queryKey: ["credits"], queryFn: () => api.get("/public/credits").then((r) => r.data) });
  return (
    <div className="min-h-screen bg-void grain flex flex-col">
      <main className="relative z-10 flex-1 mx-auto w-full max-w-4xl px-6 sm:px-10 py-20 space-y-12" data-testid="about-page">
        <header className="space-y-4">
          <div className="flex items-center gap-3">
            <WorldLoomIcon size={40} testid="about-worldloom-icon" />
            <StudioLogo size={40} testid="about-studio-logo" />
          </div>
          <p className="tactical-label">WorldLoom · Fulcrum Engine</p>
          <h1 className="font-heading text-4xl sm:text-5xl lg:text-6xl text-parchment" data-testid="about-heading">About and credits</h1>
          <p className="text-ash text-sm sm:text-base max-w-2xl leading-relaxed">
            WorldLoom belongs to {data?.owner || "Ian Brent Cameron, trading as T!DEMarch Studios"}. All rights reserved. It is built with the
            open-source libraries below, each under its own licence, and uses the outside services listed here.
          </p>
        </header>
        {isError && <p className="text-sm text-crimson" data-testid="credits-error">The credits could not be loaded. Try again shortly.</p>}
        <Section title="Outside services" testid="credits-services-section">
          <ul className="space-y-2 text-sm text-ash list-disc pl-5" data-testid="credits-services">
            {(data?.services || []).map((s) => <li key={s}>{s}</li>)}
          </ul>
          <p className="text-xs text-dust">Content made through these services is subject to their terms.</p>
        </Section>
        <Section title={`Front-end libraries (${data?.libraries?.length ?? "…"})`} testid="credits-libraries-section">
          <p className="text-xs text-dust">Bundled into the app your browser runs. Their copyright and licence notices are kept in the built files.</p>
          <Libraries libs={data?.libraries || []} />
        </Section>
        {data?.fonts && (
          <Section title="Fonts" testid="credits-fonts-section">
            <p className="text-sm text-ash">{data.fonts.names.join(", ")}.</p>
            <p className="text-xs text-dust">Served by {data.fonts.source} under the {data.fonts.licence}.</p>
          </Section>
        )}
        <Link to="/library" className="inline-block text-sm text-gold hover:text-parchment transition-colors" data-testid="about-back-link">← Back to WorldLoom</Link>
      </main>
      <SiteFooter />
    </div>
  );
}
