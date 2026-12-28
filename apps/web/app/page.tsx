import Image from "next/image";
import Link from "next/link";
import { ArrowDown, ArrowUpRight, ArrowRight } from "lucide-react";
import { BrandMark } from "@/components/brand-mark";

export default function LandingPage() {
  return <div className="landing">
    <header className="landing-header">
      <Link href="/" className="landing-brand" aria-label="GEOFLUX home"><BrandMark size={38} /><span>GEOFLUX</span></Link>
      <nav aria-label="Landing navigation"><a href="#platform">Platform</a><a href="#method">Methodology</a></nav>
      <Link href="/dashboard" className="landing-header-cta">Launch terminal <ArrowUpRight size={15} /></Link>
    </header>
    <main>
      <section className="landing-hero">
        <div className="hero-field" aria-hidden="true" />
        <div className="hero-visual" aria-hidden="true">
          <Image src="/geographic-field.svg" alt="" width={800} height={800} priority unoptimized />
          <span className="geo-coordinate">18° N / 72° E</span>
          <span className="geo-caption">FIG. 01 &nbsp; EARTH · ORTHOGRAPHIC</span>
        </div>
        <div className="hero-copy">
          <div className="hero-kicker"><span /> GLOBAL MARKET INTELLIGENCE</div>
          <h1>See the market<br />in <em>context.</em></h1>
          <p>Explore global events, inspect market evidence and test a transparent five-factor strategy in one research terminal.</p>
          <div className="hero-actions"><Link href="/dashboard" className="hero-primary">Enter the terminal <ArrowUpRight size={17} /></Link><a href="#platform" className="hero-secondary">Explore platform <ArrowDown size={15} /></a></div>
        </div>
        <div className="hero-bottom"><span>GEOFLUX RESEARCH SYSTEM</span><span>LOCAL WORKSPACE / SIMULATION ONLY</span></div>
      </section>
      <section id="platform" className="landing-platform">
        <div className="landing-section-heading"><span className="landing-index">01 / PLATFORM</span><h2>A research desk with a wider view.</h2></div>
        <div className="platform-list">
          {[
            ["01", "World Pulse", "Inspect geographic event references, timestamps and source evidence.", "/macro-map"],
            ["02", "Decision Lab", "Examine the five frozen factors and the gates behind each simulated decision.", "/decision-lab"],
            ["03", "Backtest Studio", "Review reproducible runs, execution costs and risk controls.", "/backtest-studio"],
            ["04", "Quant Lab", "Inspect rolling walk-forward, efficient frontier, spread z-scores and quote simulation.", "/quant-lab"],
          ].map(([number, title, description, href]) => <Link href={href} className="platform-row" key={number}><span>{number}</span><strong>{title}</strong><p>{description}</p><ArrowUpRight size={20} /></Link>)}
        </div>
      </section>
      <section id="method" className="landing-method">
        <div><span className="landing-index">02 / METHODOLOGY</span><h2>Evidence before decisions.</h2></div>
        <div><p>GEOFLUX’s competition strategy uses daily TCS observations, five equally weighted factors and next-session execution rules. Contextual events stay outside the score.</p><Link href="/decision-lab">Inspect the decision framework <ArrowRight size={16} /></Link></div>
      </section>
    </main>
    <footer className="landing-footer"><Link href="/" className="landing-brand"><BrandMark size={28} /><span>GEOFLUX</span></Link><span>Research and simulation only</span><Link href="/dashboard">Open terminal <ArrowUpRight size={14} /></Link></footer>
  </div>;
}
