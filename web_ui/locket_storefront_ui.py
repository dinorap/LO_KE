#!/usr/bin/env python3
"""
UpLocket Studio — Multi-Service Web UI (locket_storefront_ui.py)
Free-access flow: no pricing, no checkout, no QR/bank payment.
Services:
  1. Locket Gold iOS (DoH DNS, 56 frames, 4-layer filters)
  2. Spotify Premium iOS (5G module & Wi-Fi DoH)
  3. Locket Gold Android APK
  4. Combo Locket Gold + Spotify
Activation is by Key issued from the admin console.
Features:
  - Distinct, custom vector App Icons (SVG) for each service category
  - Strict single-line badges (white-space: nowrap), aligned card heights
  - High-contrast white headings on dark showcase cards
  - AI-generated preview image (/assets/img-locket/studio-preview.jpg) on /custom & /picker
  - Wide 1200px container layout across all pages
  - Zero Admin links (Admin is isolated on port 8899 in locket_admin_ui.py)
"""

import html as html_lib
import urllib.parse


def _shared_head(title: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{title}</title>
<link rel="stylesheet" href="/_next/static/chunks/1fn9lisdg-q8t.css"/>
<style>
:root {{
  --bg-main: #FAF6EE;
  --bg-alt: #F3ECE0;
  --surface: #FFFFFF;
  --surface-warm: #FFFDF8;
  --surface-dark: #14120E;
  --surface-dark-2: #1E1B15;
  --ink: #1C160B;
  --ink-soft: #4A4031;
  --muted: #847763;
  --line: #E8DEC8;
  --line-strong: #D8C9AA;
  --gold: #FFB000;
  --gold-deep: #D98200;
  --gold-tint: #FFF3D1;
  --spotify: #1DB954;
  --spotify-light: #1ED760;
  --spotify-tint: #DCFCE7;
  --android: #0284C7;
  --android-tint: #E0F2FE;
  --combo: #7C3AED;
  --combo-tint: #F3E8FF;
  --group: #DB2777;
  --group-tint: #FCE7F3;
  --danger: #DC2626;
  --shadow-card: 0 12px 32px -12px rgba(28, 22, 11, 0.08), 0 0 0 1px var(--line);
  --shadow-float: 0 22px 50px -16px rgba(28, 22, 11, 0.18);
  --font: "SF Pro Rounded", "Nunito Variable", -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif;
}}
* {{ box-sizing: border-box; -webkit-tap-highlight-color: transparent; }}
html {{ scroll-behavior: smooth; max-width: 100%; overflow-x: hidden; }}
body {{
  margin: 0;
  max-width: 100%;
  overflow-x: hidden;
  background: var(--bg-main);
  color: var(--ink);
  font-family: var(--font);
  font-size: 16px;
  font-weight: 600;
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
}}
a {{ color: inherit; text-decoration: none; }}
img {{ display: block; max-width: 100%; }}

/* Topbar */
.st-header {{
  position: sticky;
  top: 0;
  z-index: 80;
  background: rgba(250, 246, 238, 0.9);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  border-bottom: 1px solid var(--line);
}}
.st-nav {{
  max-width: 1260px;
  margin: 0 auto;
  padding: 12px 22px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
}}
.st-brand {{
  display: flex;
  align-items: center;
  gap: 11px;
  flex-shrink: 0;
}}
.st-brand-mark {{
  width: 40px;
  height: 40px;
  border-radius: 12px;
  background: linear-gradient(135deg, #FFB000 0%, #FF8A00 100%);
  box-shadow: 0 4px 12px rgba(255, 176, 0, 0.35), inset 0 1px 0 rgba(255,255,255,0.6);
  display: grid;
  place-items: center;
  position: relative;
}}
.st-brand-mark svg {{ width: 22px; height: 22px; }}
.st-brand-dots {{
  position: absolute;
  bottom: -3px;
  right: -3px;
  display: flex;
  gap: 2px;
  background: var(--surface-dark);
  padding: 2px 4px;
  border-radius: 99px;
}}
.st-brand-dots i {{
  width: 6px;
  height: 6px;
  border-radius: 50%;
  display: block;
}}
.st-brand-text b {{
  display: block;
  font-size: 18px;
  font-weight: 900;
  letter-spacing: -0.02em;
  line-height: 1.1;
}}
.st-brand-text small {{
  display: block;
  font-size: 11.5px;
  font-weight: 700;
  color: var(--muted);
  margin-top: 2px;
}}
.st-links {{
  display: flex;
  align-items: center;
  gap: 4px;
  background: var(--bg-alt);
  padding: 5px;
  border-radius: 999px;
  border: 1px solid var(--line);
}}
.st-link {{
  padding: 8px 16px;
  border-radius: 999px;
  font-size: 14.5px;
  font-weight: 800;
  color: var(--ink-soft);
  transition: all 0.18s ease;
  white-space: nowrap;
}}
.st-link:hover {{ color: var(--ink); background: rgba(255,255,255,0.6); }}
.st-link.active {{
  background: var(--surface);
  color: var(--ink);
  box-shadow: 0 2px 8px rgba(28, 22, 11, 0.08);
}}
.st-actions {{
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}}
.st-pill-btn {{
  font: inherit;
  font-size: 13.5px;
  font-weight: 800;
  padding: 9px 15px;
  border-radius: 999px;
  border: 1px solid var(--line-strong);
  background: var(--surface);
  color: var(--ink);
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  white-space: nowrap;
  transition: transform 0.15s ease, background 0.15s ease;
}}
.st-pill-btn:hover {{ background: var(--gold-tint); border-color: var(--gold); }}
.st-pill-btn.primary {{
  background: var(--gold);
  border-color: var(--gold-deep);
  color: #1F1400;
  box-shadow: 0 3px 0 var(--gold-deep);
}}
.st-pill-btn.primary:hover {{ filter: brightness(1.04); transform: translateY(-1px); }}
.st-mob-toggle {{
  display: none;
  width: 40px;
  height: 40px;
  border-radius: 12px;
  border: 1px solid var(--line);
  background: var(--surface);
  font-size: 20px;
  cursor: pointer;
}}
@media (max-width: 1024px) {{
  .st-links {{ display: none; }}
  .st-mob-toggle {{ display: inline-grid; place-items: center; }}
}}
.st-mob-menu {{
  display: none;
  padding: 12px 22px 16px;
  border-top: 1px solid var(--line);
  background: var(--surface);
  flex-direction: column;
  gap: 6px;
}}
.st-mob-menu.open {{ display: flex; }}
.st-mob-menu a {{
  padding: 10px 14px;
  border-radius: 12px;
  font-weight: 800;
}}
.st-mob-menu a.active {{ background: var(--gold-tint); }}

/* Layout Containers */
.st-container {{
  max-width: 1260px;
  margin: 0 auto;
  padding: 0 22px;
}}
.site-index .lk-sub {{
  width: min(1260px, 100%) !important;
  max-width: 1260px !important;
  padding: 32px 22px 72px !important;
}}
.site-index .lk-guide {{
  width: min(1180px, 100%) !important;
  max-width: 1180px !important;
  margin: 0 auto !important;
  padding: 32px 22px 72px !important;
}}
.site-index .cs-layout {{
  grid-template-columns: 320px 1fr !important;
  gap: 28px !important;
}}
@media (max-width: 860px) {{
  .site-index .cs-layout {{
    grid-template-columns: 1fr !important;
  }}
}}
.site-index .lk-steps {{
  display: grid !important;
  grid-template-columns: repeat(2, 1fr) !important;
  gap: 16px !important;
  margin-top: 22px !important;
}}
.site-index .lk-step + .lk-step {{
  margin-top: 0 !important;
}}
@media (max-width: 780px) {{
  .site-index .lk-steps {{
    grid-template-columns: 1fr !important;
  }}
}}

/* Hero Multi-Platform Split */
.st-hero {{
  padding: 32px 0 40px;
}}
.st-hero-grid {{
  display: grid;
  grid-template-columns: 1.08fr 0.92fr;
  gap: 24px;
  align-items: stretch;
}}
@media (max-width: 1020px) {{
  .st-hero-grid {{ grid-template-columns: 1fr; }}
}}
.st-hero-left {{
  background: var(--surface);
  border: 1.5px solid var(--line);
  border-radius: 30px;
  padding: 30px;
  box-shadow: var(--shadow-card);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  position: relative;
  overflow: hidden;
}}
.st-eyebrow-row {{
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 16px;
}}
.st-chip {{
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 5px 10px;
  height: 27px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 800;
  white-space: nowrap !important;
  flex-shrink: 0;
  line-height: 1;
}}
.st-chip svg {{ width: 14px; height: 14px; flex-shrink: 0; }}
.st-chip.gold {{ background: var(--gold-tint); color: #854D0E; }}
.st-chip.group {{ background: var(--group-tint); color: #9D174D; }}
.st-chip.spotify {{ background: var(--spotify-tint); color: #166534; }}
.st-chip.android {{ background: var(--android-tint); color: #075985; }}
.st-chip.combo {{ background: var(--combo-tint); color: #5B21B6; }}

.st-hero-title {{
  font-size: clamp(27px, 3.3vw, 41px);
  font-weight: 900;
  line-height: 1.14;
  letter-spacing: -0.028em;
  margin: 0 0 12px;
  color: var(--ink) !important;
}}
.st-hero-title .hl-gold {{
  color: #D97706;
}}
.st-hero-title .hl-spotify {{
  color: #15803D;
}}
.st-hero-title .hl-android {{
  color: #0284C7;
}}
.st-hero-desc {{
  font-size: 15.5px;
  color: var(--ink-soft);
  margin: 0 0 20px;
  line-height: 1.58;
}}

/* 4 Platform Quick-Select Cards inside Hero */
.st-platform-jump {{
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 10px;
  margin-bottom: 20px;
}}
@media (max-width: 560px) {{
  .st-platform-jump {{ grid-template-columns: 1fr; }}
}}
.st-pcard {{
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 14px;
  height: 70px;
  border-radius: 18px;
  border: 1.5px solid var(--line);
  background: var(--surface-warm);
  cursor: pointer;
  text-align: left;
  font: inherit;
  transition: all 0.16s ease;
  min-width: 0;
}}
.st-pcard:hover {{
  border-color: var(--gold);
  background: var(--gold-tint);
  transform: translateY(-2px);
}}
.st-pcard-ico {{
  width: 44px;
  height: 44px;
  border-radius: 13px;
  display: grid;
  place-items: center;
  flex-shrink: 0;
  overflow: hidden;
}}
.st-pcard-ico svg {{ width: 44px; height: 44px; display: block; }}
.st-pcard-body {{
  min-width: 0;
  flex: 1;
}}
.st-pcard-body b {{
  display: block;
  font-size: 14.5px;
  font-weight: 900;
  color: var(--ink);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  line-height: 1.25;
}}
.st-pcard-body small {{
  display: block;
  font-size: 12.5px;
  font-weight: 700;
  color: var(--muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  margin-top: 2px;
}}

/* Quick Lookup Bar in Hero */
.st-quick-bar {{
  background: var(--bg-alt);
  border: 1.5px solid var(--line-strong);
  border-radius: 20px;
  padding: 14px;
}}
.st-quick-label {{
  font-size: 12.5px;
  font-weight: 800;
  color: var(--ink-soft);
  margin-bottom: 8px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}}
.st-quick-row {{
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}}
.st-quick-input {{
  flex: 1;
  min-width: 170px;
  background: var(--surface);
  border: 1.5px solid var(--line-strong);
  border-radius: 14px;
  padding: 10px 14px;
  font: inherit;
  font-size: 14px;
  font-weight: 700;
  color: var(--ink);
}}
.st-quick-input:focus {{
  outline: 2px solid var(--gold);
  border-color: transparent;
}}

/* Right Column: 3-Platform Live Showcase Stack */
.st-hero-right {{
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 14px;
}}
.st-showcase-card {{
  border-radius: 24px;
  padding: 18px 20px;
  position: relative;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  flex: 1;
}}
.st-showcase-card.dark-gold {{
  background: linear-gradient(145deg, #FFFDF5 0%, #FFF0B8 100%);
  color: #1C160B;
  border: 1.5px solid #F5C242;
  box-shadow: 0 14px 32px -12px rgba(245, 158, 11, 0.22);
}}
.st-showcase-card.dark-spotify {{
  background: linear-gradient(145deg, #F2FDF6 0%, #D1FAE5 100%);
  color: #064E3B;
  border: 1.5px solid #6EE7B7;
  box-shadow: 0 14px 32px -12px rgba(16, 185, 129, 0.2);
}}
.st-showcase-card.dark-android {{
  background: linear-gradient(145deg, #F2F9FF 0%, #DBEAFE 100%);
  color: #0C4A6E;
  border: 1.5px solid #7DD3FC;
  box-shadow: 0 14px 32px -12px rgba(2, 132, 199, 0.2);
}}
.st-sc-top {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 10px;
}}
.st-sc-badge {{
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 26px;
  padding: 0 11px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.03em;
  white-space: nowrap !important;
}}
.st-showcase-card h3.st-sc-title {{
  font-size: 18.5px !important;
  font-weight: 900 !important;
  margin: 0 0 6px !important;
  letter-spacing: -0.02em !important;
  color: inherit !important;
  line-height: 1.25 !important;
}}
.st-sc-sub {{
  font-size: 13.2px;
  color: inherit;
  opacity: 0.85;
  margin: 0 0 12px;
  line-height: 1.45;
}}
.st-sc-pills {{
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 6px;
  margin-bottom: 12px;
}}
.st-sc-pill {{
  background: rgba(255,255,255,0.82);
  border: 1px solid rgba(217, 119, 6, 0.25);
  padding: 6px 10px;
  border-radius: 10px;
  font-size: 12px;
  font-weight: 800;
  color: #3B2806;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  display: flex;
  align-items: center;
  gap: 6px;
}}
.st-sc-actions {{
  display: flex;
  flex-wrap: nowrap;
  gap: 8px;
}}
.st-sc-btn {{
  padding: 8px 14px;
  height: 36px;
  border-radius: 11px;
  font: inherit;
  font-size: 12.8px;
  font-weight: 800;
  cursor: pointer;
  border: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  white-space: nowrap;
  transition: filter 0.15s ease, transform 0.15s ease;
}}
.st-sc-btn:hover {{ filter: brightness(1.08); transform: translateY(-1px); }}

/* Section Headers */
.st-sec {{
  padding: 36px 0;
}}
.st-sec-head {{
  text-align: center;
  max-width: 740px;
  margin: 0 auto 26px;
}}
.st-sec-kicker {{
  display: inline-block;
  background: var(--gold-tint);
  color: #854D0E;
  font-size: 12px;
  font-weight: 900;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  padding: 5px 14px;
  border-radius: 999px;
  margin-bottom: 10px;
}}
.st-sec-head h2 {{
  font-size: clamp(25px, 3vw, 36px);
  font-weight: 900;
  letter-spacing: -0.025em;
  margin: 0 0 8px;
}}
.st-sec-head p {{
  font-size: 15.5px;
  color: var(--ink-soft);
  margin: 0;
}}

/* 6 Real Project Features Grid */
.st-feat-grid {{
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 18px;
}}
@media (max-width: 960px) {{
  .st-feat-grid {{ grid-template-columns: repeat(2, 1fr); }}
}}
@media (max-width: 620px) {{
  .st-feat-grid {{ grid-template-columns: 1fr; }}
}}
.st-feat-card {{
  background: var(--surface);
  border: 1.5px solid var(--line);
  border-radius: 24px;
  padding: 22px;
  box-shadow: var(--shadow-card);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 14px;
  transition: transform 0.18s ease, border-color 0.18s ease;
}}
.st-feat-card:hover {{
  transform: translateY(-3px);
  border-color: var(--gold);
}}
.st-feat-top {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}}
.st-feat-icon {{
  width: 46px;
  height: 46px;
  border-radius: 13px;
  display: grid;
  place-items: center;
  overflow: hidden;
  flex-shrink: 0;
}}
.st-feat-icon svg {{ width: 46px; height: 46px; display: block; }}
.st-feat-card h3 {{
  font-size: 18px;
  font-weight: 900;
  margin: 12px 0 6px;
}}
.st-feat-card p {{
  font-size: 14.2px;
  color: var(--ink-soft);
  margin: 0;
  line-height: 1.55;
}}
.st-feat-link {{
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 13.5px;
  font-weight: 800;
  color: var(--gold-deep);
}}

/* Category Filter Bar for 19 Plans */
.st-cat-bar {{
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px;
  margin-bottom: 28px;
}}
.st-cat-btn {{
  font: inherit;
  font-size: 13.8px;
  font-weight: 800;
  height: 40px;
  padding: 0 15px;
  border-radius: 999px;
  border: 1.5px solid var(--line-strong);
  background: var(--surface);
  color: var(--ink-soft);
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  white-space: nowrap !important;
  transition: all 0.15s ease;
}}
.st-cat-btn:hover {{
  border-color: var(--gold);
  color: var(--ink);
}}
.st-cat-btn.on {{
  background: var(--surface-dark);
  color: #FFFDF8;
  border-color: var(--surface-dark);
  box-shadow: 0 6px 18px rgba(20, 18, 14, 0.18);
}}
.st-cat-btn span {{
  background: rgba(132, 119, 99, 0.16);
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11.5px;
  line-height: 1.2;
}}
.st-cat-btn.on span {{
  background: var(--gold);
  color: #1C160B;
}}

/* Category Group Section inside Pricing */
.st-group-block {{
  margin-bottom: 36px;
}}
.st-group-header {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 16px;
  padding: 14px 20px;
  border-radius: 20px;
  background: var(--surface);
  border: 1.5px solid var(--line);
}}
.st-group-title {{
  display: flex;
  align-items: center;
  gap: 14px;
}}
.st-group-ico {{
  width: 44px;
  height: 44px;
  border-radius: 13px;
  overflow: hidden;
  flex-shrink: 0;
}}
.st-group-ico svg {{ width: 44px; height: 44px; display: block; }}
.st-group-title h3 {{
  margin: 0;
  font-size: 19px;
  font-weight: 900;
}}
.st-group-title p {{
  margin: 2px 0 0;
  font-size: 13.5px;
  color: var(--muted);
}}

/* Pricing Cards Grid — Uniform Card Layout & Single-Line Badges */
.st-plans-grid {{
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(278px, 1fr));
  gap: 18px;
  align-items: stretch;
}}
.st-plan-card {{
  background: var(--surface);
  border: 1.5px solid var(--line);
  border-radius: 24px;
  padding: 20px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  position: relative;
  box-shadow: var(--shadow-card);
  transition: transform 0.18s ease, border-color 0.18s ease;
  min-width: 0;
}}
.st-plan-card:hover {{
  transform: translateY(-4px);
  border-color: var(--gold);
}}
.st-plan-card.is-hot {{
  background: linear-gradient(180deg, #FFFDF5 0%, #FFF3CC 100%);
  color: var(--ink);
  border: 2.5px solid #FFB000;
  box-shadow: 0 18px 42px -12px rgba(245, 158, 11, 0.32), 0 0 0 4px rgba(255, 176, 0, 0.15);
}}
.st-plan-badge-row {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: nowrap !important;
  gap: 8px;
  margin-bottom: 14px;
}}
.st-plan-tag {{
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: 26px;
  padding: 0 10px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 800;
  white-space: nowrap !important;
  line-height: 1;
  flex-shrink: 0;
}}
.st-plan-hot-pill {{
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: 26px;
  padding: 0 11px;
  border-radius: 999px;
  background: linear-gradient(180deg, #FFE074, #FFB000);
  color: #1F1400;
  font-size: 11.5px;
  font-weight: 900;
  white-space: nowrap !important;
  line-height: 1;
  box-shadow: 0 2px 0 #B97E00;
  flex-shrink: 0;
}}
.st-plan-head {{
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 14px;
  min-width: 0;
}}
.st-plan-ico {{
  width: 46px;
  height: 46px;
  border-radius: 13px;
  overflow: hidden;
  flex-shrink: 0;
}}
.st-plan-ico svg {{ width: 46px; height: 46px; display: block; }}
.st-plan-head-text {{
  min-width: 0;
  flex: 1;
}}
.st-plan-name {{
  font-size: 17.5px;
  font-weight: 900;
  line-height: 1.25;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}}
.st-plan-dur {{
  font-size: 12.8px;
  color: var(--muted);
  margin-top: 2px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}}
.st-plan-perks {{
  list-style: none;
  padding: 0;
  margin: 0 0 18px;
  display: flex;
  flex-direction: column;
  gap: 7px;
  font-size: 13.2px;
}}
.st-plan-perks li {{
  display: flex;
  align-items: flex-start;
  gap: 8px;
  line-height: 1.4;
}}
.st-plan-perks li::before {{
  content: "✓";
  color: #16A34A;
  font-weight: 900;
  flex-shrink: 0;
}}
.st-plan-card.is-hot .st-plan-perks li::before {{
  color: #D97706;
}}
.st-plan-cta {{
  width: 100%;
  height: 44px;
  padding: 0 16px;
  border-radius: 14px;
  border: none;
  font: inherit;
  font-size: 14.5px;
  font-weight: 900;
  cursor: pointer;
  background: var(--gold-tint);
  color: #1F1400;
  box-shadow: 0 3px 0 #E2C98A;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  white-space: nowrap;
  transition: all 0.15s ease;
}}
.st-plan-cta:hover {{
  background: var(--gold);
  box-shadow: 0 3px 0 var(--gold-deep);
}}
.st-plan-card.is-hot .st-plan-cta {{
  background: linear-gradient(180deg, #FFD45A, #FFB000);
  color: #1F1400;
  box-shadow: 0 4px 0 #B97E00;
}}

/* Footer */
.st-footer {{
  margin-top: 56px;
  border-top: 1px solid var(--line);
  background: var(--bg-alt);
  padding: 36px 0 48px;
}}
.st-footer-grid {{
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 24px;
}}
.st-footer-cols {{
  display: flex;
  flex-wrap: wrap;
  gap: 42px;
}}
.st-footer-col {{
  display: flex;
  flex-direction: column;
  gap: 8px;
}}
.st-footer-col b {{
  font-size: 14.5px;
  color: var(--ink);
  margin-bottom: 2px;
}}
.st-footer-col a {{
  font-size: 14px;
  color: var(--muted);
}}
.st-footer-col a:hover {{ color: var(--ink); }}

/* Mobile Bottom Navigation Bar (iOS Tab Bar) */
.st-bottom-nav {{
  display: none;
}}

/* Picker Sticky Deck & Filter Bar */
.pk-sticky-deck {{
  position: sticky;
  top: 66px;
  z-index: 45;
  margin-bottom: 14px;
  background: rgba(255, 253, 246, 0.96);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  border: 2px solid #F5C242;
  border-radius: 22px;
  padding: 14px 18px;
  box-shadow: 0 14px 32px -14px rgba(217, 130, 0, 0.24);
}}
.pk-top-row {{
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 12px;
  padding-bottom: 10px;
  border-bottom: 1px dashed var(--line);
}}
.pk-slots-grid {{
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
}}
.pk-filter-bar {{
  background: var(--surface);
  border: 1.5px solid var(--line);
  border-radius: 18px;
  padding: 12px 16px;
  margin-bottom: 18px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}}

/* Floating Toast on /custom */
#cs-toast-msg.cs-msg {{
  position: fixed !important;
  top: 72px !important;
  left: 16px !important;
  right: 16px !important;
  max-width: 460px !important;
  margin: 0 auto !important;
  z-index: 9999 !important;
  box-shadow: 0 14px 34px rgba(28, 22, 11, 0.22) !important;
  border-radius: 14px !important;
  padding: 12px 16px !important;
  font-weight: 800 !important;
  text-align: center !important;
}}

/* ==========================================================================
   COMPREHENSIVE MOBILE-FIRST RESPONSIVE OVERHAUL (iPhone / Android <= 768px)
   ========================================================================== */
@media (max-width: 768px) {{
  body {{
    padding-bottom: 78px !important;
  }}
  /* Prevent iOS Safari auto-zoom on input focus */
  input, select, textarea, .ud-input, .st-quick-input {{
    font-size: 16px !important;
  }}

  /* Slim Topbar */
  .st-nav {{
    padding: 9px 12px !important;
    gap: 8px !important;
  }}
  .st-brand {{
    gap: 8px !important;
    min-width: 0;
  }}
  .st-brand-mark {{
    width: 34px !important;
    height: 34px !important;
    border-radius: 10px !important;
  }}
  .st-brand-text b {{
    font-size: 15.5px !important;
    white-space: nowrap;
  }}
  .st-brand-text small {{
    display: none !important;
  }}
  .st-actions {{
    gap: 6px !important;
  }}
  .st-actions .st-pill-btn {{
    padding: 7px 11px !important;
    font-size: 12px !important;
    height: 34px !important;
  }}
  .st-mob-toggle {{
    width: 34px !important;
    height: 34px !important;
    font-size: 17px !important;
    border-radius: 10px !important;
  }}
  .st-mob-menu {{
    padding: 10px 14px 14px !important;
  }}

  /* Containers */
  .st-container {{
    padding: 0 12px !important;
  }}
  .site-index .lk-sub,
  .site-index .lk-guide {{
    padding: 16px 12px 48px !important;
  }}

  /* Hero Section on Mobile */
  .st-hero {{
    padding: 12px 0 22px !important;
  }}
  .st-hero-grid {{
    gap: 14px !important;
  }}
  .st-hero-left {{
    padding: 16px 14px !important;
    border-radius: 22px !important;
  }}
  .st-eyebrow-row {{
    flex-wrap: nowrap !important;
    overflow-x: auto !important;
    -webkit-overflow-scrolling: touch;
    scrollbar-width: none;
    margin: 0 -4px 12px !important;
    padding: 0 4px 4px !important;
    gap: 6px !important;
  }}
  .st-eyebrow-row::-webkit-scrollbar {{
    display: none;
  }}
  .st-chip {{
    font-size: 11px !important;
    padding: 4px 9px !important;
    height: 25px !important;
  }}
  .st-hero-title {{
    font-size: 23.5px !important;
    line-height: 1.2 !important;
    margin-bottom: 8px !important;
  }}
  .st-hero-desc {{
    font-size: 13.8px !important;
    line-height: 1.5 !important;
    margin-bottom: 14px !important;
  }}

  /* 4 Platform Jump Cards: Clean 2x2 iOS Widget Grid on Mobile */
  .st-platform-jump {{
    grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
    gap: 8px !important;
    margin-bottom: 14px !important;
  }}
  .st-pcard {{
    height: auto !important;
    padding: 10px 11px !important;
    border-radius: 15px !important;
    gap: 9px !important;
  }}
  .st-pcard-ico {{
    width: 36px !important;
    height: 36px !important;
    border-radius: 10px !important;
  }}
  .st-pcard-ico svg {{
    width: 36px !important;
    height: 36px !important;
  }}
  .st-pcard-body b {{
    font-size: 12.8px !important;
    white-space: normal !important;
    display: -webkit-box !important;
    -webkit-line-clamp: 1 !important;
    -webkit-box-orient: vertical !important;
  }}
  .st-pcard-body small {{
    font-size: 11px !important;
  }}

  /* Quick Lookup Bar in Hero */
  .st-quick-bar {{
    padding: 12px !important;
    border-radius: 16px !important;
  }}
  .st-quick-label {{
    font-size: 12px !important;
  }}
  .st-quick-row {{
    display: grid !important;
    grid-template-columns: 1fr 1fr !important;
    gap: 8px !important;
  }}
  .st-quick-input {{
    grid-column: 1 / -1 !important;
    width: 100% !important;
    min-width: 0 !important;
    padding: 10px 12px !important;
  }}
  .st-quick-row .st-pill-btn {{
    width: 100% !important;
    justify-content: center !important;
    padding: 10px 8px !important;
    font-size: 12.5px !important;
  }}

  /* 3 Showcase Cards on Mobile */
  .st-hero-right {{
    gap: 12px !important;
  }}
  .st-showcase-card {{
    padding: 15px 14px !important;
    border-radius: 20px !important;
  }}
  .st-sc-top {{
    flex-wrap: wrap !important;
    gap: 6px !important;
    margin-bottom: 8px !important;
  }}
  .st-sc-badge {{
    font-size: 10.5px !important;
    padding: 0 9px !important;
    height: 24px !important;
    max-width: 100%;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  .st-showcase-card h3.st-sc-title {{
    font-size: 16.5px !important;
  }}
  .st-sc-sub {{
    font-size: 12.8px !important;
    margin-bottom: 10px !important;
  }}
  .st-sc-pills {{
    grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
    gap: 5px !important;
    margin-bottom: 10px !important;
  }}
  .st-sc-pill {{
    font-size: 11.2px !important;
    padding: 5px 8px !important;
  }}
  .st-sc-actions {{
    display: grid !important;
    grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
    gap: 7px !important;
  }}
  .st-sc-btn {{
    width: 100% !important;
    font-size: 11.8px !important;
    padding: 8px 6px !important;
    height: auto !important;
    min-height: 36px !important;
    white-space: nowrap !important;
    overflow: hidden !important;
    text-overflow: ellipsis !important;
  }}

  /* Section Headers & Ecosystem Cards */
  .st-sec {{
    padding: 22px 0 !important;
  }}
  .st-sec-head {{
    margin-bottom: 16px !important;
  }}
  .st-sec-head h2 {{
    font-size: 22px !important;
  }}
  .st-sec-head p {{
    font-size: 13.5px !important;
  }}
  .st-feat-card {{
    padding: 16px !important;
    border-radius: 18px !important;
  }}

  /* Pricing Filter Tabs: Horizontal Swipe Bar */
  .st-cat-bar {{
    flex-wrap: nowrap !important;
    justify-content: flex-start !important;
    overflow-x: auto !important;
    -webkit-overflow-scrolling: touch;
    scrollbar-width: none;
    margin: 0 -12px 18px !important;
    padding: 2px 12px 8px !important;
    gap: 7px !important;
  }}
  .st-cat-bar::-webkit-scrollbar {{
    display: none;
  }}
  .st-cat-btn {{
    height: 36px !important;
    padding: 0 13px !important;
    font-size: 12.8px !important;
    flex-shrink: 0 !important;
  }}

  /* Group Header & Pricing Cards */
  .st-group-block {{
    margin-bottom: 24px !important;
  }}
  .st-group-header {{
    padding: 12px 14px !important;
    border-radius: 16px !important;
    gap: 10px !important;
  }}
  .st-group-title {{
    gap: 10px !important;
  }}
  .st-group-ico {{
    width: 38px !important;
    height: 38px !important;
    border-radius: 11px !important;
  }}
  .st-group-ico svg {{
    width: 38px !important;
    height: 38px !important;
  }}
  .st-group-title h3 {{
    font-size: 15.8px !important;
    line-height: 1.25 !important;
  }}
  .st-group-title p {{
    font-size: 12.2px !important;
  }}
  .st-plans-grid {{
    grid-template-columns: 1fr !important;
    gap: 12px !important;
  }}
  .st-plan-card {{
    padding: 16px !important;
    border-radius: 20px !important;
  }}
  .st-plan-name {{
    font-size: 16.5px !important;
    white-space: normal !important;
  }}
  .plan-after {{
    display: grid !important;
    grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
    gap: 8px !important;
    padding: 12px !important;
  }}
  .plan-after > span {{
    grid-column: 1 / -1 !important;
  }}
  .plan-after .plan-tool {{
    width: 100% !important;
    justify-content: center !important;
    text-align: center !important;
    font-size: 12.2px !important;
    padding: 8px 6px !important;
  }}

  /* Custom Studio (/custom) & Picker (/picker) on Mobile */
  .about-hero.cs-hero h1,
  .lk-guide h1 {{
    font-size: 22px !important;
    line-height: 1.22 !important;
  }}
  .about-hero.cs-hero .about-lead,
  .lk-guide .lead {{
    font-size: 13.5px !important;
  }}
  /* Compact Top Preview Card on /custom instead of giant 320px box */
  .site-index .cs-preview {{
    display: grid !important;
    grid-template-columns: 78px 1fr !important;
    align-items: center !important;
    gap: 12px !important;
    padding: 12px !important;
    border-radius: 18px !important;
    position: static !important;
  }}
  .site-index .cs-preview-frame {{
    width: 78px !important;
    height: 78px !important;
    margin: 0 !important;
    border-radius: 16px !important;
    grid-row: 1 / 3 !important;
  }}
  .site-index .cs-preview-text {{
    margin: 0 !important;
    text-align: left !important;
  }}
  .site-index .cs-preview .btn {{
    padding: 8px 10px !important;
    font-size: 12.5px !important;
    min-height: 36px !important;
  }}
  .site-index .cs-gate {{
    padding: 14px !important;
    border-radius: 18px !important;
  }}
  .site-index .cs-gate-row {{
    display: flex !important;
    flex-wrap: wrap !important;
    gap: 8px !important;
  }}
  .site-index .cs-gate-row .ud-input {{
    flex: 1 1 100% !important;
    min-width: 0 !important;
  }}
  .site-index .cs-gate-row .btn {{
    flex: 1 1 100% !important;
    width: 100% !important;
  }}
  .site-index .cs-tabs {{
    display: flex !important;
    flex-wrap: nowrap !important;
    overflow-x: auto !important;
    -webkit-overflow-scrolling: touch;
    scrollbar-width: none;
    gap: 6px !important;
    padding-bottom: 4px !important;
  }}
  .site-index .cs-tabs::-webkit-scrollbar {{
    display: none;
  }}
  .site-index .cs-tabs .cs-tab {{
    flex-shrink: 0 !important;
    white-space: nowrap !important;
    font-size: 12.5px !important;
    padding: 7px 12px !important;
  }}
  .site-index .cs-grid {{
    grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
    gap: 10px !important;
  }}
  .site-index .cs-dock {{
    bottom: 66px !important;
    left: 10px !important;
    right: 10px !important;
    padding: 8px 10px !important;
    border-radius: 16px !important;
  }}

  /* Picker Sticky Deck on Mobile — Compact 2x2 Slots so 126 Filters are easily visible */
  .pk-sticky-deck {{
    top: 54px !important;
    padding: 10px 12px !important;
    border-radius: 18px !important;
    margin-bottom: 12px !important;
  }}
  .pk-top-row {{
    gap: 8px !important;
    margin-bottom: 8px !important;
    padding-bottom: 8px !important;
  }}
  .pk-slots-grid {{
    grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
    gap: 6px !important;
  }}
  .pk-slot-card {{
    padding: 7px 9px !important;
    border-radius: 12px !important;
  }}
  .pk-filter-bar {{
    padding: 10px 12px !important;
    border-radius: 16px !important;
  }}
  #q-search {{
    max-width: 100% !important;
    width: 100% !important;
  }}

  /* Floating Assistant & Modals on Mobile */
  .ga-root {{
    bottom: 72px !important;
    right: 12px !important;
  }}
  .ga-fab {{
    transform: scale(0.86);
    transform-origin: bottom right;
  }}
  .ud-overlay {{
    padding: 12px !important;
    align-items: flex-end !important;
  }}
  .ud-box {{
    width: 100% !important;
    max-width: 100% !important;
    border-radius: 22px 22px 18px 18px !important;
    padding: 18px 16px !important;
    max-height: 88vh !important;
    overflow-y: auto !important;
  }}

  /* Mobile Bottom Navigation Bar (iOS App Tab Bar) */
  .st-bottom-nav {{
    display: grid !important;
    grid-template-columns: repeat(5, 1fr);
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    z-index: 90;
    background: rgba(255, 253, 248, 0.94);
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
    border-top: 1px solid var(--line-strong);
    padding: 6px 6px calc(6px + env(safe-area-inset-bottom, 0px));
    box-shadow: 0 -6px 24px rgba(28, 22, 11, 0.08);
  }}
  .st-bnav-item {{
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 2px;
    padding: 4px 2px;
    border-radius: 10px;
    font: inherit;
    font-size: 10.5px;
    font-weight: 800;
    color: var(--muted);
    background: none;
    border: none;
    cursor: pointer;
    text-decoration: none;
    white-space: nowrap;
  }}
  .st-bnav-item i {{
    font-style: normal;
    font-size: 17px;
    line-height: 1.1;
  }}
  .st-bnav-item.active {{
    color: #B45309;
    background: var(--gold-tint);
  }}
}}

@media (max-width: 400px) {{
  .st-actions .st-pill-btn:not(.primary) {{
    display: none !important;
  }}
  .st-sc-actions {{
    grid-template-columns: 1fr !important;
  }}
}}
</style>
</head>"""


# 5 Distinct Custom App Icons (SVG) for the 5 Service Categories — Bright Glossy iOS App Store Style
SVG_ICON_LOCKET_SINGLE = """<svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect width="48" height="48" rx="13" fill="url(#lg_s)"/>
  <path d="M24 36.2C24.3 36.2 24.7 36.02 25 35.84C32.4 31.1 37.2 25.55 37.2 19.95C37.2 15.3 34 12 29.8 12C27.25 12 25.25 13.42 24 15.6C22.75 13.42 20.75 12 18.2 12C14 12 10.8 15.3 10.8 19.95C10.8 25.55 15.6 31.1 23 35.84C23.3 36.02 23.7 36.2 24 36.2Z" fill="#FFFDF8"/>
  <defs>
    <linearGradient id="lg_s" x1="0" y1="0" x2="48" y2="48" gradientUnits="userSpaceOnUse"><stop stop-color="#FFD43B"/><stop offset="1" stop-color="#F59E0B"/></linearGradient>
  </defs>
</svg>"""

SVG_ICON_LOCKET_GROUP = """<svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect width="48" height="48" rx="13" fill="url(#lg_grp)"/>
  <path d="M18.5 31.5C18.7 31.5 19 31.38 19.2 31.25C24.2 28 27.5 24.2 27.5 20.4C27.5 17.2 25.3 15 22.5 15C20.7 15 19.35 15.96 18.5 17.45C17.65 15.96 16.3 15 14.5 15C11.7 15 9.5 17.2 9.5 20.4C9.5 24.2 12.8 28 17.8 31.25C18 31.38 18.3 31.5 18.5 31.5Z" fill="#FFF" fill-opacity="0.95"/>
  <path d="M30.5 34.5C30.7 34.5 31 34.38 31.2 34.25C36.2 31 39.5 27.2 39.5 23.4C39.5 20.2 37.3 18 34.5 18C32.7 18 31.35 18.96 30.5 20.45C29.65 18.96 28.3 18 26.5 18C23.7 18 21.5 20.2 21.5 23.4C21.5 27.2 24.8 31 29.8 34.25C30 34.38 30.3 34.5 30.5 34.5Z" fill="#FFE074"/>
  <defs>
    <linearGradient id="lg_grp" x1="0" y1="0" x2="48" y2="48" gradientUnits="userSpaceOnUse"><stop stop-color="#FF5E97"/><stop offset="1" stop-color="#FF8A3D"/></linearGradient>
  </defs>
</svg>"""

SVG_ICON_COMBO = """<svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect width="48" height="48" rx="13" fill="url(#lg_cb)"/>
  <path d="M18 29C18.2 29 18.45 28.9 18.62 28.78C23.1 25.9 26 22.5 26 19.1C26 16.3 24.05 14.3 21.5 14.3C19.95 14.3 18.75 15.15 18 16.48C17.25 15.15 16.05 14.3 14.5 14.3C11.95 14.3 10 16.3 10 19.1C10 22.5 12.9 25.9 17.38 28.78C17.55 28.9 17.8 29 18 29Z" fill="#FFE074"/>
  <circle cx="32" cy="30" r="10.5" fill="#1ED760" stroke="#FFF" stroke-width="1.5"/>
  <path d="M27.8 28.2C30.5 27.4 33.8 27.6 36.2 29.1M28.5 30.8C30.7 30.1 33.3 30.3 35.3 31.5M29.2 33.3C31 32.8 33 32.9 34.5 33.9" stroke="#052E16" stroke-width="1.8" stroke-linecap="round"/>
  <defs>
    <linearGradient id="lg_cb" x1="0" y1="0" x2="48" y2="48" gradientUnits="userSpaceOnUse"><stop stop-color="#8B5CF6"/><stop offset="1" stop-color="#EC4899"/></linearGradient>
  </defs>
</svg>"""

SVG_ICON_SPOTIFY = """<svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect width="48" height="48" rx="13" fill="url(#lg_sp)"/>
  <path d="M14.5 20.2C20.6 18.4 28.3 18.8 34 22.2" stroke="#FFFFFF" stroke-width="3.2" stroke-linecap="round"/>
  <path d="M16.2 25.5C21.3 24 27.6 24.4 32.2 27.2" stroke="#FFFFFF" stroke-width="2.8" stroke-linecap="round"/>
  <path d="M17.8 30.5C21.9 29.4 26.8 29.7 30.4 31.9" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round"/>
  <defs>
    <linearGradient id="lg_sp" x1="0" y1="0" x2="48" y2="48" gradientUnits="userSpaceOnUse"><stop stop-color="#22E06B"/><stop offset="1" stop-color="#149E46"/></linearGradient>
  </defs>
</svg>"""

SVG_ICON_ANDROID = """<svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect width="48" height="48" rx="13" fill="url(#lg_adr)"/>
  <path d="M16.2 16.2L13.8 12.2M31.8 16.2L34.2 12.2" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round"/>
  <path d="M13 26.5C13 20.4 17.9 15.5 24 15.5C30.1 15.5 35 20.4 35 26.5V28.5C35 29.6 34.1 30.5 33 30.5H15C13.9 30.5 13 29.6 13 28.5V26.5Z" fill="#FFFFFF"/>
  <circle cx="19.5" cy="23" r="1.8" fill="#0284C7"/>
  <circle cx="28.5" cy="23" r="1.8" fill="#0284C7"/>
  <path d="M24 38C24.15 38 24.35 37.9 24.5 37.8C27.5 35.8 29.5 33.6 29.5 31.3C29.5 29.4 28.2 28.1 26.5 28.1C25.4 28.1 24.55 28.7 24 29.6C23.45 28.7 22.6 28.1 21.5 28.1C19.8 28.1 18.5 29.4 18.5 31.3C18.5 33.6 20.5 35.8 23.5 37.8C23.65 37.9 23.85 38 24 38Z" fill="#FFD43B"/>
  <defs>
    <linearGradient id="lg_adr" x1="0" y1="0" x2="48" y2="48" gradientUnits="userSpaceOnUse"><stop stop-color="#38BDF8"/><stop offset="1" stop-color="#0284C7"/></linearGradient>
  </defs>
</svg>"""

SVG_ICON_YOUTUBE = """<svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
  <rect width="48" height="48" rx="13" fill="url(#lg_yt)"/>
  <rect x="9" y="13" width="30" height="22" rx="6" fill="#FFFFFF" fill-opacity="0.18"/>
  <path d="M20.5 18.2L30.8 24L20.5 29.8V18.2Z" fill="#FFFFFF"/>
  <circle cx="35.5" cy="34.5" r="7.5" fill="#FFB000" stroke="#FFFFFF" stroke-width="1.5"/>
  <path d="M32.8 34.5L34.7 36.4L38.4 32.6" stroke="#1F1400" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
  <defs>
    <linearGradient id="lg_yt" x1="0" y1="0" x2="48" y2="48" gradientUnits="userSpaceOnUse"><stop stop-color="#FF2E4C"/><stop offset="1" stop-color="#C8001A"/></linearGradient>
  </defs>
</svg>"""


def _render_topbar(active: str = "home") -> str:
    def cls(k: str) -> str:
        return "st-link active" if active == k else "st-link"

    return f"""<header class="st-header">
  <nav class="st-nav">
    <a class="st-brand" href="/">
      <div class="st-brand-mark" style="overflow:hidden;padding:0;background:none">
        <img src="/assets/img-locket/uplocket-logo.jpg" alt="UpLocket Studio" style="width:100%;height:100%;object-fit:cover;border-radius:12px"/>
      </div>
      <div class="st-brand-text">
        <b>UpLocket Studio</b>
        <small>Locket iOS &bull; Android APK &bull; Spotify 5G</small>
      </div>
    </a>

    <div class="st-links">
      <a class="{cls('home')}" href="/">Trang Chủ</a>
      <a class="{cls('custom')}" href="/custom">56 Khung &amp; Tên 1 Chữ</a>
      <a class="{cls('picker')}" href="/picker">Phối 4 Filter</a>
      <a class="{cls('guide')}" href="/install-guide">Hướng Dẫn Cài</a>
    </div>

    <div class="st-actions">
      <button type="button" class="st-pill-btn" onclick="window.openKeyModal ? openKeyModal() : (sessionStorage.setItem('ud_open_modal','key'), window.location.href='/')">🔑 Nhập Key</button>
      <button type="button" class="st-pill-btn primary" onclick="window.openReinstallModal ? openReinstallModal() : (sessionStorage.setItem('ud_open_modal','reinstall'), window.location.href='/')">📲 Lấy Link Cài</button>
      <button type="button" class="st-mob-toggle" onclick="document.getElementById('st-mob-menu').classList.toggle('open')" aria-label="Menu">☰</button>
    </div>
  </nav>
  <div id="st-mob-menu" class="st-mob-menu">
    <a href="/" class="{'active' if active=='home' else ''}">🏠 Trang Chủ</a>
    <a href="/custom" class="{'active' if active=='custom' else ''}">🖼️ Đổi 56 Khung Widget &amp; Tên 1 Chữ</a>
    <a href="/picker" class="{'active' if active=='picker' else ''}">🎛️ Nút Nổi Phối 1–4 Filter Camera</a>
    <a href="/install-guide" class="{'active' if active=='guide' else ''}">📖 Hướng Dẫn Cài Đặt (iOS / 5G / Android)</a>
  </div>
</header>
<nav class="st-bottom-nav" aria-label="Điều hướng di động">
  <a href="/" class="st-bnav-item {'active' if active=='home' else ''}"><i>🏠</i><span>Trang Chủ</span></a>
  <a href="/custom" class="st-bnav-item {'active' if active=='custom' else ''}"><i>🖼️</i><span>56 Khung</span></a>
  <a href="/picker" class="st-bnav-item {'active' if active=='picker' else ''}"><i>🎛️</i><span>4 Filter</span></a>
  <a href="/install-guide" class="st-bnav-item {'active' if active=='guide' else ''}"><i>📖</i><span>Hướng Dẫn</span></a>
  <button type="button" class="st-bnav-item" onclick="window.openReinstallModal ? openReinstallModal() : (sessionStorage.setItem('ud_open_modal','reinstall'), window.location.href='/')"><i>📲</i><span>Lấy Link</span></button>
</nav>"""


def _render_footer() -> str:
    return """<footer class="st-footer">
  <div class="st-container">
    <div class="st-footer-grid">
      <div style="max-width:340px">
        <div class="st-brand" style="margin-bottom:10px">
          <div class="st-brand-mark" style="width:36px;height:36px;overflow:hidden;padding:0;background:none">
            <img src="/assets/img-locket/uplocket-logo.jpg" alt="UpLocket Studio" style="width:100%;height:100%;object-fit:cover;border-radius:10px"/>
          </div>
          <div class="st-brand-text">
            <b>UpLocket Studio</b>
            <small>Hệ thống tiện ích Locket Gold &amp; Spotify</small>
          </div>
        </div>
        <p style="font-size:13.5px;color:var(--muted);margin:0">Hỗ trợ đầy đủ Locket Gold iOS (DoH DNS 1–4 máy), Locket Gold Android (APK VIP 1–4 máy), Spotify Premium iOS (5G &amp; Wi-Fi), 56 Khung Widget &amp; Phối 4 Filter.</p>
      </div>
      <div class="st-footer-cols">
        <div class="st-footer-col">
          <b>Dịch Vụ</b>
          <a href="/install-guide">Locket Gold iOS (DoH DNS)</a>
          <a href="/install-guide#tab-spotify">Spotify Premium (5G &amp; Wi-Fi)</a>
          <a href="/install-guide#tab-android">Locket Gold Android (APK)</a>
          <a href="/custom">56 Khung Widget &amp; Tên 1 Chữ</a>
          <a href="/picker">Phối 4 Filter Camera</a>
        </div>
        <div class="st-footer-col">
          <b>Công Cụ Tùy Chỉnh</b>
          <a href="/custom">Đổi 56 Khung Widget (/custom)</a>
          <a href="/custom">Đổi Tên 1 Chữ &amp; Caption Màu</a>
          <a href="/picker">Nút Nổi Phối 4 Filter (/picker)</a>
        </div>
        <div class="st-footer-col">
          <b>Cài Đặt &amp; Hỗ Trợ</b>
          <a href="/install-guide">Hướng Dẫn Cài DNS iPhone</a>
          <a href="/install-guide#tab-spotify">Cài Module 5G Shadowrocket</a>
          <a href="/install-guide#tab-android">Cài APK Locket Gold Android</a>
        </div>
      </div>
    </div>
  </div>
</footer>"""


def render_uplocket_storefront(db: dict, page: str = "home") -> bytes:
    html = f"""{_shared_head("UpLocket Studio · Locket Gold iOS, Android APK & Spotify Premium 5G")}
<body>
<div class="landing-scope">
 <div class="site-index min-h-screen">
  {_render_topbar("home")}

  <main class="st-container">
    <!-- HERO SECTION: Distinct Category Icons, Single-Line Badges -->
    <section class="st-hero">
      <div class="st-hero-grid">
        <div class="st-hero-left">
          <div>
            <div class="st-eyebrow-row">
              <span class="st-chip gold">👑 Locket iOS</span>
              <span class="st-chip combo">🔥 Combo 2in1</span>
              <span class="st-chip spotify">🎧 Spotify 5G</span>
              <span class="st-chip" style="background:#FEE2E2;color:#991B1B">🎬 Chặn Ads &amp; YouTube</span>
              <span class="st-chip android">🤖 Android APK</span>
            </div>
            <h1 class="st-hero-title">
              Nâng Cấp <span class="hl-gold">Locket Gold</span>, <span class="hl-spotify">Spotify Premium</span> &amp; <span class="hl-android">Android APK</span> Tự Động
            </h1>
            <p class="st-hero-desc">
              Chỉ cần dán <b>@username</b> hoặc link Locket, hệ thống tự động cấp hồ sơ <b>DNS iOS (.mobileconfig)</b>, <b>Module 5G Spotify</b> hoặc <b>File APK Android</b> riêng cho máy bạn. Tích hợp độc quyền <b>56 Khung Widget</b>, <b>Phối 4 Lớp Filter (126 Filter)</b> &amp; <b>Đổi Tên 1 Chữ</b>.
            </p>

            <!-- 4 Platform Quick-Select Cards (Distinct SVG App Icons & Strict 1-Line Copy) -->
            <div class="st-platform-jump">
              <button type="button" class="st-pcard" onclick="location.href='/custom'">
                <div class="st-pcard-ico">{SVG_ICON_LOCKET_SINGLE}</div>
                <div class="st-pcard-body">
                  <b>Locket Gold iOS (1–4 Máy)</b>
                  <small>Hồ sơ DoH DNS, 56 Khung &amp; Phối 4 Filter</small>
                </div>
              </button>
              <button type="button" class="st-pcard" onclick="location.href='/custom'">
                <div class="st-pcard-ico">{SVG_ICON_COMBO}</div>
                <div class="st-pcard-body">
                  <b>Combo Locket + Spotify</b>
                  <small>Một hồ sơ mở khóa cả hai dịch vụ</small>
                </div>
              </button>
              <button type="button" class="st-pcard" onclick="location.href='/install-guide#tab-spotify'">
                <div class="st-pcard-ico">{SVG_ICON_SPOTIFY}</div>
                <div class="st-pcard-body">
                  <b>Spotify Premium 5G/Wi-Fi</b>
                  <small>Hướng dẫn cài Module 5G &amp; DoH DNS</small>
                </div>
              </button>
              <button type="button" class="st-pcard" onclick="location.href='/install-guide#tab-android'">
                <div class="st-pcard-ico">{SVG_ICON_ANDROID}</div>
                <div class="st-pcard-body">
                  <b>Locket Gold Android (APK)</b>
                  <small>Hướng dẫn tải &amp; cài file APK</small>
                </div>
              </button>
            </div>
          </div>

          <!-- Instant Lookup / Reinstall / Key Bar -->
          <div class="st-quick-bar">
            <div class="st-quick-label">
              <span>⚡ Đã có mã Key? Kiểm tra &amp; lấy link cài ngay:</span>
              <a href="/custom" style="color:var(--gold-deep);text-decoration:underline">Mở Custom Studio &rarr;</a>
            </div>
            <form class="st-quick-row" onsubmit="handleHeroLookup(event)">
              <input id="hero-user-inp" class="st-quick-input" placeholder="Nhập @username hoặc dán link locket.cam/..." autocapitalize="none" spellcheck="false"/>
              <button type="submit" class="st-pill-btn primary">🔍 Kiểm Tra &amp; Tải Hồ Sơ</button>
              <button type="button" class="st-pill-btn" onclick="openKeyModal()">🔑 Nhập Mã Key</button>
            </form>
          </div>
        </div>

        <!-- Right Column: 3 Live Service Cards (Warm Light Pastel Gradients) -->
        <div class="st-hero-right">
          <!-- Card 1: Locket Gold iOS + 56 Frames + 4-Filter Mixer -->
          <div class="st-showcase-card dark-gold">
            <div>
              <div class="st-sc-top">
                <span class="st-sc-badge" style="background:#FDE68A;color:#92400E">👑 Locket Gold iOS &bull; Custom Studio</span>
              </div>
              <h3 class="st-sc-title">Locket Gold VIP + Phối 4 Lớp Filter</h3>
              <p class="st-sc-sub">Gộp Màu Da + Tuyết Rơi / Sao Băng / Mưa Tim + Ống Kính Dazz Cam + Khung Viền ngay trong ô chụp đầu tiên của Locket.</p>
              <div class="st-sc-pills">
                <span class="st-sc-pill">🖼️ 56 Khung Widget VIP</span>
                <span class="st-sc-pill">🎛️ Nút Nổi Phối 4 Filter</span>
                <span class="st-sc-pill">✏️ Đổi Tên 1 Chữ (Vợ/Chồng)</span>
                <span class="st-sc-pill">💖 Caption Màu Gradient</span>
              </div>
            </div>
            <div class="st-sc-actions">
              <a class="st-sc-btn" style="background:#FFB000;color:#1F1400;box-shadow:0 2px 0 #C47A00" href="/custom">🎨 Đổi 56 Khung &amp; Tên 1 Chữ</a>
              <a class="st-sc-btn" style="background:#FFFFFF;color:#78350F;border:1px solid #F3D47C" href="/picker">🎛️ Mở Bảng Phối 4 Filter</a>
            </div>
          </div>

          <!-- Card 2: Spotify Premium iOS (5G & Wi-Fi) -->
          <div class="st-showcase-card dark-spotify">
            <div>
              <div class="st-sc-top">
                <span class="st-sc-badge" style="background:#A7F3D0;color:#065F46">🎧 Spotify Premium iOS (5G &amp; Wi-Fi)</span>
              </div>
              <h3 class="st-sc-title">Spotify Premium Không Cần Đổi Nick</h3>
              <p class="st-sc-sub">Bơm trực tiếp gói Premium qua Protobuf UCS + DoH DNS &amp; Module Shadowrocket 5G. Nghe nhạc 320kbps, không quảng cáo, tua bài vô hạn.</p>
            </div>
            <div class="st-sc-actions">
              <button type="button" class="st-sc-btn" style="background:#16A34A;color:#FFFFFF;box-shadow:0 2px 0 #14532D" onclick="location.href='/install-guide#tab-spotify'">🎧 Hướng Dẫn Spotify</button>
              <button type="button" class="st-sc-btn" style="background:#FFFFFF;color:#065F46;border:1px solid #86EFAC" onclick="location.href='/custom'">🔥 Mở Custom Studio</button>
            </div>
          </div>

          <!-- Card 3: Locket Gold Android APK -->
          <div class="st-showcase-card dark-android">
            <div>
              <div class="st-sc-top">
                <span class="st-sc-badge" style="background:#BAE6FD;color:#075985">🤖 Locket Gold Android (APK 1–4 Máy)</span>
              </div>
              <h3 class="st-sc-title">Hỗ Trợ Mọi Máy Android (Samsung, Xiaomi, OPPO...)</h3>
              <p class="st-sc-sub">Tải trực tiếp file APK Locket Gold VIP đã mở khóa sẵn Gold Vĩnh Viễn, 126 Filter Camera, Khung Widget &amp; Tên 1 Chữ, khóa DRM 1–4 máy.</p>
            </div>
            <div class="st-sc-actions">
              <button type="button" class="st-sc-btn" style="background:#0284C7;color:#FFFFFF;box-shadow:0 2px 0 #075985" onclick="location.href='/install-guide#tab-android'">🤖 Hướng Dẫn Cài APK</button>
              <a class="st-sc-btn" style="background:#FFFFFF;color:#075985;border:1px solid #7DD3FC" href="/install-guide#tab-android">📖 Cách Cài APK</a>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- SECTION 2: 6 REAL CAPABILITIES OF OUR SERVER (With Custom Vector App Icons) -->
    <section class="st-sec" id="ecosystem">
      <div class="st-sec-head">
        <span class="st-sec-kicker">Tính Năng Thật 100% Trên Server</span>
        <h2>Hệ Sinh Thái Đầy Đủ Cho Cả iPhone &amp; Android</h2>
        <p>Tất cả tính năng dưới đây đều đang vận hành trực tiếp trên máy chủ — không dùng số liệu ảo, kích hoạt là dùng ngay.</p>
      </div>
      <div class="st-feat-grid">
        <div class="st-feat-card">
          <div>
            <div class="st-feat-top">
              <div class="st-feat-icon">{SVG_ICON_LOCKET_SINGLE}</div>
              <span class="st-chip gold">iOS DoH DNS</span>
            </div>
            <h3>Locket Gold iOS (1 đến 4 Máy)</h3>
            <p>Cấp hồ sơ <code>.mobileconfig</code> riêng cho từng khách hoặc nhóm Couple / Hội bạn 2–4 máy. Quay video 60s HD, đăng ảnh thư viện, xem ai xem hồ sơ.</p>
          </div>
          <a class="st-feat-link" href="/custom">Mở Custom Studio &amp; đổi 56 khung &rarr;</a>
        </div>

        <div class="st-feat-card">
          <div>
            <div class="st-feat-top">
              <div class="st-feat-icon">{SVG_ICON_LOCKET_GROUP}</div>
              <span class="st-chip group">56 Khung + 126 Filter</span>
            </div>
            <h3>Phối 4 Lớp Filter &amp; 56 Khung Widget</h3>
            <p>Trộn tự do 1–4 lớp hiệu ứng (Màu Da Film + Tuyết rơi / Sao băng / Mưa tim + Ống kính Dazz Cam + Khung viền) tại <b>/picker</b> và đổi 56 khung tại <b>/custom</b>.</p>
          </div>
          <a class="st-feat-link" href="/picker">Mở bảng phối 4 Filter (/picker) &rarr;</a>
        </div>

        <div class="st-feat-card">
          <div>
            <div class="st-feat-top">
              <div class="st-feat-icon">{SVG_ICON_COMBO}</div>
              <span class="st-chip combo">Gộp 2 Trong 1</span>
            </div>
            <h3>Siêu Combo Locket Gold + Spotify</h3>
            <p>Chỉ cần cài 1 hồ sơ duy nhất để mở khóa đồng thời cả Locket Gold VIP lẫn Spotify Premium iOS. Phù hợp cho cả cá nhân lẫn cặp đôi.</p>
          </div>
          <a class="st-feat-link" href="/picker">Mở bảng phối 4 Filter &rarr;</a>
        </div>

        <div class="st-feat-card">
          <div>
            <div class="st-feat-top">
              <div class="st-feat-icon">{SVG_ICON_SPOTIFY}</div>
              <span class="st-chip spotify">5G &amp; Wi-Fi</span>
            </div>
            <h3>Spotify Premium iOS Trực Tiếp</h3>
            <p>Giải mã Protobuf UCS &amp; Bootstrap giúp mở khóa Spotify Premium ngay trên tài khoản chính chủ của bạn, hoạt động mượt trên cả Wi-Fi lẫn mạng 5G di động.</p>
          </div>
          <a class="st-feat-link" href="/install-guide#tab-spotify">Xem hướng dẫn Spotify 5G &rarr;</a>
        </div>

        <div class="st-feat-card">
          <div>
            <div class="st-feat-top">
              <div class="st-feat-icon">{SVG_ICON_ANDROID}</div>
              <span class="st-chip android">Android APK</span>
            </div>
            <h3>Locket Gold Android (1 đến 4 Máy)</h3>
            <p>Người dùng Samsung, Xiaomi, OPPO, Vivo tải trực tiếp bản APK Locket Gold VIP mở khóa sẵn Vĩnh Viễn, khóa bảo mật theo mã thiết bị ANDROID_ID.</p>
          </div>
          <a class="st-feat-link" href="/install-guide#tab-android">Xem hướng dẫn cài APK &rarr;</a>
        </div>

        <div class="st-feat-card">
          <div>
            <div class="st-feat-top">
              <div class="st-feat-icon">{SVG_ICON_LOCKET_SINGLE}</div>
              <span class="st-chip gold">Mã Key &amp; DRM</span>
            </div>
            <h3>Kích Hoạt Bằng Mã Key &amp; Bảo Mật DRM</h3>
            <p>Nhập mã Key do Admin cấp để nhận link tải hồ sơ tức thì. Khóa cứng UID theo số lượng máy, chống share lậu.</p>
          </div>
          <a class="st-feat-link" href="#" onclick="openKeyModal();return false;">Nhập mã Key kích hoạt &rarr;</a>
        </div>
      </div>
    </section>

    <!-- SECTION 3: TOOLS & INSTALL GUIDE -->
    <section class="st-sec" id="tools">
      <div class="st-sec-head">
        <span class="st-sec-kicker">Công Cụ &amp; Hướng Dẫn</span>
        <h2>Kiểm Tra, Cài Đặt &amp; Tùy Chỉnh</h2>
        <p>Tra cứu hồ sơ đã kích hoạt, nhập mã Key hoặc mở các công cụ đổi khung, phối filter.</p>
      </div>

      <div class="plan-after">
        <span>Bắt đầu tại đây:</span>
        <button class="plan-tool" type="button" onclick="openReinstallModal()">📲 Lấy lại link cài DNS / APK</button>
        <button class="plan-tool" type="button" onclick="openKeyModal()">🔑 Nhập mã Key</button>
        <a class="plan-tool" href="/custom">🖼️ Đổi 56 khung viền &amp; Tên 1 chữ</a>
        <a class="plan-tool" href="/picker">🎛️ Phối 4 Filter Camera</a>
        <a class="plan-tool" href="/install-guide">📖 Hướng dẫn cài đặt</a>
      </div>
    </section>

    <!-- UpLocket Floating Assistant (.ga-root) -->
    <div class="ga-root" id="ga-root">
      <div aria-hidden="true" aria-label="Trợ lý UpLocket" class="ga-panel" id="ga-panel">
        <div class="ga-head">
          <span aria-hidden="true" class="wa" style="--wa-size:40px">
            <span class="wa-grid"></span>
            <span class="wa-face"><span class="wa-eyes"><i></i><i></i></span></span>
          </span>
          <div class="ga-head-text">
            <strong>Trợ lý UpLocket Studio</strong>
            <span class="ga-status">Hỗ trợ iOS DNS &bull; Spotify 5G &bull; Android APK</span>
          </div>
          <button aria-label="Đóng trợ lý" class="ga-close" type="button" onclick="toggleAssistant(false)">×</button>
        </div>
        <div aria-live="polite" class="ga-log" id="ga-log">
          <div class="ga-msg is-bot"><p>Xin chào! Bạn đang dùng iPhone hay Android, và cần nâng cấp Locket Gold, Spotify Premium hay lấy lại link cài đặt?</p></div>
        </div>
        <div class="ga-chips">
          <button type="button" onclick="assistantChip('reinstall')">Lấy lại link DNS / APK</button>
          <button type="button" onclick="assistantChip('android')">Locket cho Android</button>
          <button type="button" onclick="assistantChip('spotify')">Spotify Premium 5G</button>
          <button type="button" onclick="assistantChip('key')">Nhập mã Key</button>
          <button type="button" onclick="assistantChip('frames')">Đổi 56 Khung &amp; 4 Filter</button>
        </div>
        <form class="ga-input" onsubmit="handleAssistantSubmit(event)">
          <input id="ga-input-box" aria-label="Tin nhắn cho trợ lý" autocapitalize="none" autocorrect="off" maxlength="300" placeholder="Nhập @username để kiểm tra gói hoặc tải lại hồ sơ…" spellcheck="false"/>
          <button aria-label="Gửi" type="submit">↑</button>
        </form>
      </div>
      <button aria-expanded="false" aria-label="Mở trợ lý UpLocket" class="ga-fab" type="button" onclick="toggleAssistant()">
        <span aria-hidden="true" class="wa" style="--wa-size:60px">
          <span class="wa-grid"></span>
          <span class="wa-face"><span class="wa-eyes"><i></i><i></i></span></span>
        </span>
        <span class="ga-fab-label">Trợ lý</span>
      </button>
    </div>
  </main>

  {_render_footer()}
 </div>
</div>

<!-- Modal Root (.ud-overlay > .ud-box) -->
<div id="ud-modal-root" style="display:none"></div>

<script>
function cleanUsername(val) {{
  let t = (val || '').trim();
  if (t.includes('locket.cam/')) {{
    const parts = t.split('locket.cam/');
    t = parts[parts.length - 1].split('?')[0].split('#')[0];
  }}
  return t.replace(/^@+/, '').trim();
}}

function handleHeroLookup(ev) {{
  ev.preventDefault();
  const val = (document.getElementById('hero-user-inp').value || '').trim();
  if (!val) {{
    openReinstallModal('');
    return;
  }}
  if (val.toUpperCase().startsWith('LK-')) {{
    openKeyModal('', val);
  }} else {{
    openReinstallModal(cleanUsername(val));
  }}
}}

function closeUdModal() {{
  const root = document.getElementById('ud-modal-root');
  root.style.display = 'none';
  root.innerHTML = '';
  document.documentElement.classList.remove('ud-open');
  document.body.style.overflow = '';
}}

function showUdShell(innerHtml) {{
  const root = document.getElementById('ud-modal-root');
  document.documentElement.classList.add('ud-open');
  document.body.style.overflow = 'hidden';
  root.style.display = 'block';
  root.innerHTML = `
    <div class="ud-overlay" onclick="if(event.target===this)closeUdModal()">
      <div class="ud-box" role="dialog" aria-modal="true" aria-labelledby="ud-dialog-title">
        <button type="button" class="ud-close" onclick="closeUdModal()" aria-label="Đóng">
          <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><path d="M18 6 6 18M6 6l12 12"/></svg>
        </button>
        <div id="ud-modal-body">${{innerHtml}}</div>
      </div>
    </div>`;
}}

function copyTextBtn(val, btn) {{
  navigator.clipboard.writeText(val);
  btn.classList.add('done');
  btn.textContent = 'Đã chép';
  setTimeout(() => {{
    btn.classList.remove('done');
    btn.textContent = 'Sao chép';
  }}, 2000);
}}

function renderPaymentDone(info) {{
  const body = document.getElementById('ud-modal-body');
  if (!body) return;
  const fullUrl = window.location.origin + info.dl_url;
  const isAndroid = (info.service === 'android' || String(info.dl_url).endsWith('.apk'));
  const isSpotify = (info.service === 'spotify' || info.service === 'combo');
  const isYoutube = (info.service === 'youtube' || info.service === 'combo');
  const srYtDeep = 'shadowrocket://install?module=' + encodeURIComponent(window.location.origin + '/youtube.sgmodule');
  body.innerHTML = `
    <div class="ud-result">
      <div class="ud-result-icon success" aria-hidden="true">✓</div>
      <h3 class="ud-title" id="ud-dialog-title">Kích hoạt thành công!</h3>
      <p class="ud-sub">${{isAndroid ? 'Bấm nút bên dưới để tải file APK Locket Gold VIP về điện thoại Android của bạn.' : 'Bấm nút bên dưới bằng trình duyệt Safari trên iPhone để cài đặt hồ sơ DNS.'}}</p>
      <div class="ud-result-detail">
        <div class="ud-result-row">
          <span class="ud-result-row-label">Tài khoản</span>
          <span class="ud-result-row-value">@${{info.username}}</span>
        </div>
        <div class="ud-result-row">
          <span class="ud-result-row-label">Gói đã mở</span>
          <span class="ud-result-row-value">${{info.plan_name}}</span>
        </div>
      </div>
      <div class="ud-actions">
        <a class="btn btn-primary btn-block" href="${{info.dl_url}}">${{isAndroid ? '🤖 Tải Xuống Locket Gold APK' : (info.service === 'youtube' ? '🛡️ Cài Hồ Sơ DNS Chặn Quảng Cáo' : '📲 Cài Đặt Hồ Sơ DNS Ngay')}}</a>
        ${{isYoutube ? `<a class="btn btn-cream btn-block" href="${{srYtDeep}}">🎬 Thêm Module YouTube 0 Ads & PiP (Shadowrocket)</a>` : ''}}
        ${{isSpotify ? '<a class="btn btn-cream btn-block" href="/install-guide#tab-spotify">⚡ Cài Thêm Module 5G Cho Spotify</a>' : ''}}
        <div class="ud-safari">
          <div class="ud-safari-link">
            <span class="ud-safari-url">${{fullUrl.replace(/^https?:\\/\\//, '')}}</span>
            <button type="button" class="ud-copy-btn" onclick="copyTextBtn('${{fullUrl}}', this)">Chép link</button>
          </div>
          <p class="ud-safari-steps">${{isAndroid ? 'Mở bằng Chrome trên máy Android để tải file APK.' : 'Hồ sơ DNS chỉ cài được trên iPhone/iPad bằng trình duyệt Safari.'}}</p>
        </div>
        <div class="ud-actions-secondary ud-help-row">
          <a href="/install-guide">Hướng dẫn cài đặt</a>
          <a href="/custom?u=${{encodeURIComponent(info.username)}}">Đổi 56 khung widget</a>
          <a href="/picker">Phối 4 Filter</a>
        </div>
      </div>
    </div>
  `;
}}

function openKeyModal(prefillPlanId = '', prefillCode = '') {{
  const savedUser = localStorage.getItem('locket_vip_user') || '';
  showUdShell(`
    <div class="ud-head">
      <span class="ud-kicker">Kích hoạt bằng Mã Key / Voucher</span>
      <h3 class="ud-title" id="ud-dialog-title">Nhập Mã Key Kích Hoạt</h3>
      <p class="ud-sub">Áp dụng cho cả gói Locket Gold iOS, Spotify Premium 5G, Combo Gộp và Locket Gold Android APK.</p>
    </div>
    <form onsubmit="submitRedeemKey(event)">
      <div class="ud-field" style="margin-bottom:10px">
        <input id="ud-key-user" class="ud-input" value="${{savedUser}}" placeholder="Nhập @username hoặc dán link Locket của bạn" autocapitalize="none" spellcheck="false" autofocus/>
      </div>
      <div class="ud-field">
        <input id="ud-key-code" class="ud-input" value="${{prefillCode}}" placeholder="Nhập mã Key (VD: LK-8F92A1B4)" autocapitalize="characters" spellcheck="false" style="font-family:ui-monospace,monospace;font-weight:800"/>
      </div>
      <p id="ud-key-err" class="ud-error" style="display:none"></p>
      <div class="ud-actions" style="margin-top:16px">
        <button id="ud-key-btn" type="submit" class="btn btn-primary btn-block">⚡ Kích Hoạt Mã Key Ngay</button>
      </div>
    </form>
  `);
}}

async function submitRedeemKey(ev) {{
  ev.preventDefault();
  const u = cleanUsername(document.getElementById('ud-key-user').value);
  const code = document.getElementById('ud-key-code').value.trim();
  const errEl = document.getElementById('ud-key-err');
  const btn = document.getElementById('ud-key-btn');
  if (!u || !code) {{
    errEl.textContent = 'Vui lòng nhập đầy đủ @username và mã Key.';
    errEl.style.display = 'block';
    return;
  }}
  localStorage.setItem('locket_vip_user', u);
  btn.disabled = true;
  btn.textContent = 'Đang xác thực mã Key...';
  try {{
    const r = await fetch('/api/commercial/redeem_voucher', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ username: u, code }})
    }});
    const d = await r.json();
    if (!d.ok) {{
      errEl.textContent = d.msg || 'Mã Key không hợp lệ hoặc đã được sử dụng.';
      errEl.style.display = 'block';
      btn.disabled = false;
      btn.textContent = '⚡ Kích Hoạt Mã Key Ngay';
      return;
    }}
    const c = d.customer;
    renderPaymentDone({{
      username: c.username,
      plan_name: c.plan_name,
      dl_url: d.dl_url,
      service: c.service
    }});
  }} catch (e) {{
    errEl.textContent = 'Lỗi kết nối tới máy chủ.';
    errEl.style.display = 'block';
    btn.disabled = false;
  }}
}}

function openReinstallModal(prefillUser = '') {{
  const savedUser = prefillUser || localStorage.getItem('locket_vip_user') || '';
  showUdShell(`
    <div class="ud-head">
      <span class="ud-kicker">Tra cứu &amp; Cài lại hồ sơ</span>
      <h3 class="ud-title" id="ud-dialog-title">Lấy Lại Link Cài DNS / APK</h3>
      <p class="ud-sub">Nhập @username đã đăng ký để tải lại hồ sơ iOS (.mobileconfig) hoặc file Android (.apk).</p>
    </div>
    <form onsubmit="submitReinstallLookup(event)">
      <div class="ud-field" id="ud-reinstall-field">
        <input id="ud-reinstall-user" class="ud-input" value="${{savedUser}}" placeholder="https://locket.cam/ten_cua_ban hoặc @username" autocapitalize="none" spellcheck="false" autofocus/>
      </div>
      <p id="ud-reinstall-err" class="ud-error" style="display:none"></p>
      <div id="ud-reinstall-profile"></div>
      <div class="ud-actions" id="ud-reinstall-actions">
        <button id="ud-reinstall-btn" type="submit" class="btn btn-primary btn-block">🔍 Kiểm Tra Tài Khoản</button>
      </div>
    </form>
  `);
  if (prefillUser) {{
    setTimeout(() => {{
      const f = document.querySelector('#ud-modal-body form');
      if (f) submitReinstallLookup(new Event('submit'));
    }}, 60);
  }}
}}

async function submitReinstallLookup(ev) {{
  if (ev && ev.preventDefault) ev.preventDefault();
  const inp = document.getElementById('ud-reinstall-user');
  const errEl = document.getElementById('ud-reinstall-err');
  const profEl = document.getElementById('ud-reinstall-profile');
  const actEl = document.getElementById('ud-reinstall-actions');
  const u = cleanUsername(inp ? inp.value : '');
  if (!u) {{
    errEl.textContent = 'Vui lòng nhập link hoặc @username Locket.';
    errEl.style.display = 'block';
    return;
  }}
  localStorage.setItem('locket_vip_user', u);
  errEl.style.display = 'none';
  try {{
    const r = await fetch('/api/commercial/lookup?u=' + encodeURIComponent(u));
    const d = await r.json();
    if (!d.ok) {{
      errEl.textContent = d.msg || 'Tài khoản này chưa đăng ký gói nào. Hãy chọn một gói bên dưới để bắt đầu.';
      errEl.style.display = 'block';
      return;
    }}
    const c = d.customer;
    const isAndroid = (c.service === 'android' || String(c.plan_id || '').startsWith('android'));
    document.getElementById('ud-reinstall-field').style.display = 'none';
    profEl.innerHTML = `
      <div class="ud-profile">
        <div class="ud-profile-top">
          <div class="ud-profile-who">
            <div class="ud-avatar-fallback">${{(c.username || 'U').charAt(0).toUpperCase()}}</div>
            <div style="min-width:0">
              <div class="ud-profile-name">${{c.plan_name}}</div>
              <div class="ud-profile-uid">@${{c.username}}</div>
            </div>
          </div>
          <span class="ud-pill gold">ĐANG HOẠT ĐỘNG</span>
        </div>
        <button type="button" class="ud-profile-change" onclick="openReinstallModal('')">Không phải bạn? Kiểm tra tài khoản khác</button>
        <div class="ud-profile-divider"></div>
        <p class="ud-sub">Gói <b>${{c.plan_name}}</b> &middot; Lượt tải hồ sơ: <b>${{c.dl_count}}/${{c.max_downloads}}</b> &middot; Thiết bị đã khóa: <b>${{c.bound_uids_count || 0}}/${{c.max_uids || 1}} máy</b>.</p>
      </div>
    `;
    if (d.dl_exhausted || !d.dl_url) {{
      actEl.innerHTML = `
        <div class="ud-safari warn" style="margin-top:0">
          <p class="ud-safari-title">🔒 Đã khóa bảo mật chống tải trộm (${{c.dl_count}}/${{c.max_downloads}} lượt tải)</p>
          <p class="ud-safari-steps">Hồ sơ của @${{c.username}} đã tải đủ số lượt quy định và đã khóa cứng vào thiết bị chính chủ (người lạ có biết @username cũng không thể tải trộm file cài). Nếu bạn đổi máy mới, vui lòng liên hệ Admin để cấp lại lượt tải.</p>
        </div>
        <div class="ud-actions-secondary ud-help-row" style="margin-top:12px">
          <a href="/custom?u=${{encodeURIComponent(c.username)}}">Đổi 56 khung widget</a>
          <a href="/picker">Phối 4 Filter</a>
        </div>
      `;
    }} else {{
      const fullUrl = window.location.origin + d.dl_url;
      actEl.innerHTML = `
        <a class="btn btn-primary btn-block" href="${{d.dl_url}}">${{isAndroid ? '🤖 Tải File APK Locket Gold' : '📲 Tải Hồ Sơ DNS (.mobileconfig)'}}</a>
        <div class="ud-safari">
          <div class="ud-safari-link">
            <span class="ud-safari-url">${{fullUrl.replace(/^https?:\\/\\//, '')}}</span>
            <button type="button" class="ud-copy-btn" onclick="copyTextBtn('${{fullUrl}}', this)">Chép link</button>
          </div>
          <p class="ud-safari-steps">${{isAndroid ? 'Mở bằng trình duyệt Chrome trên Android để cài APK.' : 'Mở bằng trình duyệt Safari trên iPhone để cài đặt hồ sơ DNS.'}}</p>
        </div>
        <div class="ud-actions-secondary ud-help-row">
          <a href="/custom?u=${{encodeURIComponent(c.username)}}">Đổi 56 khung widget</a>
          <a href="/picker">Phối 4 Filter</a>
          <a href="/install-guide">Hướng dẫn cài</a>
        </div>
      `;
    }}
  }} catch (e) {{
    errEl.textContent = 'Lỗi kết nối khi kiểm tra hồ sơ.';
    errEl.style.display = 'block';
  }}
}}

function toggleAssistant(forceState) {{
  const root = document.getElementById('ga-root');
  const panel = document.getElementById('ga-panel');
  const isOpen = typeof forceState === 'boolean' ? forceState : !root.classList.contains('is-open');
  if (isOpen) {{
    root.classList.add('is-open');
    panel.removeAttribute('aria-hidden');
  }} else {{
    root.classList.remove('is-open');
    panel.setAttribute('aria-hidden', 'true');
  }}
}}

function appendAssistantMsg(role, html) {{
  const log = document.getElementById('ga-log');
  const div = document.createElement('div');
  div.className = `ga-msg ${{role === 'user' ? 'is-user' : 'is-bot'}}`;
  div.innerHTML = html;
  log.appendChild(div);
  log.scrollTop = log.scrollHeight;
}}

function assistantChip(topic) {{
  if (topic === 'reinstall') {{
    appendAssistantMsg('user', '<p>Lấy lại link cài DNS / APK</p>');
    appendAssistantMsg('bot', '<p>Bấm nút dưới đây rồi nhập @username của bạn để lấy lại link tải hồ sơ iOS (.mobileconfig) hoặc Android (.apk):</p><div class="ga-actions"><button type="button" class="ga-action" onclick="openReinstallModal()">Lấy lại link cài</button></div>');
  }} else if (topic === 'android') {{
    appendAssistantMsg('user', '<p>Gói Locket Gold cho máy Android</p>');
    appendAssistantMsg('bot', '<p>Locket Gold Android dùng file APK VIP (1 đến 4 máy), mở khóa sẵn Gold + 126 Filter + Khung viền. Xem hướng dẫn cài đặt:</p><div class="ga-actions"><a class="ga-action" href="/install-guide#tab-android">Hướng dẫn cài APK Android</a></div>');
  }} else if (topic === 'spotify') {{
    appendAssistantMsg('user', '<p>Spotify Premium iOS (5G &amp; Wi-Fi)</p>');
    appendAssistantMsg('bot', '<p>Spotify Premium hỗ trợ cả 5G (qua Module Shadowrocket) lẫn Wi-Fi (qua DoH DNS). Xem hướng dẫn cài đặt:</p><div class="ga-actions"><a class="ga-action" href="/install-guide#tab-spotify">Hướng dẫn Spotify 5G</a><a class="ga-action" href="/custom">Mở Custom Studio</a></div>');
  }} else if (topic === 'key') {{
    appendAssistantMsg('user', '<p>Nhập mã Key</p>');
    appendAssistantMsg('bot', '<p>Nếu bạn đã có mã Key (VIP-...), bấm nút dưới đây để kích hoạt ngay:</p><div class="ga-actions"><button type="button" class="ga-action" onclick="openKeyModal()">Nhập mã Key</button></div>');
  }} else if (topic === 'frames') {{
    appendAssistantMsg('user', '<p>Đổi 56 Khung Widget &amp; Phối 4 Filter</p>');
    appendAssistantMsg('bot', '<p>Bạn có thể đổi 56 khung viền widget, tên 1 chữ, chữ màu gradient tại <b>/custom</b> và trộn 4 lớp filter camera tại <b>/picker</b>:</p><div class="ga-actions"><a class="ga-action" href="/custom">Đổi 56 Khung</a><a class="ga-action" href="/picker">Phối 4 Filter</a></div>');
  }}
}}

async function handleAssistantSubmit(ev) {{
  ev.preventDefault();
  const box = document.getElementById('ga-input-box');
  const txt = box.value.trim();
  if (!txt) return;
  box.value = '';
  appendAssistantMsg('user', `<p>${{txt.replace(/</g, '&lt;')}}</p>`);
  const u = cleanUsername(txt);
  const r = await fetch('/api/commercial/lookup?u=' + encodeURIComponent(u));
  const d = await r.json();
  if (d.ok && d.customer) {{
    const c = d.customer;
    appendAssistantMsg('bot', `<div class="ga-result is-ok"><strong><span class="ga-result-dot"></span>@${{c.username}} — ${{c.plan_name}}</strong><span>Đang hoạt động (${{c.dl_count}}/${{c.max_downloads}} lượt tải)</span></div><div class="ga-actions"><a class="ga-action" href="${{d.dl_url}}">Tải hồ sơ cài đặt</a><a class="ga-action" href="/custom?u=${{encodeURIComponent(c.username)}}">Đổi khung</a></div>`);
  }} else {{
    appendAssistantMsg('bot', `<p>Chưa tìm thấy gói đã kích hoạt cho <b>@${{u}}</b>. Nếu bạn đã có mã Key, hãy nhập để kích hoạt:</p><div class="ga-actions"><button type="button" class="ga-action" onclick="openKeyModal()">Nhập mã Key</button><a class="ga-action" href="/install-guide">Hướng dẫn cài đặt</a></div>`);
  }}
}}

(function checkPendingModal() {{
  if (window.location.search && window.location.search.includes('modal=')) {{
    window.history.replaceState(null, '', window.location.pathname + window.location.hash);
  }}
  const pending = sessionStorage.getItem('ud_open_modal');
  if (pending) {{
    sessionStorage.removeItem('ud_open_modal');
    if (pending === 'key') openKeyModal();
    else if (pending === 'reinstall') openReinstallModal();
  }}
}})();
</script>
</body>
</html>"""
    return html.encode("utf-8")


def render_custom_studio_page(spoof_ip: str) -> bytes:
    """
    Custom Studio (/custom & /tuy-chinh):
      - Unified UpLocket Studio Topbar & Footer
      - Left sticky live widget preview (.cs-preview) with AI-generated studio-preview.jpg + Right catalog (.cs-main)
      - 56 Widget frames, 1-Word Name & Gold Badge lock, Gradient Caption presets
    """
    html = f"""{_shared_head("Custom Studio: 56 Khung Widget, Tên 1 Chữ & Caption Màu · UpLocket Studio")}
<body>
<div class="landing-scope">
 <div class="site-index min-h-screen">
  {_render_topbar("custom")}
  <main>
   <div class="lk-sub">
    <div class="cs-page">
     <header class="about-hero cs-hero">
      <p class="kicker">Locket Gold Custom Studio</p>
      <h1>Đổi 56 Khung Widget, Tên 1 Chữ &amp; Caption Màu</h1>
      <p class="about-lead">Tùy chỉnh cá nhân hóa trực tiếp cho tài khoản Locket Gold (cả iOS DNS lẫn Android APK). Không cần mật khẩu.</p>
     </header>
     <div class="cs-layout">
      <aside aria-label="Xem trước" class="cs-preview">
       <div class="cs-preview-frame">
        <img alt="" src="/assets/img-locket/studio-preview.jpg"/>
        <img id="preview-overlay-img" alt="" class="overlay" src="/frames/frame_halloween_1794035943560.png"/>
       </div>
       <div class="cs-preview-text">
        <div id="preview-frame-name" class="cs-preview-name">halloween</div>
        <div id="preview-frame-status" class="cs-status">Xem trước</div>
       </div>
       <button id="preview-apply-btn" class="btn btn-block btn-cream" type="button" onclick="applySelectedFrame()">Nhập username để dùng</button>
       <a class="btn btn-block btn-cream" href="/picker" style="margin-top:8px">🎛️ Mở Bảng Phối 4 Filter</a>
       <div id="cs-toast-msg" class="cs-msg" style="display:none;margin-top:10px"></div>
      </aside>

      <div class="cs-main">
       <form id="cs-gate-form" class="cs-gate" onsubmit="handleVerifyUser(event)">
        <label class="cs-gate-label" for="cs-username">Link hoặc @username Locket đã kích hoạt Gold</label>
        <div class="cs-gate-row">
         <input autocapitalize="none" autocomplete="username" class="ud-input" id="cs-username" placeholder="https://locket.cam/username hoặc @username" spellcheck="false"/>
         <button class="btn btn-primary" type="submit">Mở Studio</button>
        </div>
        <p id="cs-gate-err" class="ud-error" style="display:none"></p>
        <p class="cs-gate-hint">Chưa có Gold? <a href="/">Nhập mã Key tại trang chủ</a> để kích hoạt.</p>
       </form>

       <div id="cs-account-bar" class="cs-gate cs-account" style="display:none">
        <span class="cs-account-who">
         <span class="cs-account-dot">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>
         </span>
         <span><span class="cs-account-label">Đang tùy chỉnh cho </span><b id="cs-account-user">@user</b></span>
        </span>
        <button type="button" class="cs-link" onclick="switchAccount()">Đổi tài khoản</button>
       </div>

       <div id="cs-extra-tools" style="display:none;margin-bottom:22px">
        <div class="cs-gate" style="margin-bottom:14px">
         <label class="cs-gate-label" for="single-name">✏️ Đổi Tên 1 Chữ (Vợ / Chồng / Crush) &amp; Khóa Gold Badge</label>
         <div class="cs-gate-row">
          <input class="ud-input" id="single-name" placeholder="Nhập tên 1 chữ (VD: Vợ, Chồng, Bé...)"/>
          <button class="btn btn-primary" type="button" onclick="saveSingleName()">Lưu tên 1 chữ</button>
         </div>
         <p class="cs-gate-hint">Mẹo nhanh trong app Locket: ô Tên gõ <b>Vợ</b>, ô Họ gõ dấu chấm <b>.</b> &rarr; Server tự xóa dấu chấm thành tên 1 chữ.</p>
        </div>

        <div class="cs-gate" style="margin-bottom:14px">
         <label class="cs-gate-label" for="member-since-date">🏅 Huy Hiệu Locket Gold &amp; Ngày Tham Gia (Mặc định khóa cố định theo Ngày Kích Hoạt)</label>
         <div class="cs-gate-row">
          <input type="date" class="ud-input" id="member-since-date" value="2026-11-28"/>
          <button class="btn btn-primary" type="button" onclick="saveMemberSince()">Đổi Ngày Tham Gia</button>
         </div>
         <div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:8px">
          <button type="button" class="st-pill-btn" style="padding:5px 11px;font-size:12px" onclick="setQuickMemberDate('reset')">🔄 Về Ngày Kích Hoạt Gốc</button>
          <button type="button" class="st-pill-btn" style="padding:5px 11px;font-size:12px" onclick="setQuickMemberDate('2026-11-20')">💛 20 thg 11, 2026 (SINCE 2026)</button>
          <button type="button" class="st-pill-btn" style="padding:5px 11px;font-size:12px" onclick="setQuickMemberDate('2024-01-01')">👑 1 thg 1, 2024 (SINCE 2024)</button>
          <button type="button" class="st-pill-btn" style="padding:5px 11px;font-size:12px" onclick="setQuickMemberDate('2022-01-01')">🔥 Kỳ Cựu (SINCE 2022)</button>
          <button type="button" class="st-pill-btn" style="padding:5px 11px;font-size:12px" onclick="setQuickMemberDate('2005-01-09')">⚡ Huyền Thoại (SINCE 2005)</button>
         </div>
         <p class="cs-gate-hint">Mặc định hệ thống tự khóa cứng <b>1 lần duy nhất</b> vào đúng ngày bạn kích hoạt gói (mở app những ngày sau không bao giờ bị nhảy ngày). Nếu muốn đổi sang ngày kỷ niệm khác thì chọn tại đây.</p>
        </div>

        <div class="cs-gate">
         <label class="cs-gate-label">💖 Chọn Kiểu Màu Caption Tự Động Khi Gõ Chữ Trong Locket</label>
         <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:8px;margin:10px 0">
          <button type="button" class="cap-preset-btn" onclick="selectCaptionTheme('auto_emoji','auto','🩷','#FF758C','#FF7EB3')" style="background:linear-gradient(135deg,#FF758C,#A18CD1,#4FACFE);color:#fff;border:2px solid #241a07;border-radius:14px;padding:10px 12px;font:inherit;font-size:13px;font-weight:800;cursor:pointer;text-align:left">🌈 Tự Đổi Theo Icon</button>
          <button type="button" class="cap-preset-btn" onclick="selectCaptionTheme('random_pastel','random','✨','#A18CD1','#FBC2EB')" style="background:linear-gradient(135deg,#f6d365,#fda085);color:#241a07;border:2px solid transparent;border-radius:14px;padding:10px 12px;font:inherit;font-size:13px;font-weight:800;cursor:pointer;text-align:left">🎲 Pastel Ngẫu Nhiên</button>
          <button type="button" class="cap-preset-btn" onclick="selectCaptionTheme('fixed','pink','🩷','#FF758C','#FF7EB3')" style="background:linear-gradient(135deg,#FF758C,#FF7EB3);color:#fff;border:2px solid transparent;border-radius:14px;padding:10px 12px;font:inherit;font-size:13px;font-weight:800;cursor:pointer;text-align:left">🩷 Hồng Đào Kẹo Ngọt</button>
          <button type="button" class="cap-preset-btn" onclick="selectCaptionTheme('fixed','gold','👑','#F59E0B','#D97706')" style="background:linear-gradient(135deg,#F59E0B,#D97706);color:#241a07;border:2px solid transparent;border-radius:14px;padding:10px 12px;font:inherit;font-size:13px;font-weight:800;cursor:pointer;text-align:left">👑 Vàng Gold Luxury</button>
          <button type="button" class="cap-preset-btn" onclick="selectCaptionTheme('fixed','blue','❄️','#4FACFE','#00F2FE')" style="background:linear-gradient(135deg,#4FACFE,#00F2FE);color:#241a07;border:2px solid transparent;border-radius:14px;padding:10px 12px;font:inherit;font-size:13px;font-weight:800;cursor:pointer;text-align:left">❄️ Xanh Băng Mát Lạnh</button>
          <button type="button" class="cap-preset-btn" onclick="selectCaptionTheme('fixed','green','🍵','#11998E','#38EF7D')" style="background:linear-gradient(135deg,#11998E,#38EF7D);color:#241a07;border:2px solid transparent;border-radius:14px;padding:10px 12px;font:inherit;font-size:13px;font-weight:800;cursor:pointer;text-align:left">🍵 Xanh Matcha</button>
         </div>
         <div class="cs-gate-row" style="margin-top:8px">
          <input class="ud-input" id="cap-text" placeholder="Hoặc tạo thẻ chữ màu đưa sẵn vào thanh vuốt (VD: Đi trà sữa)"/>
          <input class="ud-input" id="cap-emoji" value="🩷✨" style="max-width:95px"/>
          <input type="color" id="cap-c1" value="#FF758C" style="width:44px;height:44px;border:none;background:none;cursor:pointer"/>
          <input type="color" id="cap-c2" value="#FF7EB3" style="width:44px;height:44px;border:none;background:none;cursor:pointer"/>
          <button class="btn btn-cream" type="button" onclick="addCustomCaption()">+ Bơm Caption</button>
         </div>
         <div id="caps-list" style="display:flex;flex-wrap:wrap;gap:6px;margin-top:10px"></div>
        </div>
       </div>

       <div aria-labelledby="cs-catalog-title" class="cs-catalog" role="region">
        <div class="cs-catalog-head">
         <h2 id="cs-catalog-title">Chọn khung viền Widget</h2>
         <span id="cs-frame-count" class="cs-count">56 khung</span>
        </div>
        <div aria-label="Nhóm khung" class="cs-tabs" role="tablist" id="cs-cat-tabs">
         <button type="button" class="cs-tab on" onclick="filterFrames('all', this)">Tất cả<span id="cnt-all">56</span></button>
         <button type="button" class="cs-tab" onclick="filterFrames('luxury', this)">Sang trọng<span id="cnt-luxury">0</span></button>
         <button type="button" class="cs-tab" onclick="filterFrames('holiday', this)">Lễ hội<span id="cnt-holiday">0</span></button>
         <button type="button" class="cs-tab" onclick="filterFrames('cute', this)">Dễ thương<span id="cnt-cute">0</span></button>
         <button type="button" class="cs-tab" onclick="filterFrames('cyber', this)">Cyber<span id="cnt-cyber">0</span></button>
        </div>
        <div id="cs-frames-grid" class="cs-grid"></div>
       </div>
      </div>
     </div>

     <div class="cs-dock">
      <div class="cs-dock-thumb">
       <img alt="" src="/assets/img-locket/studio-preview.jpg"/>
       <img id="dock-overlay-img" alt="" class="overlay" src="/frames/frame_halloween_1794035943560.png"/>
      </div>
      <div class="cs-dock-text">
       <span id="dock-frame-name" class="cs-card-name">Chọn một khung</span>
       <span id="dock-frame-sub" class="cs-dock-sub">Chưa nhập username</span>
      </div>
      <button id="dock-apply-btn" type="button" class="btn btn-cream" onclick="applySelectedFrame()">Nhập username</button>
     </div>
    </div>
   </div>
  </main>
  {_render_footer()}
 </div>
</div>

<script>
let currentUser = '';
let allFrames = [];
let activeFrameId = '';
let selectedFrame = null;
let currentFrameCat = 'all';

function cleanUser(val) {{
  let t = (val || '').trim();
  if (t.includes('locket.cam/')) {{
    const p = t.split('locket.cam/');
    t = p[p.length - 1].split('?')[0].split('#')[0];
  }}
  return t.replace(/^@+/, '').trim();
}}

function classifyFrame(f) {{
  const s = ((f.name || '') + ' ' + (f.badge || '') + ' ' + (f.id || '')).toLowerCase();
  if (/gold|vip|luxury|crown|vàng|kim cương/.test(s)) return 'luxury';
  if (/halloween|noel|christmas|tết|lễ|thu|phục sinh|balloons/.test(s)) return 'holiday';
  if (/cyber|galaxy|ngân hà|neon|matrix|game|pixel/.test(s)) return 'cyber';
  return 'cute';
}}

function showMsg(txt, isErr = false) {{
  const el = document.getElementById('cs-toast-msg');
  el.textContent = txt;
  el.className = isErr ? 'cs-msg error' : 'cs-msg';
  el.style.display = 'block';
  setTimeout(() => {{ el.style.display = 'none'; }}, 3500);
}}

async function handleVerifyUser(ev) {{
  if (ev) ev.preventDefault();
  const u = cleanUser(document.getElementById('cs-username').value);
  const errEl = document.getElementById('cs-gate-err');
  if (!u) {{
    errEl.textContent = 'Vui lòng nhập link hoặc @username Locket của bạn.';
    errEl.style.display = 'block';
    return;
  }}
  errEl.style.display = 'none';
  currentUser = u;
  localStorage.setItem('locket_vip_user', u);
  await loadStudioState();
}}

function switchAccount() {{
  currentUser = '';
  document.getElementById('cs-gate-form').style.display = 'block';
  document.getElementById('cs-account-bar').style.display = 'none';
  document.getElementById('cs-extra-tools').style.display = 'none';
  updatePreviewUI();
}}

async function loadStudioState() {{
  const q = currentUser ? '?u=' + encodeURIComponent(currentUser) : '';
  const r = await fetch('/api/mod/state' + q);
  const d = await r.json();
  allFrames = (d.frames || []).map(f => ({{ ...f, cat: classifyFrame(f) }}));
  activeFrameId = d.activeFrameId || (d.activeFrame && d.activeFrame.uid) || '';
  if (!selectedFrame && allFrames.length) {{
    selectedFrame = allFrames.find(f => f.id === activeFrameId) || allFrames[0];
  }}

  const counts = {{ all: allFrames.length, luxury: 0, holiday: 0, cute: 0, cyber: 0 }};
  allFrames.forEach(f => {{ counts[f.cat] = (counts[f.cat] || 0) + 1; }});
  document.getElementById('cs-frame-count').textContent = allFrames.length + ' khung';
  Object.keys(counts).forEach(k => {{
    const el = document.getElementById('cnt-' + k);
    if (el) el.textContent = counts[k];
  }});

  if (currentUser) {{
    if (!d.authorized) {{
      const errEl = document.getElementById('cs-gate-err');
      errEl.textContent = d.authMsg || 'Tài khoản này chưa kích hoạt Locket Gold. Vui lòng nhập mã Key tại trang chủ để kích hoạt!';
      errEl.style.display = 'block';
      currentUser = '';
    }} else {{
      document.getElementById('cs-gate-form').style.display = 'none';
      document.getElementById('cs-account-bar').style.display = 'flex';
      document.getElementById('cs-account-user').textContent = '@' + currentUser;
      document.getElementById('cs-extra-tools').style.display = 'block';
      if (d.customer && (d.customer.member_since || d.customer.activated_date_iso)) {{
        const msEl = document.getElementById('member-since-date');
        if (msEl) msEl.value = String(d.customer.member_since || d.customer.activated_date_iso).slice(0, 10);
      }}
    }}
  }}

  if (d.customCaptions) {{
    document.getElementById('caps-list').innerHTML = d.customCaptions.map(c => {{
      const bg = (c.background && c.background.colors) || ['#FFB000', '#F59E0B'];
      const em = (c.icon && c.icon.data) || '';
      return `<span style="background:linear-gradient(135deg,${{bg[0]}},${{bg[1] || bg[0]}});color:${{c.text_color || '#fff'}};padding:6px 12px;border-radius:999px;font-size:12.5px;font-weight:800">${{em}} ${{c.text}}</span>`;
    }}).join('');
  }}

  renderFramesGrid();
  updatePreviewUI();
}}

function filterFrames(cat, btn) {{
  currentFrameCat = cat;
  document.querySelectorAll('#cs-cat-tabs .cs-tab').forEach(b => b.classList.remove('on'));
  if (btn) btn.classList.add('on');
  renderFramesGrid();
}}

function selectFrameCard(id) {{
  const f = allFrames.find(x => x.id === id);
  if (!f) return;
  selectedFrame = f;
  renderFramesGrid();
  updatePreviewUI();
}}

function updatePreviewUI() {{
  if (!selectedFrame) return;
  const isAct = (selectedFrame.id === activeFrameId);
  document.getElementById('preview-overlay-img').src = (selectedFrame.web_url || selectedFrame.url);
  document.getElementById('dock-overlay-img').src = (selectedFrame.web_url || selectedFrame.url);
  document.getElementById('preview-frame-name').textContent = selectedFrame.name;
  document.getElementById('dock-frame-name').textContent = selectedFrame.name;
  document.getElementById('preview-frame-status').textContent = isAct ? '✓ Đang dùng trên Widget' : 'Xem trước';
  document.getElementById('dock-frame-sub').textContent = isAct ? 'Đang dùng' : (currentUser ? '@' + currentUser : 'Chưa nhập username');

  const btn1 = document.getElementById('preview-apply-btn');
  const btn2 = document.getElementById('dock-apply-btn');
  if (!currentUser) {{
    btn1.className = 'btn btn-block btn-cream';
    btn1.textContent = 'Nhập username để dùng';
    btn2.className = 'btn btn-cream';
    btn2.textContent = 'Nhập username';
  }} else if (isAct) {{
    btn1.className = 'btn btn-block btn-cream';
    btn1.textContent = '✓ Đang dùng khung này';
    btn2.className = 'btn btn-cream';
    btn2.textContent = 'Đang dùng';
  }} else {{
    btn1.className = 'btn btn-block btn-primary';
    btn1.textContent = 'Gắn khung này lên Widget';
    btn2.className = 'btn btn-primary';
    btn2.textContent = 'Dùng khung';
  }}
}}

function renderFramesGrid() {{
  const list = currentFrameCat === 'all' ? allFrames : allFrames.filter(f => f.cat === currentFrameCat);
  const grid = document.getElementById('cs-frames-grid');
  grid.innerHTML = list.map(f => {{
    const isSel = selectedFrame && selectedFrame.id === f.id;
    const isAct = f.id === activeFrameId;
    return `
      <button type="button" aria-pressed="${{isSel ? 'true' : 'false'}}" class="cs-card ${{isSel ? 'sel' : ''}}" onclick="selectFrameCard('${{f.id}}')">
        <div class="cs-card-thumb">
          <img alt="" src="/assets/img-locket/studio-preview.jpg" loading="lazy"/>
          <img alt="" class="overlay" src="${{f.url}}" loading="lazy"/>
        </div>
        ${{isAct ? '<span class="cs-card-flag">✓ Đang dùng</span>' : ''}}
        <span class="cs-card-info">
          <span class="cs-card-name">${{f.name}}</span>
          ${{f.badge ? `<span class="cs-card-badge">${{f.badge}}</span>` : ''}}
        </span>
      </button>`;
  }}).join('');
}}

async function applySelectedFrame() {{
  if (!currentUser) {{
    document.getElementById('cs-username').focus();
    showMsg('Vui lòng nhập @username Locket đã kích hoạt Gold ở ô phía trên.', true);
    return;
  }}
  if (!selectedFrame) return;
  const r = await fetch('/api/mod/frame', {{
    method: 'POST',
    headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ id: selectedFrame.id, username: currentUser }})
  }});
  const d = await r.json();
  if (d.ok) {{
    activeFrameId = selectedFrame.id;
    showMsg('✓ Đã gắn khung "' + selectedFrame.name + '" cho @' + currentUser + '!');
    renderFramesGrid();
    updatePreviewUI();
  }} else {{
    showMsg(d.msg || 'Không thể gắn khung.', true);
  }}
}}

async function saveSingleName() {{
  const name = document.getElementById('single-name').value.trim();
  if (!name) return showMsg('Nhập tên 1 chữ bạn muốn đổi!', true);
  const r = await fetch('/api/mod/name', {{
    method: 'POST',
    headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ name, username: currentUser }})
  }});
  const d = await r.json();
  if (d.ok) showMsg('✓ ' + d.msg);
}}

function setQuickMemberDate(dt) {{
  const el = document.getElementById('member-since-date');
  if (dt === 'reset') {{
    saveMemberSince('reset');
    return;
  }}
  if (el) el.value = dt;
  saveMemberSince(dt);
}}

async function saveMemberSince(overrideDate) {{
  const el = document.getElementById('member-since-date');
  const dt = overrideDate || (el ? el.value : '').trim();
  const r = await fetch('/api/mod/member_since', {{
    method: 'POST',
    headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ date: dt, username: currentUser }})
  }});
  const d = await r.json();
  if (d.ok) {{
    if (d.date && el) el.value = d.date;
    showMsg('✓ ' + d.msg);
  }} else {{
    showMsg(d.msg || 'Lỗi lưu ngày gia nhập.', true);
  }}
}}

