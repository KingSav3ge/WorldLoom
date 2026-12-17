import { Mail } from "lucide-react";

const Section = ({ title, children }) => (
  <section className="mt-10">
    <h2 className="font-heading text-xl font-semibold text-slate-50">{title}</h2>
    <div className="mt-3 space-y-3 text-sm leading-relaxed text-slate-400">{children}</div>
  </section>
);

export default function Privacy() {
  return (
    <main className="grain min-h-screen bg-[#06070B] px-6 py-24 text-slate-100 md:px-16">
      <article className="mx-auto max-w-3xl">
        <a href="/" className="text-[11px] font-mono uppercase tracking-[0.25em] text-slate-500 transition-colors hover:text-gold">← Back to the studio</a>
        <p className="mt-10 font-mono text-[10px] uppercase tracking-[0.3em] text-amber-400">T!DEMarch Studios</p>
        <h1 className="mt-3 font-display text-4xl font-bold tracking-tight text-slate-50 md:text-5xl">Privacy notice</h1>
        <p className="mt-4 text-sm text-slate-500">Effective date: 17 December 2026</p>
        <p className="mt-6 text-base leading-relaxed text-slate-300">
          This notice explains how T!DEMarch Studios handles information submitted through this studio website.
          It does not cover the WorldLoom game, third-party websites, or services with their own privacy notices.
        </p>

        <Section title="Information we collect">
          <p><strong className="text-slate-200">Waitlist registration:</strong> your email address, selected community role, generated Weaver Pass, registration timestamp, welcome-email delivery status, and whether you separately opted in to devlog updates.</p>
          <p><strong className="text-slate-200">Press enquiries:</strong> your name, email address, optional publication or outlet, message, and submission timestamp.</p>
          <p><strong className="text-slate-200">Website administration:</strong> when an administrator signs in, the server maintains an expiring session. The database stores a hash of the session token rather than the token itself.</p>
        </Section>

        <Section title="How we use information">
          <p>We use waitlist information to maintain the WorldLoom interest list and send the requested registration confirmation. Devlog updates and release notes are optional and are sent only when you actively select the email-updates option.</p>
          <p>We use press enquiry details to review and respond to your message. We use administrative session information to protect the website's private management tools.</p>
          <p>We do not sell or rent personal information. Access is limited to studio operations and service providers needed to host the website, store its records, or deliver email.</p>
        </Section>

        <Section title="Email preferences">
          <p>Joining the waitlist does not automatically subscribe you to recurring devlog emails. The devlog checkbox is optional and is not selected by default. Every devlog email includes an unsubscribe link. Using it disables future devlog updates for that address.</p>
          <p>The separate registration confirmation email may still be sent when you join the waitlist, regardless of the optional devlog preference.</p>
        </Section>

        <Section title="Storage and service providers">
          <p>Information submitted through the site is processed by the website backend and stored in its database. Email addresses and message content are also processed by the configured email-delivery provider when an email is sent.</p>
          <p>Our hosting, database, and email service providers may process information in the jurisdictions where their systems operate, which may be outside Canada. Those providers are used to operate the services described above. The site also loads typefaces from Google Fonts; a font request may disclose basic connection information, such as your IP address and browser details, to Google.</p>
        </Section>

        <Section title="Browser storage and analytics">
          <p>The website uses browser session storage for limited session-specific functions, such as displaying a waitlist confirmation and keeping an administrator signed in during a browser session. This website currently does not load analytics or session-recording scripts.</p>
        </Section>

        <Section title="Retention and your choices">
          <p>We retain information for as long as it is reasonably needed for the purposes described in this notice, to maintain appropriate business records, or to meet applicable legal obligations. Backups and service-provider systems may retain copies under their own retention and backup practices after information is changed or deleted.</p>
          <p>You may request access to, correction of, or deletion of information you submitted. We may need to verify your request before acting. Unsubscribing from devlog emails is available directly through the link in each update email.</p>
        </Section>

        <Section title="Contact">
          <p>For privacy questions or requests, contact T!DEMarch Studios:</p>
          <a href="mailto:press@tidemarch.com" className="inline-flex items-center gap-2 text-gold hover:underline"><Mail className="h-4 w-4" /> press@tidemarch.com</a>
          <p>Saint John, New Brunswick, Canada.</p>
        </Section>

        <p className="mt-12 border-t border-slate-800 pt-6 text-xs leading-relaxed text-slate-600">
          This notice describes the current studio website. We will update it when the site's information practices or service providers materially change.
        </p>
      </article>
    </main>
  );
}
