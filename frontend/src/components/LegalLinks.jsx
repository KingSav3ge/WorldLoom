import { Link } from "react-router-dom";
import { StudioLogo } from "@/components/BrandMarks";

const cls = "underline decoration-dotted underline-offset-2 hover:text-gold transition-colors";

// Terms and privacy are placeholders until a lawyer has reviewed the drafts.
export const LegalLinks = ({ prefix, lead = "", className = "text-[11px] text-dust" }) => (
  <p className={className} data-testid={`${prefix}-legal-links`}>
    {lead}
    <Link to="/legal/terms" target="_blank" rel="noopener" className={cls} data-testid={`${prefix}-terms-link`}>Terms of Use</Link>
    {" and "}
    <Link to="/legal/privacy" target="_blank" rel="noopener" className={cls} data-testid={`${prefix}-privacy-link`}>Privacy Policy</Link>
    {lead ? "." : ""}
  </p>
);

export const SiteFooter = () => (
  <footer className="relative z-10 border-t border-line mt-16" data-testid="site-footer">
    <div className="mx-auto max-w-[1600px] px-4 sm:px-8 py-6 flex flex-wrap items-center gap-x-6 gap-y-2 text-xs text-dust">
      <span className="font-heading tracking-[0.2em] text-ash">WORLDLOOM</span>
      <span className="flex items-center gap-2"><StudioLogo size={24} testid="footer-studio-logo" /><span data-testid="footer-credit-line">WorldLoom — Developed by T!DEMarch Studios. Powered by Fulcrum Engine.</span></span>
      <Link to="/about" className="hover:text-gold transition-colors" data-testid="footer-about-link">About and credits</Link>
      <Link to="/legal/terms" className="hover:text-gold transition-colors" data-testid="footer-terms-link">Terms of Use</Link>
      <Link to="/legal/privacy" className="hover:text-gold transition-colors" data-testid="footer-privacy-link">Privacy Policy</Link>
    </div>
  </footer>
);