async function selectCaptionTheme(mode, preset, emoji, c1, c2) {{
  const r = await fetch('/api/mod/inapp_caption', {{
    method: 'POST',
    headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ enabled: true, mode, preset, emoji, c1, c2, tc: '#FFFFFF', username: currentUser }})
  }});
  const d = await r.json();
  if (d.ok) showMsg('✓ ' + d.msg);
}}

async function addCustomCaption() {{
  const text = document.getElementById('cap-text').value.trim();
  const emoji = document.getElementById('cap-emoji').value.trim();
  const c1 = document.getElementById('cap-c1').value;
  const c2 = document.getElementById('cap-c2').value;
  if (!text) return showMsg('Nhập nội dung caption!', true);
  const r = await fetch('/api/mod/caption', {{
    method: 'POST',
    headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ text, emoji, c1, c2, tc: '#FFFFFF', username: currentUser }})
  }});
  const d = await r.json();
  if (d.ok) {{
    document.getElementById('cap-text').value = '';
    showMsg('✓ Đã bơm thẻ Caption vào thanh vuốt Locket!');
    loadStudioState();
  }}
}}

(function init() {{
  const qUser = new URLSearchParams(window.location.search).get('u') || localStorage.getItem('locket_vip_user') || '';
  if (qUser) {{
    document.getElementById('cs-username').value = qUser;
    currentUser = cleanUser(qUser);
  }}
  loadStudioState();
}})();
</script>
</body>
</html>"""
    return html.encode("utf-8")


def render_picker_page(host_display: str = "192.168.1.123.nip.io") -> bytes:
    """
    1–4 Filter Combo Mixer (/picker) synchronized with UpLocket Studio design system.
    """
    html = f"""{_shared_head("Nút Nổi Phối 1–4 Lớp Filter Camera (126 Filter) · UpLocket Studio")}
<body>
<div class="landing-scope">
 <div class="site-index min-h-screen">
  {_render_topbar("picker")}
  <main>
   <div class="lk-sub">
    <div class="cs-page">
     <header class="about-hero cs-hero">
      <p class="kicker">Nút Nổi Locket Mix</p>
      <h1>Phối 2 / 3 / 4 Lớp Filter Camera</h1>
      <p class="about-lead">Gộp Màu Da + Tuyết Rơi / Sao Băng / Mưa Tim + Ống Kính Dazz Cam + Khung Viền vào ô chụp đầu tiên <b>✨ Combo Tự Phối</b> trong Locket.</p>
     </header>

     <!-- STICKY TOP COMBO CONTROL DECK: Compact Active Slots + Apply Button -->
     <div class="pk-sticky-deck">
      <div class="pk-top-row">
       <div style="display:flex;align-items:center;flex-wrap:wrap;gap:8px;min-width:0">
        <span style="font-size:12.5px;font-weight:900;color:#92400E;background:#FEF3C7;padding:4px 10px;border-radius:999px;white-space:nowrap" id="dock-combo-title">Đã chọn 0/2 lớp</span>
        <div class="cs-tabs" id="mode-bar" style="margin:0"></div>
       </div>
       <div style="display:flex;align-items:center;flex-wrap:wrap;gap:6px">
        <span id="picker-toast" style="color:#15803D;font-size:12.5px;font-weight:900"></span>
        <button type="button" class="st-pill-btn" onclick="clearPicked()" style="padding:7px 11px;font-size:12.2px;color:#DC2626;border-color:#FECACA;background:#FEF2F2">🗑️ Xóa</button>
        <button id="apply-btn" type="button" class="st-pill-btn primary" onclick="applyCombo()" style="padding:8px 14px;font-size:13px">✨ Áp dụng vào Locket</button>
       </div>
      </div>
      <div id="slots-bar" class="pk-slots-grid"></div>
     </div>

     <!-- Category Tabs + Instant Search Bar -->
     <div class="pk-filter-bar">
      <div class="cs-tabs" id="cat-tabs" style="margin:0">
       <button type="button" class="cs-tab on" onclick="setCat('all', this)">🔥 Tất cả 126 Filter</button>
       <button type="button" class="cs-tab" onclick="setCat('color_grade', this)">🌸 Màu Da &amp; Film</button>
       <button type="button" class="cs-tab" onclick="setCat('particle', this)">❄️ Tuyết / Sao / Tim</button>
       <button type="button" class="cs-tab" onclick="setCat('lens_bloom', this)">📷 Ống Kính &amp; Glow</button>
       <button type="button" class="cs-tab" onclick="setCat('frame_overlay', this)">🖼️ Khung Viền</button>
      </div>
      <div style="display:flex;align-items:center;gap:8px;flex:1;min-width:220px;justify-content:flex-end">
       <input id="q-search" class="ud-input" style="max-width:300px;margin:0;padding:8px 13px;font-size:13.5px" placeholder="🔍 Tìm filter (tuyết, hồng đào, dazz...)" oninput="renderGrid()"/>
       <a class="st-pill-btn" href="/dl/locket_mix_app.mobileconfig" style="padding:8px 11px;font-size:12px;flex-shrink:0">📲 + Nút Nổi</a>
      </div>
     </div>

     <div class="cs-catalog">
      <div id="filter-grid" class="cs-grid"></div>
     </div>
    </div>
   </div>
  </main>
  {_render_footer()}
 </div>
</div>

<script>
let catalog = {{ color_grade: [], particle: [], lens_bloom: [], frame_overlay: [] }};
let nameMap = {{}};
let curMode = 2;
let curCat = 'all';
let picked = [];

function setMode(m) {{
  curMode = m;
  if (picked.length > curMode) picked = picked.slice(0, curMode);
  renderModeBar();
  renderSlots();
  renderGrid();
}}

function renderModeBar() {{
  const labels = [
    [1, '1 Bộ Lọc Đơn'],
    [2, 'Phối 2 Lớp'],
    [3, 'Phối 3 Lớp'],
    [4, 'Phối 4 Lớp VIP']
  ];
  document.getElementById('mode-bar').innerHTML = labels.map(([m, txt]) =>
    `<button type="button" class="cs-tab ${{curMode === m ? 'on' : ''}}" onclick="setMode(${{m}})">${{txt}}</button>`
  ).join('');
}}

function findFilterMeta(fid) {{
  const catNames = {{ color_grade: '🌸 Màu Da & Film', particle: '❄️ Tuyết / Sao / Tim', lens_bloom: '📷 Ống Kính & Glow', frame_overlay: '🖼️ Khung Viền' }};
  for (const c of ['color_grade', 'particle', 'lens_bloom', 'frame_overlay']) {{
    for (const item of (catalog[c] || [])) {{
      if (item[0] === fid) {{
        return {{ name: item[1] || fid, icon: item[2] || '', cat: catNames[c] || c }};
      }}
    }}
  }}
  return {{ name: nameMap[fid] || fid, icon: '', cat: '✨ Hiệu ứng' }};
}}

function renderSlots() {{
  const slotHints = ['Màu Da / Film', 'Tuyết / Sao / Tim', 'Ống Kính / Glow', 'Khung Viền'];
  let html = '';
  for (let i = 0; i < curMode; i++) {{
    const fid = picked[i];
    if (fid) {{
      const meta = findFilterMeta(fid);
      html += `
        <div class="pk-slot-card" onclick="removeAt(${{i}})" title="Bấm để bỏ lớp này" style="background:#FFF8E1;border:2px solid #FFB000;border-radius:14px;padding:8px 11px;cursor:pointer;display:flex;align-items:center;justify-content:space-between;gap:8px;box-shadow:0 4px 12px rgba(255,176,0,0.14)">
          <div style="min-width:0;flex:1">
            <div style="display:flex;align-items:center;gap:5px;margin-bottom:2px">
              <span style="background:#FFB000;color:#1F1400;font-size:10px;font-weight:900;padding:1px 6px;border-radius:99px;flex-shrink:0">LỚP #${{i + 1}}</span>
              <span style="font-size:10.5px;font-weight:800;color:#92400E;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${{meta.cat}}</span>
            </div>
            <div style="font-size:13px;font-weight:900;color:#1C160B;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${{meta.name}}</div>
          </div>
          <span style="width:22px;height:22px;border-radius:99px;background:#FEE2E2;color:#DC2626;display:grid;place-items:center;font-weight:900;font-size:14px;flex-shrink:0">&times;</span>
        </div>`;
    }} else {{
      html += `
        <div class="pk-slot-card" style="background:#FFFFFF;border:1.5px dashed #D8C9AA;border-radius:14px;padding:8px 11px;display:flex;align-items:center;justify-content:space-between;gap:8px;opacity:0.88">
          <div style="min-width:0">
            <div style="display:flex;align-items:center;gap:5px;margin-bottom:2px">
              <span style="background:#F3ECE0;color:#847763;font-size:10px;font-weight:900;padding:1px 6px;border-radius:99px;flex-shrink:0">LỚP #${{i + 1}}</span>
              <span style="font-size:10.5px;font-weight:700;color:#847763;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${{slotHints[i] || 'Tự chọn'}}</span>
            </div>
            <div style="font-size:12.2px;font-weight:800;color:#847763;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">Chạm filter bên dưới</div>
          </div>
        </div>`;
    }}
  }}
  document.getElementById('slots-bar').innerHTML = html;
  const titleEl = document.getElementById('dock-combo-title');
  if (titleEl) titleEl.textContent = `Đã chọn ${{picked.length}}/${{curMode}} lớp filter`;
}}

function setCat(c, btn) {{
  curCat = c;
  document.querySelectorAll('#cat-tabs .cs-tab').forEach(b => b.classList.remove('on'));
  if (btn) btn.classList.add('on');
  renderGrid();
}}

function getItems() {{
  const q = (document.getElementById('q-search').value || '').trim().toLowerCase();
  const cats = curCat === 'all' ? ['color_grade', 'particle', 'lens_bloom', 'frame_overlay'] : [curCat];
  const catNames = {{ color_grade: 'Màu Da & Film', particle: 'Tuyết / Sao / Tim', lens_bloom: 'Ống Kính', frame_overlay: 'Khung Viền' }};
  let out = [];
  cats.forEach(c => {{
    (catalog[c] || []).forEach(item => {{
      const nm = item[1] || item[0];
      const ico = item[2] || '';
      if (!q || nm.toLowerCase().includes(q) || item[0].toLowerCase().includes(q)) {{
        out.push({{ id: item[0], name: nm, icon: ico, cat: catNames[c] || c, isFrame: c === 'frame_overlay' }});
      }}
    }});
  }});
  return out;
}}

function togglePick(id) {{
  const idx = picked.indexOf(id);
  if (idx !== -1) {{
    picked.splice(idx, 1);
  }} else {{
    if (curMode === 1) picked = [id];
    else if (picked.length < curMode) picked.push(id);
    else picked[curMode - 1] = id;
  }}
  renderSlots();
  renderGrid();
}}

function removeAt(i) {{
  picked.splice(i, 1);
  renderSlots();
  renderGrid();
}}

function clearPicked() {{
  picked = [];
  renderSlots();
  renderGrid();
}}

function renderGrid() {{
  const items = getItems();
  document.getElementById('filter-grid').innerHTML = items.map(it => {{
    const idx = picked.indexOf(it.id);
    const isSel = idx !== -1;
    const thumbHtml = it.isFrame && it.icon
      ? `<div class="cs-card-thumb" style="margin-bottom:8px"><img alt="" src="/assets/img-locket/studio-preview.jpg" loading="lazy"/><img alt="" class="overlay" src="${{it.icon}}" loading="lazy"/></div>`
      : (it.icon ? `<div style="width:44px;height:44px;border-radius:12px;background:var(--acc-tint);display:grid;place-items:center;margin-bottom:8px"><img src="${{it.icon}}" alt="" style="width:26px;height:26px;object-fit:contain" loading="lazy"/></div>` : '');
    return `
      <button type="button" class="cs-card ${{isSel ? 'sel' : ''}}" onclick="togglePick('${{it.id}}')" style="padding:12px;text-align:left">
        ${{thumbHtml}}
        ${{isSel ? `<span class="cs-card-flag">Lớp #${{idx + 1}}</span>` : ''}}
        <span class="cs-card-info" style="padding:0">
          <span class="cs-card-name" style="font-size:14px">${{it.name}}</span>
          <span class="cs-card-badge">${{it.cat}}</span>
        </span>
      </button>`;
  }}).join('');
}}

async function applyCombo() {{
  if (!picked.length) return alert('Hãy chọn ít nhất 1 filter!');
  const btn = document.getElementById('apply-btn');
  btn.disabled = true;
  btn.textContent = 'Đang lưu...';
  const r = await fetch('/api/combo/apply', {{
    method: 'POST',
    headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ mode: curMode, filters: picked }})
  }});
  const d = await r.json();
  btn.disabled = false;
  btn.textContent = 'Áp dụng vào Locket';
  if (d.ok) {{
    const t = document.getElementById('picker-toast');
    t.textContent = '✓ Đã áp dụng vào ô chụp ✨ Combo Tự Phối!';
    setTimeout(() => {{ t.textContent = ''; }}, 4000);
  }}
}}

async function initPicker() {{
  const r = await fetch('/api/combo/state');
  const d = await r.json();
  catalog = d.catalog || catalog;
  nameMap = d.name_map || {{}};
  const st = d.combo || {{ mode: 2, filters: [] }};
  curMode = st.mode || 2;
  picked = (st.filters || []).slice(0, curMode);
  renderModeBar();
  renderSlots();
  renderGrid();
}}
initPicker();
</script>
</body>
</html>"""
    return html.encode("utf-8")


def render_test_page(host_hdr: str, spoof_ip: str) -> bytes:
    """
    Multi-Platform Install Guide (/install-guide & /test) covering all 3 services of our project:
      - Tab 1: Locket Gold iOS (DoH DNS .mobileconfig)
      - Tab 2: Spotify Premium iOS (5G Shadowrocket Module & Wi-Fi DoH)
      - Tab 3: Locket Gold Android (File APK VIP)
    """
    clean_h = (host_hdr or "").split(":")[0].strip() or f"{spoof_ip}.nip.io"
    proto_t = "https" if any(k in clean_h.lower() for k in ("trycloudflare.com", "nip.io", "sslip.io", "lhr.life", "uplocket")) else "http"
    base_mod = f"{proto_t}://{clean_h}" if proto_t == "https" else f"http://{host_hdr}"
    mod_url = f"{base_mod}/spotify.sgmodule"
    sr_deep = "shadowrocket://install?module=" + urllib.parse.quote(mod_url, safe="")
    yt_mod_url = f"{base_mod}/youtube.sgmodule"
    sr_yt_deep = "shadowrocket://install?module=" + urllib.parse.quote(yt_mod_url, safe="")
    aio_mod_url = f"{base_mod}/AllInOneVIP.sgmodule"
    sr_aio_deep = "shadowrocket://install?module=" + urllib.parse.quote(aio_mod_url, safe="")

    html = f"""{_shared_head("Hướng Dẫn Cài Đặt Locket iOS, Spotify 5G, YouTube 0 Ads & Android APK · UpLocket Studio")}
<body>
<div class="landing-scope">
 <div class="site-index min-h-screen">
  {_render_topbar("guide")}
  <main>
   <article class="lk-guide">
    <p class="kicker">Hướng Dẫn Cài Đặt Chi Tiết</p>
    <h1>Chọn Thiết Bị &amp; Dịch Vụ Cần Cài Đặt</h1>
    <p class="lead">Hệ thống hỗ trợ đầy đủ 4 dịch vụ: Locket Gold iOS (DNS Safari), Spotify Premium iOS (5G &amp; Wi-Fi), YouTube 0 Quảng Cáo (Phát nền &amp; PiP) và Locket Gold Android (File APK).</p>

    <div class="cs-tabs" style="margin:22px 0 28px">
      <button type="button" class="cs-tab on" onclick="switchGuideTab('ios', this)">👑 1. Locket Gold iOS (DNS)</button>
      <button type="button" class="cs-tab" onclick="switchGuideTab('spotify', this)">🎧 2. Spotify &amp; YouTube 0 Ads (5G/Wi-Fi)</button>
      <button type="button" class="cs-tab" onclick="switchGuideTab('android', this)">🤖 3. Locket Gold Android (APK)</button>
    </div>

    <!-- TAB 1: LOCKET GOLD iOS -->
    <div id="guide-panel-ios">
      <ul aria-label="Tóm tắt" class="lk-facts">
       <li>4 bước trên iPhone</li>
       <li>Bắt buộc dùng Safari</li>
       <li>Không cần Jailbreak</li>
      </ul>
      <aside class="lk-callout">
       <b>Trước khi bắt đầu (iOS)</b>
       <p>Đảm bảo bạn đã kích hoạt gói Locket Gold cho đúng @username và mở link tải hồ sơ bằng trình duyệt <b>Safari</b>.</p>
      </aside>
      <ol class="lk-steps">
       <li class="lk-step">
        <b class="n">1</b>
        <div>
         <h2>Tải hồ sơ cấu hình bằng Safari</h2>
         <p>Sau khi nhập mã Key, bấm <b>“Cài đặt hồ sơ DNS ngay”</b>. Khi iPhone hỏi cho phép tải hồ sơ cấu hình, bấm <b>Cho phép</b>.</p>
        </div>
       </li>
       <li class="lk-step">
        <b class="n">2</b>
        <div>
         <h2>Cài đặt hồ sơ trong Cài đặt iPhone</h2>
         <p class="lk-path">
          <span><kbd>Cài đặt</kbd></span>
          <span><i>›</i><kbd>Đã tải hồ sơ</kbd></span>
          <span><i>›</i><kbd>Cài đặt</kbd></span>
         </p>
         <p>Mở app Cài đặt, chọn <b>Đã tải hồ sơ</b> ngay dưới tên Apple ID &rarr; bấm <b>Cài đặt</b> ở góc trên bên phải và nhập mật khẩu mở khóa máy.</p>
        </div>
       </li>
       <li class="lk-step">
        <b class="n">3</b>
        <div>
         <h2>Bật tin cậy chứng chỉ Root CA</h2>
         <p class="lk-path">
          <span><kbd>Cài đặt</kbd></span>
          <span><i>›</i><kbd>Cài đặt chung</kbd></span>
          <span><i>›</i><kbd>Giới thiệu</kbd></span>
          <span><i>›</i><kbd>Cài đặt tin cậy chứng nhận</kbd></span>
         </p>
         <p>Kéo xuống cuối mục Giới thiệu &rarr; chọn <b>Cài đặt tin cậy chứng nhận</b> &rarr; bật công tắc xanh cho chứng chỉ <b>Personal Locket Root CA</b>.</p>
        </div>
       </li>
       <li class="lk-step">
        <b class="n">4</b>
        <div>
         <h2>Mở lại Locket &amp; Tùy chỉnh Khung / 4 Filter</h2>
         <p>Vuốt đóng hẳn app Locket rồi mở lại để lên Gold. Sau đó vào <a href="/custom" style="text-decoration:underline;font-weight:800">/custom</a> để đổi 56 khung widget &amp; tên 1 chữ, hoặc <a href="/picker" style="text-decoration:underline;font-weight:800">/picker</a> để phối 4 lớp filter.</p>
        </div>
       </li>
      </ol>
    </div>

    <!-- TAB 2: SPOTIFY PREMIUM 5G & WI-FI -->
    <div id="guide-panel-spotify" style="display:none">
      <ul aria-label="Tóm tắt Spotify" class="lk-facts">
       <li>Hỗ trợ cả 5G &amp; Wi-Fi</li>
       <li>Không cần đổi tài khoản</li>
       <li>Very High 320kbps</li>
      </ul>
      <aside class="lk-callout">
       <b>Hai cách dùng Spotify Premium trên iPhone</b>
       <p>Nếu chỉ dùng Wi-Fi hoặc DNS: cài hồ sơ <code>.mobileconfig</code>. Nếu muốn dùng trên cả mạng di động <b>5G/4G</b>: bấm nút thêm Module vào <b>Shadowrocket</b> bên dưới.</p>
      </aside>
      <ol class="lk-steps">
       <li class="lk-step">
        <b class="n">1</b>
        <div>
         <h2>Thêm Module Spotify Premium &amp; YouTube 0 Quảng Cáo vào Shadowrocket (1 Chạm)</h2>
         <p>Bấm các nút bên dưới để nạp trực tiếp Module giải mã <b>Spotify UCS Protobuf</b> và <b>YouTube Innertube 0 Quảng Cáo + Phát Nền + PiP</b> vào Shadowrocket:</p>
         <div style="margin-top:12px;display:flex;flex-wrap:wrap;gap:10px">
           <a class="btn btn-primary" href="{sr_aio_deep}">🔥 1. Module Gộp Cả Spotify + YouTube 0 Ads (Khuyên Dùng)</a>
           <a class="btn btn-cream" href="{sr_deep}">🎧 2. Module Riêng Spotify Premium 5G</a>
           <a class="btn btn-cream" href="{sr_yt_deep}">🎬 3. Module Riêng YouTube 0 Quảng Cáo &amp; PiP</a>
           <a class="btn btn-cream" href="/PersonalLocketCA.cer">🔐 4. Tải Chứng Chỉ Root CA (.cer)</a>
         </div>
        </div>
       </li>
       <li class="lk-step">
        <b class="n">2</b>
        <div>
         <h2>Bật Giải mã HTTPS (MITM) trong Shadowrocket</h2>
         <p>Trong Shadowrocket: vào tab <b>Cấu hình</b> &rarr; bấm chữ <b>(i)</b> bên cạnh file cấu hình đang tích chọn &rarr; chọn <b>Giải mã HTTPS</b> &rarr; bật công tắc <b>Giải mã HTTPS (ON)</b> và tin cậy chứng chỉ CA.</p>
        </div>
       </li>
       <li class="lk-step">
        <b class="n">3</b>
        <div>
         <h2>Vuốt đóng hẳn Spotify rồi mở lại</h2>
         <p>Vuốt tắt hoàn toàn ứng dụng Spotify khỏi đa nhiệm rồi mở lại — tài khoản của bạn sẽ tự động nhận gói <b>Spotify Premium</b> không quảng cáo.</p>
        </div>
       </li>
      </ol>
    </div>

    <!-- TAB 3: LOCKET GOLD ANDROID APK -->
    <div id="guide-panel-android" style="display:none">
      <ul aria-label="Tóm tắt Android" class="lk-facts">
       <li>Samsung / Xiaomi / OPPO / Vivo</li>
       <li>Cài trực tiếp file .APK</li>
       <li>Không cần Root máy</li>
      </ul>
      <aside class="lk-callout">
       <b>Dành cho điện thoại Android</b>
       <p>Sau khi nhập mã Key tại trang chủ, hệ thống sẽ cấp link tải file <code>LocketGold_VIP.apk</code> riêng cho bạn.</p>
      </aside>
      <ol class="lk-steps">
       <li class="lk-step">
        <b class="n">1</b>
        <div>
         <h2>Tải file LocketGold_VIP.apk bằng trình duyệt Chrome</h2>
         <p>Sau khi kích hoạt bằng mã Key tại trang chủ, bấm nút <b>“Tải Xuống Locket Gold APK”</b> trên điện thoại Android.</p>
        </div>
       </li>
       <li class="lk-step">
        <b class="n">2</b>
        <div>
         <h2>Gỡ bản Locket cũ (nếu có) &amp; Cài đặt file APK VIP</h2>
         <p>Nếu máy đang cài bản Locket từ CH Play, hãy gỡ bản cũ trước để tránh trùng chữ ký, sau đó mở file <code>.apk</code> vừa tải và chọn <b>Cài đặt</b>.</p>
        </div>
       </li>
       <li class="lk-step">
        <b class="n">3</b>
        <div>
         <h2>Đăng nhập &amp; Sử dụng đầy đủ Gold + 126 Filter + Khung</h2>
         <p>Mở app Locket Gold VIP vừa cài và đăng nhập tài khoản Locket của bạn. Toàn bộ đặc quyền Gold, 126 Filter &amp; 56 Khung Widget tại <a href="/custom" style="text-decoration:underline;font-weight:800">/custom</a> sẽ tự động đồng bộ.</p>
        </div>
       </li>
      </ol>
    </div>

    <div class="lk-guide-cta" style="margin-top:36px">
     <div>
      <b>Sẵn sàng nâng cấp hoặc tùy chỉnh?</b>
      <p>Nhập mã Key tại trang chủ hoặc mở ngay công cụ độ Khung &amp; Phối 4 Filter.</p>
     </div>
     <div class="lk-guide-cta-actions">
      <a class="btn btn-primary" href="/">Về trang chủ</a>
      <a class="btn btn-cream" href="/custom">Đổi 56 khung widget</a>
      <a class="btn btn-cream" href="/picker">Phối 4 Filter</a>
     </div>
    </div>
   </article>
  </main>
  {_render_footer()}
 </div>
</div>
<script>
function switchGuideTab(tab, btn) {{
  ['ios', 'spotify', 'android'].forEach(k => {{
    const el = document.getElementById('guide-panel-' + k);
    if (el) el.style.display = (k === tab) ? 'block' : 'none';
  }});
  if (btn) {{
    btn.parentElement.querySelectorAll('.cs-tab').forEach(b => b.classList.remove('on'));
    btn.classList.add('on');
  }}
}}
(function checkHash() {{
  const h = window.location.hash;
  const tabs = document.querySelectorAll('.lk-guide .cs-tabs .cs-tab');
  if (h === '#tab-spotify' && tabs[1]) switchGuideTab('spotify', tabs[1]);
  else if (h === '#tab-android' && tabs[2]) switchGuideTab('android', tabs[2]);
}})();
</script>
</body>
</html>"""
    return html.encode("utf-8")


def render_dl_blocked_page(reason: str) -> bytes:
    safe_reason = html_lib.escape(reason or "Hồ sơ này đã vượt quá giới hạn thiết bị hoặc chưa được kích hoạt.")
    html = f"""{_shared_head("Bảo Mật Hồ Sơ DRM · UpLocket Studio")}
<body>
<div class="landing-scope">
 <div class="site-index min-h-screen">
  {_render_topbar("home")}
  <main>
   <div class="lk-sub" style="padding-top:48px">
    <div class="ud-box" style="margin:20px auto;max-width:520px">
     <div class="ud-result">
      <div class="ud-result-icon expired" aria-hidden="true">!</div>
      <h3 class="ud-title">Bảo mật hồ sơ DRM</h3>
      <p class="ud-sub">{safe_reason}</p>
      <div class="ud-actions" style="margin-top:20px">
       <a class="btn btn-primary btn-block" href="/">Về trang chủ</a>
       <a class="btn btn-cream btn-block" href="/install-guide">Xem hướng dẫn cài đặt</a>
      </div>
     </div>
    </div>
   </div>
  </main>
  {_render_footer()}
 </div>
</div>
</body>
</html>"""
    return html.encode("utf-8")
