"""HTML/CSS/SVG + Playwright (headless Chromium) neo-brutalist comic-infographic renderer.

Matches the Wallet Quirks visual grammar:
- Thick black ink outlines (#141619) + hard offset drop shadows
- Cream dot-grid paper, coral-red starburst, golden-yellow sunburst, graph paper,
  charcoal spotlight cone, soft mint diagonal stripes
- Top rainbow gradient progress bar + top-left URDAILYAI pill badge
- Colored kicker pill + bold uppercase headline + floating tilted tags
- Center hero card (AI comic spot art or crisp SVG fallback / animated bar chart /
  spotlight reveal / check-vs-cross rule comparison / quote stat / chapter card)
- Outro circular emblem + URDAILYAI + "Daily AI news & updates." + animated
  HIT LIKE / COMMENT / SUBSCRIBE -> SUBSCRIBED ✓ buttons
- Lower-third 3-word karaoke captions with tilted yellow active-word pill
"""
import base64
import html
import json
import os
import subprocess
from pathlib import Path

from . import art, assets_svg, planner, sfx

BRAND_NAME = "URDAILYAI"
BRAND_TAGLINE = "Daily AI news & updates."


def _img_data_uri(path):
    if not path:
        return ""
    p = Path(path)
    if not p.is_file():
        return ""
    mime = "image/png" if p.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode('ascii')}"


def _esc(s):
    return html.escape(str(s or ""))


def _sunburst_svg(color_a, color_b, rays=20):
    import math
    cx, cy, r = 500, 500, 1600
    parts = [f'<rect x="-1100" y="-1100" width="3200" height="3200" fill="{color_a}"/>']
    step = 2 * math.pi / rays
    for i in range(rays):
        if i % 2:
            continue
        a0, a1 = i * step, (i + 1) * step
        x0, y0 = cx + r * math.cos(a0), cy + r * math.sin(a0)
        x1, y1 = cx + r * math.cos(a1), cy + r * math.sin(a1)
        parts.append(f'<polygon points="{cx},{cy} {x0:.1f},{y0:.1f} {x1:.1f},{y1:.1f}" fill="{color_b}"/>')
    # Check ray SVG covers 2800x2800 comfortably without showing edges
    return f'<svg class="ray-bg" style="overflow:visible" viewBox="0 0 1000 1000" preserveAspectRatio="xMidYMid slice">{"".join(parts)}</svg>'


def _scene_bg(theme):
    if theme == "coral_rays":
        return _sunburst_svg("#E85346", "#F36D5D", 22)
    if theme == "yellow_rays":
        return _sunburst_svg("#F6C328", "#FFD859", 24)
    if theme == "dark_spotlight":
        return (
            '<div class="spot-wrap">'
            '<svg viewBox="0 0 1000 1000" preserveAspectRatio="none" class="spot-beam-svg">'
            '<polygon points="10,-40 240,-40 760,1040 160,1040" fill="rgba(255,222,120,0.13)"/>'
            '<polygon points="40,-40 210,-40 650,1040 240,1040" fill="rgba(255,232,155,0.11)"/>'
            '</svg>'
            '</div>'
        )
    return ""


def _render_scene_inner(sc, idx, portrait):
    arch = sc.get("archetype", "hero_card")
    theme = sc.get("theme", "cream_dots")
    dark = theme == "dark_spotlight"
    ray = theme in ("coral_rays", "yellow_rays")
    kicker = _esc(sc.get("kicker", "AI NEWS"))
    headline = _esc(sc.get("headline", ""))
    badges = [_esc(b) for b in (sc.get("badges") or [])[:3]]
    host_html = assets_svg.host_svg(sc.get("host_pose", "shrug"))
    art_uri = _img_data_uri(sc.get("art_path"))
    icon_html = assets_svg.spot_icon_svg(sc.get("icon", "chip"))
    media_html = f'<img src="{art_uri}" class="art-img" alt="scene illustration"/>' if art_uri else icon_html

    head_cls = "headline on-dark" if dark else ("headline on-coral" if theme == "coral_rays" else "headline")
    kicker_cls = "kicker-pill yellow" if (dark or ray or theme == "mint_stripes") else "kicker-pill mint"

    header = (
        f'<div class="hdr anim" data-delay="0.06">'
        f'<div class="{kicker_cls}">{kicker}</div>'
        f'<h1 class="{head_cls}">{headline}</h1>'
        f'</div>'
    )

    if arch == "cta_outro":
        emblem = assets_svg.emblem_svg("emblem-main")
        like_sub = _esc(sc.get("cta_like", "felt that too"))
        com_sub = _esc(sc.get("cta_comment", "your take below"))
        subline = _esc(sc.get("subline", BRAND_TAGLINE))
        return f'''
        <div class="cta-stage">
          <div class="emblem-ring anim" data-delay="0.05">{emblem}</div>
          <div class="cta-brand anim" data-delay="0.14">{BRAND_NAME}</div>
          <div class="cta-tagline anim" data-delay="0.2">{subline}</div>
          <div class="cta-btns">
            <div class="cta-btn mint anim" data-delay="0.28">
              <span class="cta-left">&#128077; HIT LIKE</span>
              <span class="cta-right">{like_sub}</span>
            </div>
            <div class="cta-btn yellow anim" data-delay="0.38">
              <span class="cta-left">&#128172; COMMENT</span>
              <span class="cta-right">{com_sub}</span>
            </div>
            <div class="cta-btn coral sub-btn anim" data-delay="0.48" data-sub="1">
              <span class="sub-label-off">SUBSCRIBE</span>
              <span class="sub-label-on">SUBSCRIBED &#10003;</span>
            </div>
          </div>
        </div>'''

    if arch == "hero_card":
        ctag = _esc(sc.get("corner_tag", ""))
        tag_html = f'<div class="corner-tag anim" data-delay="0.26">{ctag}</div>' if ctag else ""
        if portrait:
            return f'''
            {header}
            {tag_html}
            <div class="hero-card anim" data-delay="0.14">
              <div class="card-media">{media_html}</div>
            </div>'''
        return f'''
        <div class="wide-split">
          <div class="wide-left">
            {header}
            {f'<div class="tag-row">' + "".join(f'<span class="mini-pill anim" data-delay="{0.28 + i * 0.09}">{b}</span>' for i, b in enumerate(badges)) + '</div>' if badges else ''}
            {tag_html}
          </div>
          <div class="wide-right">
            <div class="hero-card wide anim" data-delay="0.14"><div class="card-media">{media_html}</div></div>
          </div>
        </div>'''

    if arch == "sunburst_action":
        bhtml = "".join(
            f'<div class="react-pill {"bad" if i > 0 else "note"} anim" data-delay="{0.24 + i * 0.1}">{("&#10005; " if i > 0 else "") + b}</div>'
            for i, b in enumerate(badges[:3])
        )
        visual = f'<div class="hero-card burst-card anim" data-delay="0.12"><div class="card-media">{media_html}</div></div>' if art_uri else f'<div class="host-wrap anim" data-delay="0.12">{host_html}</div>'
        if portrait:
            return f'''
            {header}
            <div class="react-row">{bhtml}</div>
            {visual}'''
        return f'''
        <div class="wide-split">
          <div class="wide-left">
            {header}
            <div class="react-row wide">{bhtml}</div>
          </div>
          <div class="wide-right">{visual}</div>
        </div>'''

    if arch == "bar_chart":
        bars = sc.get("bars") or []
        max_v = max((b["value"] for b in bars), default=1.0)
        colors = ["#1EC48E", "#FFC933", "#EF5A4B"]
        bcols = []
        for bi, bar in enumerate(bars[:3]):
            pct = max(24, min(92, int(round(bar["value"] / max_v * 90))))
            tag_div = f'<div class="bar-tag">{_esc(bar["tag"])}</div>' if bar.get("tag") else ""
            bcols.append(
                f'<div class="bcol">'
                f'<div class="bar-fill anim-bar" data-delay="{0.22 + bi * 0.14}" data-target="{pct}" style="background:{colors[bi % 3]}">'
                f'<div class="bar-val">{_esc(bar["display"])}</div>'
                f'{tag_div}'
                f'</div>'
                f'<div class="bar-lbl">{_esc(bar["label"])}</div>'
                f'</div>'
            )
        chart_html = f'<div class="chart-card anim" data-delay="0.14"><div class="chart-title">BY THE NUMBERS</div><div class="bars-row">{"".join(bcols)}</div></div>'
        if portrait:
            return f'{header}{chart_html}'
        return f'<div class="wide-split"><div class="wide-left">{header}</div><div class="wide-right">{chart_html}</div></div>'

    if arch == "spotlight_reveal":
        secret = _esc(sc.get("secret_pill", "HIDDEN DETAIL"))
        return f'''
        {header}
        <div class="spot-stage">
          <div class="host-wrap mag anim" data-delay="0.12">{assets_svg.host_svg("magnifying")}</div>
          <div class="secret-box anim" data-delay="0.30">
            <div class="secret-arrow">&#8601;</div>
            <div class="secret-pill">{secret}</div>
          </div>
        </div>'''

    if arch == "comparison_rule":
        gt = _esc(sc.get("good_title", "REAL IMPACT"))
        gs = _esc(sc.get("good_sub", "Focus on verified facts."))
        bt = _esc(sc.get("bad_title", "PURE HYPE"))
        bs = _esc(sc.get("bad_sub", "Skip flashy demos."))
        rule = _esc(sc.get("rule_pill", f"{BRAND_NAME} RULE: CHECK THE SOURCE"))
        cards = (
            f'<div class="cmp-col">'
            f'<div class="cmp-card good anim" data-delay="0.18"><div class="cmp-t">&#10003; {gt}</div><div class="cmp-s">{gs}</div></div>'
            f'<div class="cmp-card bad anim" data-delay="0.30"><div class="cmp-t">&#10005; {bt}</div><div class="cmp-s">{bs}</div></div>'
            f'</div>'
        )
        if portrait:
            return f'''
            {header}
            <div class="rule-row">
              <div class="host-wrap small anim" data-delay="0.12">{assets_svg.host_svg("coffee")}</div>
              {cards}
            </div>
            <div class="rule-pill anim" data-delay="0.42">{rule}</div>'''
        return f'''
        <div class="wide-split">
          <div class="wide-left">
            {header}
            <div class="host-wrap wide-host anim" data-delay="0.12">{assets_svg.host_svg("coffee")}</div>
          </div>
          <div class="wide-right">
            {cards}
            <div class="rule-pill wide anim" data-delay="0.42">{rule}</div>
          </div>
        </div>'''

    if arch == "chapter_card":
        sub = _esc(sc.get("subline", ""))
        b_html = "".join(f'<span class="mini-pill anim" data-delay="{0.3 + i * 0.08}">{b}</span>' for i, b in enumerate(badges))
        return f'''
        <div class="chapter-stage">
          <div class="kicker-pill dark anim" data-delay="0.06">{kicker}</div>
          <h1 class="chapter-title anim" data-delay="0.14">{headline}</h1>
          {f'<div class="chapter-sub anim" data-delay="0.22">{sub}</div>' if sub else ''}
          <div class="tag-row">{b_html}</div>
        </div>'''

    # quote_stat
    stat_big = _esc(sc.get("stat_big", "KEY SHIFT"))
    stat_lbl = _esc(sc.get("stat_label", headline))
    stat_box = (
        f'<div class="stat-card anim" data-delay="0.16">'
        f'<div class="stat-big">{stat_big}</div>'
        f'<div class="stat-lbl">{stat_lbl}</div>'
        f'</div>'
    )
    if portrait:
        return f'{header}{stat_box}<div class="host-wrap small anim" data-delay="0.24">{host_html}</div>'
    return f'<div class="wide-split"><div class="wide-left">{header}<div class="host-wrap small anim" data-delay="0.22">{host_html}</div></div><div class="wide-right">{stat_box}</div></div>'


def _build_html(scenes, words, total, W, H, portrait):
    emblem_mini = assets_svg.emblem_svg("mini-emblem")
    scene_divs = []
    for idx, sc in enumerate(scenes):
        theme = sc.get("theme", "cream_dots")
        inner = _render_scene_inner(sc, idx, portrait)
        bg = _scene_bg(theme)
        scene_divs.append(
            f'<section class="scene theme-{theme}" id="sc-{idx}" data-start="{sc["start"]:.4f}" data-end="{sc["end"]:.4f}">'
            f'{bg}<div class="scene-body">{inner}</div></section>'
        )

    words_json = json.dumps([[round(float(st), 3), str(w)] for st, w in words])
    meta_json = json.dumps({
        "total": round(float(total), 4),
        "scenes": [{"i": i, "start": round(float(s["start"]), 4), "end": round(float(s["end"]), 4), "arch": s.get("archetype", "")} for i, s in enumerate(scenes)],
    })

    cap_bottom = "148px" if portrait else "24px"
    cap_font = "54px" if portrait else "36px"
    pad_top = "140px" if portrait else "94px"
    h_font = "86px" if portrait else "62px"
    brand_top = "52px" if portrait else "26px"
    prog_top = "26px" if portrait else "10px"
    brand_left = "46px" if portrait else "34px"

    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<style>
  @font-face {{ font-family: "ComicDisp"; src: local("Archivo Black"), local("Impact"), local("DejaVu Sans Bold"), local("Liberation Sans Bold"); font-weight: 900; }}
  :root {{
    --ink: #141619;
    --cream: #FAF6EC;
    --mint: #1EC48E;
    --yellow: #FFC933;
    --coral: #EF5A4B;
    --slate: #1D2228;
    --white: #FCFBF7;
    --shadow: 8px 8px 0 var(--ink);
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {W}px; height: {H}px; overflow: hidden;
    background: var(--cream);
    font-family: "Archivo Black", "Montserrat Black", "Arial Black", "DejaVu Sans", sans-serif;
    color: var(--ink);
  }}
  .stage {{ position: relative; width: {W}px; height: {H}px; overflow: hidden; }}

  /* Chrome: top rainbow progress bar + brand pill */
  .prog-track {{
    position: absolute; top: {prog_top}; left: {brand_left}; right: {brand_left};
    height: 12px; border-radius: 99px; background: rgba(20,22,25,0.12);
    overflow: hidden; z-index: 40;
  }}
  .prog-fill {{
    height: 100%; width: 0%;
    border-radius: 99px;
    background: linear-gradient(90deg, #1EC48E 0%, #FFC933 50%, #EF5A4B 100%);
  }}
  .brand-pill {{
    position: absolute; top: {brand_top}; left: {brand_left}; z-index: 40;
    display: inline-flex; align-items: center; gap: 10px;
    background: var(--white); border: 4px solid var(--ink);
    box-shadow: 5px 5px 0 var(--ink); border-radius: 99px;
    padding: 7px 20px 7px 10px;
    font-size: 22px; font-weight: 900; letter-spacing: 0.8px; color: var(--ink);
  }}
  .mini-emblem {{ width: 32px; height: 32px; object-fit: contain; }}

  /* Scenes & 6 Wallet-Quirks themes */
  .scene {{
    position: absolute; inset: 0; display: none; overflow: hidden;
  }}
  .scene.active {{ display: block; }}
  .theme-cream_dots {{
    background-color: var(--cream);
    background-image: radial-gradient(#D5CEBC 2.4px, transparent 2.4px);
    background-size: 32px 32px;
  }}
  .theme-graph_paper {{
    background-color: #FAF8F1;
    background-image:
      linear-gradient(to right, rgba(20,22,25,0.065) 2px, transparent 2px),
      linear-gradient(to bottom, rgba(20,22,25,0.065) 2px, transparent 2px);
    background-size: 40px 40px;
  }}
  .theme-mint_stripes {{
    background: repeating-linear-gradient(-45deg, #D9F2EC, #D9F2EC 18px, #E6F8F3 18px, #E6F8F3 36px);
  }}
  .theme-coral_rays {{ background: #E85346; }}
  .theme-yellow_rays {{ background: #F6C328; }}
  .theme-dark_spotlight {{ background: var(--slate); color: var(--white); }}

  .ray-bg {{
    position: absolute; width: 2800px; height: 2800px;
    left: 50%; top: 50%; margin-left: -1400px; margin-top: -1400px;
    transform-origin: 50% 50%; z-index: 0; pointer-events: none;
  }}
  .spot-wrap, .spot-beam-svg {{ position: absolute; inset: 0; width: 100%; height: 100%; z-index: 0; pointer-events: none; }}

  .scene-body {{
    position: relative; z-index: 10; width: 100%; height: 100%;
    padding: {pad_top} 54px {"260px" if portrait else "102px"} 54px;
    display: flex; flex-direction: column; align-items: {"center" if portrait else "stretch"}; justify-content: center;
  }}

  /* Header block */
  .hdr {{ text-align: {"center" if portrait else "left"}; width: 100%; margin-top: {"0" if portrait else "8px"}; margin-bottom: {"34px" if portrait else "18px"}; }}
  .kicker-pill {{
    display: inline-block; padding: 10px 26px; border-radius: 99px;
    border: 4.5px solid var(--ink); box-shadow: 6px 6px 0 var(--ink);
    font-size: {"28px" if portrait else "21px"}; font-weight: 900; letter-spacing: 1px;
    text-transform: uppercase; margin-bottom: 18px;
  }}
  .kicker-pill.mint {{ background: var(--mint); color: var(--ink); }}
  .kicker-pill.yellow {{ background: var(--yellow); color: var(--ink); }}
  .kicker-pill.dark {{ background: var(--ink); color: var(--yellow); }}
  .headline {{
    font-size: {h_font}; line-height: 0.96; font-weight: 900; text-transform: uppercase;
    color: var(--ink); letter-spacing: -1.5px;
    text-shadow: 4px 4px 0 rgba(255,255,255,0.65);
    word-break: break-word;
  }}
  .headline.on-dark {{ color: var(--white); text-shadow: 5px 5px 0 var(--ink); }}
  .headline.on-coral {{ color: var(--white); -webkit-text-stroke: 4px var(--ink); text-shadow: 7px 7px 0 var(--ink); }}

  /* Floating corner price / stat tag */
  .corner-tag {{
    display: inline-block; align-self: flex-end; position: relative;
    background: var(--coral); color: var(--white);
    border: 5px solid var(--ink); box-shadow: 8px 8px 0 var(--ink);
    border-radius: 20px; padding: 14px 30px;
    font-size: {"48px" if portrait else "34px"}; font-weight: 900;
    transform: rotate(-6deg); margin: {"-18px 22px -34px 0" if portrait else "18px 0 0 0"}; z-index: 20;
  }}

  /* Hero card */
  .hero-card {{
    width: 100%; height: {"840px" if portrait else "445px"};
    background: var(--white); border: 6px solid var(--ink);
    box-shadow: 13px 13px 0 var(--ink); border-radius: 34px;
    display: flex; align-items: center; justify-content: center; overflow: hidden;
    padding: {"26px" if portrait else "18px"};
  }}
  .hero-card.burst-card {{ height: {"760px" if portrait else "430px"}; margin-top: 12px; }}
  .hero-card.wide {{ height: 445px; }}
  .card-media {{ width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; }}
  .art-img {{ width: 100%; height: 100%; object-fit: cover; border-radius: 20px; border: 3px solid var(--ink); }}
  .spot-svg {{ width: 88%; height: 88%; position: static; }}

  /* Host sprite / SVG */
  .host-wrap {{ display: flex; align-items: flex-end; justify-content: center; width: 100%; margin-top: 16px; }}
  .host-svg, .host-img {{ max-width: {"820px" if portrait else "390px"}; max-height: {"860px" if portrait else "390px"}; width: 100%; height: auto; filter: drop-shadow(8px 8px 0 rgba(20,22,25,0.22)); }}
  .host-wrap.small .host-svg, .host-wrap.small .host-img {{ max-width: {"470px" if portrait else "275px"}; max-height: {"470px" if portrait else "275px"}; }}
  .host-wrap.wide-host .host-svg, .host-wrap.wide-host .host-img {{ max-width: 310px; max-height: 295px; }}
  .host-wrap.mag .host-svg {{ max-width: {"600px" if portrait else "380px"}; max-height: {"620px" if portrait else "380px"}; }}

  /* Reaction badges */
  .react-row {{ display: flex; flex-wrap: wrap; gap: 16px; justify-content: center; margin-bottom: 24px; }}
  .react-row.wide {{ justify-content: flex-start; margin-top: 22px; }}
  .react-pill {{
    padding: 12px 24px; border-radius: 99px; border: 4.5px solid var(--ink);
    box-shadow: 6px 6px 0 var(--ink); font-size: {"28px" if portrait else "22px"};
    font-weight: 900; text-transform: uppercase;
  }}
  .react-pill.note {{ background: var(--white); color: var(--ink); }}
  .react-pill.bad {{ background: var(--coral); color: var(--white); }}
  .tag-row {{ display: flex; flex-wrap: wrap; gap: 14px; margin-top: 20px; justify-content: {"center" if portrait else "flex-start"}; }}
  .mini-pill {{
    background: var(--yellow); color: var(--ink); border: 4px solid var(--ink);
    box-shadow: 5px 5px 0 var(--ink); border-radius: 14px; padding: 8px 20px; font-size: 22px; font-weight: 900;
  }}

  /* Animated bar chart */
  .chart-card {{
    width: 100%; height: {"790px" if portrait else "445px"};
    background: #1B2026; color: var(--white);
    border: 6px solid var(--ink); box-shadow: 12px 12px 0 var(--ink);
    border-radius: 32px; padding: 40px 36px 44px 36px;
    display: flex; flex-direction: column;
  }}
  .chart-title {{ text-align: center; font-size: 26px; letter-spacing: 2px; color: rgba(255,255,255,0.72); margin-bottom: 24px; }}
  .bars-row {{ flex: 1; display: flex; align-items: flex-end; justify-content: space-around; gap: 24px; padding-bottom: 12px; }}
  .bcol {{ flex: 1; height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: flex-end; }}
  .bar-fill {{
    width: 100%; max-width: 220px; height: 0%;
    border: 5px solid var(--ink); border-radius: 20px 20px 10px 10px;
    box-shadow: 6px 6px 0 #0B0D0F;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    padding: 12px 8px; overflow: hidden;
  }}
  .bar-val {{ font-size: {"48px" if portrait else "38px"}; color: var(--ink); font-weight: 900; }}
  .bar-tag {{
    margin-top: 8px; background: var(--white); color: var(--ink);
    border: 3px solid var(--ink); border-radius: 99px; padding: 3px 12px; font-size: 17px;
  }}
  .bar-lbl {{ margin-top: 14px; font-size: 24px; color: rgba(255,255,255,0.88); text-transform: uppercase; }}

  /* Dark spotlight reveal */
  .spot-stage {{
    flex: 1; width: 100%; display: flex; align-items: center; justify-content: {"space-between" if portrait else "center"};
    gap: 28px; position: relative;
  }}
  .secret-box {{ display: flex; flex-direction: column; align-items: center; gap: 14px; margin-right: {"20px" if portrait else "0"}; }}
  .secret-arrow {{ font-size: 86px; color: var(--coral); line-height: 0.7; }}
  .secret-pill {{
    border: 5px dashed var(--yellow); background: rgba(255,201,51,0.12);
    color: var(--yellow); border-radius: 18px; padding: 20px 30px;
    font-size: {"38px" if portrait else "32px"}; text-transform: uppercase; text-align: center;
    box-shadow: 0 0 0 4px rgba(20,22,25,0.6);
  }}

  /* Comparison & Simple Rule */
  .rule-row {{
    width: 100%; display: flex; flex-direction: {"column" if portrait else "row"};
    align-items: center; gap: 26px; margin-top: 12px;
  }}
  .cmp-col {{ width: 100%; display: flex; flex-direction: column; gap: 22px; }}
  .cmp-card {{
    background: var(--white); border: 5.5px solid var(--ink);
    box-shadow: 10px 10px 0 var(--ink); border-radius: 26px;
    padding: {"26px 30px" if portrait else "22px 26px"};
  }}
  .cmp-card.good {{ border-left: 18px solid var(--mint); }}
  .cmp-card.bad {{ border-left: 18px solid var(--coral); }}
  .cmp-t {{ font-size: {"34px" if portrait else "28px"}; font-weight: 900; margin-bottom: 6px; }}
  .cmp-card.good .cmp-t {{ color: #0F8D64; }}
  .cmp-card.bad .cmp-t {{ color: #C93B2E; }}
  .cmp-s {{ font-size: {"28px" if portrait else "22px"}; color: #2F3640; font-family: "DejaVu Sans", Arial, sans-serif; font-weight: 700; }}
  .rule-pill {{
    margin-top: 30px; background: var(--yellow); color: var(--ink);
    border: 5px solid var(--ink); box-shadow: 8px 8px 0 var(--ink);
    border-radius: 99px; padding: 16px 36px; font-size: {"30px" if portrait else "24px"};
    font-weight: 900; text-transform: uppercase; text-align: center;
  }}
  .rule-pill.wide {{ align-self: flex-start; }}

  /* Quote / Stat card */
  .stat-card {{
    width: 100%; background: var(--yellow); border: 6px solid var(--ink);
    box-shadow: 12px 12px 0 var(--ink); border-radius: 32px;
    padding: {"54px 36px" if portrait else "56px 40px"}; text-align: center; margin-top: 16px;
  }}
  .stat-big {{ font-size: {"96px" if portrait else "82px"}; line-height: 1; font-weight: 900; color: var(--ink); margin-bottom: 18px; }}
  .stat-lbl {{ font-size: {"34px" if portrait else "28px"}; font-weight: 900; text-transform: uppercase; color: var(--ink); }}

  /* Chapter card (long-form) */
  .chapter-stage {{
    flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center;
    padding: 0 80px;
  }}
  .chapter-title {{ font-size: 74px; line-height: 1.02; font-weight: 900; text-transform: uppercase; color: var(--ink); max-width: 1020px; text-shadow: 4px 4px 0 rgba(255,255,255,0.65); }}
  .chapter-sub {{ margin-top: 20px; font-size: 28px; color: var(--ink); font-family: "DejaVu Sans", Arial, sans-serif; font-weight: 800; }}

  /* CTA Outro */
  .cta-stage {{
    flex: 1; width: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center;
    gap: {"22px" if portrait else "16px"}; padding-bottom: {"40px" if portrait else "28px"};
  }}
  .emblem-ring {{
    width: {"290px" if portrait else "170px"}; height: {"290px" if portrait else "170px"};
    border-radius: 50%; background: var(--white); border: 7px solid var(--ink);
    box-shadow: 10px 10px 0 var(--ink); display: flex; align-items: center; justify-content: center;
    padding: 18px;
  }}
  .emblem-main {{ width: 100%; height: 100%; object-fit: contain; }}
  .cta-brand {{ font-size: {"68px" if portrait else "48px"}; font-weight: 900; letter-spacing: 1px; text-transform: uppercase; }}
  .cta-tagline {{ font-size: {"30px" if portrait else "22px"}; color: #4A515A; font-family: "DejaVu Sans", Arial, sans-serif; font-weight: 700; margin-top: -8px; }}
  .cta-btns {{ width: {"100%" if portrait else "720px"}; display: flex; flex-direction: column; gap: {"22px" if portrait else "14px"}; margin-top: 12px; }}
  .cta-btn {{
    width: 100%; display: flex; align-items: center; justify-content: space-between;
    padding: {"26px 36px" if portrait else "16px 28px"}; border-radius: 26px;
    border: 5.5px solid var(--ink); box-shadow: 9px 9px 0 var(--ink);
    font-size: {"36px" if portrait else "26px"}; font-weight: 900; text-transform: uppercase;
  }}
  .cta-btn.mint {{ background: var(--mint); color: var(--ink); }}
  .cta-btn.yellow {{ background: var(--yellow); color: var(--ink); }}
  .cta-btn.coral {{ background: var(--coral); color: var(--white); justify-content: center; font-size: {"42px" if portrait else "30px"}; }}
  .cta-btn.coral.subscribed {{ background: var(--mint); color: var(--ink); }}
  .cta-right {{ font-size: {"24px" if portrait else "19px"}; font-family: "DejaVu Sans", Arial, sans-serif; font-weight: 800; opacity: 0.9; }}
  .sub-label-on {{ display: none; }}
  .cta-btn.subscribed .sub-label-off {{ display: none; }}
  .cta-btn.subscribed .sub-label-on {{ display: inline; }}

  /* Widescreen split helper */
  .wide-split {{ display: flex; flex-direction: row; align-items: center; gap: 48px; height: 100%; width: 100%; }}
  .wide-left {{ flex: 0.92; display: flex; flex-direction: column; justify-content: center; }}
  .wide-right {{ flex: 1.08; display: flex; flex-direction: column; justify-content: center; align-items: center; }}

  /* Lower-third karaoke captions */
  .captions {{
    position: absolute; bottom: {cap_bottom}; left: 36px; right: 36px; z-index: 50;
    display: flex; flex-wrap: nowrap; align-items: center; justify-content: center; gap: {"22px" if portrait else "18px"};
    min-height: 92px; pointer-events: none;
  }}
  .cap-word {{
    font-size: {cap_font}; font-weight: 900; text-transform: uppercase;
    color: var(--white); -webkit-text-stroke: 3.5px var(--ink); paint-order: stroke fill;
    text-shadow: 4px 4px 0 var(--ink); letter-spacing: 0.4px;
    padding: 4px 8px; display: inline-block;
  }}
  .cap-word.active {{
    color: var(--ink); background: var(--yellow); -webkit-text-stroke: 0;
    border: 4.5px solid var(--ink); box-shadow: 6px 6px 0 var(--ink);
    border-radius: 14px; padding: 8px 20px; text-shadow: none;
    transform: rotate(-2.5deg) scale(1.07);
  }}
  .cap-word.dim {{ opacity: 0.92; }}
  .wipe-flash {{
    position: absolute; inset: 0; background: var(--yellow); opacity: 0; z-index: 60; pointer-events: none;
  }}
</style>
</head>
<body>
<div class="stage" id="stage">
  <div class="prog-track"><div class="prog-fill" id="prog-fill"></div></div>
  <div class="brand-pill">{emblem_mini}<span>{BRAND_NAME}</span></div>
  {"".join(scene_divs)}
  <div class="captions" id="captions"></div>
  <div class="wipe-flash" id="wipe-flash"></div>
</div>
<script>
const WORDS = {words_json};
const META = {meta_json};
const SCENE_ELS = META.scenes.map(s => document.getElementById("sc-" + s.i));
const PROG = document.getElementById("prog-fill");
const CAP = document.getElementById("captions");
const FLASH = document.getElementById("wipe-flash");

function easeOutBack(x) {{
  const c = Math.max(0, Math.min(1, x));
  const c1 = 1.70158, c3 = c1 + 1;
  return 1 + c3 * Math.pow(c - 1, 3) + c1 * Math.pow(c - 1, 2);
}}
function easeOutCubic(x) {{
  const c = Math.max(0, Math.min(1, x));
  return 1 - Math.pow(1 - c, 3);
}}

let lastKey = "";
window.setTime = function(t) {{
  const total = Math.max(META.total, 0.1);
  PROG.style.width = Math.min(100, Math.max(0, (t / total) * 100)).toFixed(2) + "%";

  // Active scene
  let idx = 0;
  for (let i = 0; i < META.scenes.length; i++) {{
    if (t >= META.scenes[i].start) idx = i;
  }}
  const sm = META.scenes[idx];
  const local = Math.max(0, t - sm.start);
  const dur = Math.max(0.5, sm.end - sm.start);

  for (let i = 0; i < SCENE_ELS.length; i++) {{
    SCENE_ELS[i].classList.toggle("active", i === idx);
  }}
  const el = SCENE_ELS[idx];

  // Crisp flash cut on scene boundary (very brief)
  FLASH.style.opacity = (idx > 0 && local < 0.08) ? ((1 - local / 0.08) * 0.45).toFixed(3) : "0";

  // Rotating sunburst rays
  const ray = el.querySelector(".ray-bg");
  if (ray) {{
    ray.style.transform = `rotate(${{(t * 7.5).toFixed(2)}}deg)`;
  }}

  // Pop-in animations
  const anims = el.querySelectorAll(".anim");
  for (const a of anims) {{
    const d = parseFloat(a.dataset.delay || "0");
    const p = (local - d) / 0.28;
    if (p <= 0) {{
      a.style.opacity = "0";
      a.style.transform = "translateY(26px) scale(0.86)";
    }} else if (p < 1) {{
      const e = easeOutBack(p);
      a.style.opacity = Math.min(1, p * 2.4).toFixed(3);
      a.style.transform = `translateY(${{((1 - e) * 26).toFixed(1)}}px) scale(${{(0.86 + 0.14 * e).toFixed(3)}})`;
    }} else {{
      a.style.opacity = "1";
      // Subtle living bob on host sprites
      if (a.classList.contains("host-wrap")) {{
        const bob = Math.sin(t * 2.8) * 6;
        a.style.transform = `translateY(${{bob.toFixed(1)}}px) scale(1)`;
      }} else if (a.classList.contains("corner-tag")) {{
        const tilt = -6 + Math.sin(t * 3.1) * 1.5;
        a.style.transform = `rotate(${{tilt.toFixed(2)}}deg)`;
      }} else {{
        a.style.transform = "translateY(0px) scale(1)";
      }}
    }}
  }}

  // Animated bars
  const bars = el.querySelectorAll(".anim-bar");
  for (const b of bars) {{
    const d = parseFloat(b.dataset.delay || "0.2");
    const target = parseFloat(b.dataset.target || "50");
    const e = easeOutCubic((local - d) / 0.55);
    b.style.height = (target * e).toFixed(1) + "%";
  }}

  // Subscribe button flip on outro
  const subBtn = el.querySelector("[data-sub='1']");
  if (subBtn) {{
    const flipped = local >= Math.min(dur * 0.52, 2.2);
    subBtn.classList.toggle("subscribed", flipped);
  }}

  // Lower-third 3-word karaoke captions (hidden on CTA outro for clean button focus)
  if (sm.arch === "cta_outro" && local > 0.35) {{
    if (lastKey !== "cta") {{ CAP.innerHTML = ""; lastKey = "cta"; }}
  }} else if (WORDS.length) {{
    let wi = 0;
    for (let i = 0; i < WORDS.length; i++) {{
      if (WORDS[i][0] <= t) wi = i; else break;
    }}
    const gStart = Math.floor(wi / 3) * 3;
    const key = gStart + ":" + wi;
    if (key !== lastKey) {{
      lastKey = key;
      let html = "";
      for (let i = gStart; i < Math.min(WORDS.length, gStart + 3); i++) {{
        const cls = i === wi ? "cap-word active" : "cap-word dim";
        const safe = WORDS[i][1].replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
        html += `<span class="${{cls}}">${{safe}}</span>`;
      }}
      CAP.innerHTML = html;
    }}
  }}
}};
window.setTime(0);
</script>
</body>
</html>'''


def _collect_sfx_events(scenes):
    cuts, pops, dings = [], [], []
    for idx, sc in enumerate(scenes):
        st = float(sc["start"])
        dur = max(0.5, float(sc["end"]) - st)
        if idx > 0:
            cuts.append(st)
        pops.append(st + 0.12)
        arch = sc.get("archetype", "")
        if arch in ("sunburst_action", "hero_card"):
            pops.append(st + 0.28)
        elif arch == "bar_chart":
            for b in range(min(3, len(sc.get("bars") or []))):
                pops.append(st + 0.24 + b * 0.14)
        elif arch == "comparison_rule":
            dings.append(st + 0.22)
            pops.append(st + 0.34)
            pops.append(st + 0.44)
        elif arch == "cta_outro":
            dings.append(st + min(dur * 0.52, 2.2))
    return cuts, pops, dings


def _render_html_to_mp4(html_path, audio_path, out_mp4, total, W, H, fps=24, long_mode=False):
    from playwright.sync_api import sync_playwright

    # Smart capture rate: Shorts = full 24fps crispness; Long-form = 12fps duplicated to 24fps (2x faster on GH CPU!)
    cap_fps = 12 if long_mode else fps
    dup = max(1, int(round(fps / cap_fps)))
    eff_fps = cap_fps * dup

    n_steps = max(1, int(round(total * cap_fps)))
    out_mp4 = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    ff = subprocess.Popen(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(eff_fps), "-i", "-",
            "-i", str(audio_path),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
            "-movflags", "+faststart", "-shortest", str(out_mp4),
        ],
        stdin=subprocess.PIPE,
    )

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
            page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
            page.goto(Path(html_path).resolve().as_uri(), wait_until="load")
            for i in range(n_steps):
                t = i / cap_fps
                page.evaluate(f"window.setTime({t:.4f})")
                frame = page.screenshot(type="jpeg", quality=92)
                for _ in range(dup):
                    ff.stdin.write(frame)
            browser.close()
    finally:
        if ff.stdin:
            ff.stdin.close()

    if ff.wait() != 0 or not out_mp4.is_file() or out_mp4.stat().st_size < 50_000:
        raise RuntimeError(f"comic ffmpeg render failed for {out_mp4}")
    return str(out_mp4)


def _mix_audio(audio_path, scenes, out_wav):
    import soundfile as sf
    samples, rate = sf.read(str(audio_path), dtype="float32")
    cuts, pops, dings = _collect_sfx_events(scenes)
    mixed = sfx.mix(samples, rate, cut_times=cuts, pop_times=pops, ding_times=dings)
    sf.write(str(out_wav), mixed, rate)
    return out_wav


def render_short(script, audio_path, words, out_dir, models=None):
    """Render a 1080x1920 neo-brutalist comic-infographic Short."""
    import soundfile as sf
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    samples, rate = sf.read(str(audio_path), dtype="float32")
    total = len(samples) / rate
    if total > 62:
        raise ValueError(f"short video longer than 60s ({total:.1f}s)")
    if not words:
        toks = " ".join(str(script.get(k, "")) for k in ("hook", "body", "closer")).split()
        words = [(i * total / max(len(toks), 1), w) for i, w in enumerate(toks)]

    scenes = planner.plan_short(script, words, total, models=models)
    art.populate_art(scenes, out_dir / "comic_art", max_images=4, portrait=True)
    mixed_wav = _mix_audio(audio_path, scenes, out_dir / "mixed.wav")
    html_path = out_dir / "comic_short.html"
    html_path.write_text(_build_html(scenes, words, total, 1080, 1920, portrait=True), encoding="utf-8")
    final = _render_html_to_mp4(html_path, mixed_wav, out_dir / "final.mp4", total, 1080, 1920, fps=24, long_mode=False)
    return Path(final)


def render_long(segs, audio_path, words, out_dir, title="", models=None):
    """Render a 1280x720 neo-brutalist comic-infographic weekly long-form video."""
    import soundfile as sf
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    samples, rate = sf.read(str(audio_path), dtype="float32")
    total = len(samples) / rate
    if not words:
        toks = " ".join(s.get("text", "") for s in segs).split()
        words = [(i * total / max(len(toks), 1), w) for i, w in enumerate(toks)]

    scenes = planner.plan_long(segs, words, total, title=title, models=models)
    art_cap = int(os.getenv("COMIC_LONG_ART_MAX") or 16)
    art.populate_art(scenes, out_dir / "comic_art", max_images=art_cap, portrait=False)
    mixed_wav = _mix_audio(audio_path, scenes, out_dir / "mixed.wav")
    html_path = out_dir / "comic_long.html"
    html_path.write_text(_build_html(scenes, words, total, 1280, 720, portrait=False), encoding="utf-8")
    final = _render_html_to_mp4(html_path, mixed_wav, out_dir / "final.mp4", total, 1280, 720, fps=24, long_mode=True)
    return Path(final)


def _render_static_html(html_text, out_jpg, W, H):
    from playwright.sync_api import sync_playwright
    out_jpg = Path(out_jpg)
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    tmp_html = out_jpg.with_suffix(".html")
    tmp_html.write_text(html_text, encoding="utf-8")
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        page.goto(tmp_html.resolve().as_uri(), wait_until="load")
        page.screenshot(path=str(out_jpg), type="jpeg", quality=92)
        browser.close()
    return out_jpg


def render_cover(main_text, sub_text, out_dir, badge="AI NEWS", mood="shocked", breaking=False):
    """1080x1920 neo-brutalist Short cover matching Wallet Quirks style."""
    pose = "shocked" if mood in ("shocked", "worried", "angry") else "shrug"
    host = assets_svg.host_svg(pose)
    emblem = assets_svg.emblem_svg("mini-emblem")
    bg = _sunburst_svg("#E85346", "#F36D5D", 22) if breaking else _sunburst_svg("#F6C328", "#FFD859", 24)
    kicker = "BREAKING IN AI" if breaking else badge.upper()
    html_text = f'''<!DOCTYPE html><html><head><meta charset="utf-8"/><style>
      * {{ box-sizing: border-box; margin:0; padding:0; }}
      body {{ width:1080px; height:1920px; overflow:hidden; font-family:"Archivo Black","Arial Black","DejaVu Sans",sans-serif; background:#F6C328; }}
      .wrap {{ position:relative; width:1080px; height:1920px; display:flex; flex-direction:column; align-items:center; justify-content:space-between; padding:90px 60px 80px 60px; }}
      .ray-bg {{ position:absolute; width:2800px; height:2800px; left:50%; top:50%; margin-left:-1400px; margin-top:-1400px; z-index:0; }}
      .z {{ position:relative; z-index:5; text-align:center; width:100%; }}
      .brand {{ display:inline-flex; align-items:center; gap:10px; background:#FCFBF7; border:5px solid #141619; box-shadow:6px 6px 0 #141619; border-radius:99px; padding:10px 26px 10px 14px; font-size:28px; font-weight:900; }}
      .mini-emblem {{ width:38px; height:38px; }}
      .pill {{ display:inline-block; margin-top:46px; background:{"#FFC933" if breaking else "#1EC48E"}; color:#141619; border:5px solid #141619; box-shadow:7px 7px 0 #141619; border-radius:99px; padding:14px 36px; font-size:34px; font-weight:900; }}
      h1 {{ margin-top:34px; font-size:132px; line-height:0.92; font-weight:900; text-transform:uppercase; color:{"#FCFBF7" if breaking else "#141619"}; -webkit-text-stroke:{"6px #141619" if breaking else "0"}; text-shadow:10px 10px 0 {"#141619" if breaking else "rgba(255,255,255,0.65)"}; }}
      .sub {{ display:inline-block; margin-top:28px; background:#141619; color:#FFC933; border:5px solid #141619; box-shadow:8px 8px 0 #FCFBF7; border-radius:20px; padding:16px 34px; font-size:44px; font-weight:900; transform:rotate(-2deg); }}
      .host-svg, .host-img {{ width:760px; max-height:760px; }}
    </style></head><body><div class="wrap">{bg}
      <div class="z"><div class="brand">{emblem}<span>{BRAND_NAME}</span></div><br/><div class="pill">{_esc(kicker)}</div><h1>{_esc(main_text)}</h1><div class="sub">{_esc(sub_text)}</div></div>
      <div class="z">{host}</div>
    </div></body></html>'''
    return _render_static_html(html_text, Path(out_dir) / "cover.jpg", 1080, 1920)


def render_thumbnail(title, out_dir, badge="WEEKLY AI", breaking=False):
    """1280x720 neo-brutalist YouTube thumbnail matching Wallet Quirks style."""
    host = assets_svg.host_svg("shocked" if breaking else "point")
    emblem = assets_svg.emblem_svg("mini-emblem")
    bg = _sunburst_svg("#E85346", "#F36D5D", 22) if breaking else _sunburst_svg("#F6C328", "#FFD859", 24)
    words = str(title).upper().split()
    short_t = " ".join(words[:6])
    html_text = f'''<!DOCTYPE html><html><head><meta charset="utf-8"/><style>
      * {{ box-sizing: border-box; margin:0; padding:0; }}
      body {{ width:1280px; height:720px; overflow:hidden; font-family:"Archivo Black","Arial Black","DejaVu Sans",sans-serif; background:#F6C328; }}
      .wrap {{ position:relative; width:1280px; height:720px; display:flex; align-items:center; padding:44px 56px; gap:24px; }}
      .ray-bg {{ position:absolute; width:2800px; height:2800px; left:50%; top:50%; margin-left:-1400px; margin-top:-1400px; z-index:0; }}
      .left {{ position:relative; z-index:5; flex:1.25; }}
      .right {{ position:relative; z-index:5; flex:0.85; display:flex; justify-content:center; align-items:flex-end; height:100%; }}
      .brand {{ display:inline-flex; align-items:center; gap:8px; background:#FCFBF7; border:4px solid #141619; box-shadow:5px 5px 0 #141619; border-radius:99px; padding:7px 20px 7px 10px; font-size:20px; font-weight:900; }}
      .mini-emblem {{ width:30px; height:30px; }}
      .pill {{ display:inline-block; margin-left:14px; background:#1EC48E; color:#141619; border:4px solid #141619; box-shadow:5px 5px 0 #141619; border-radius:99px; padding:8px 22px; font-size:22px; font-weight:900; }}
      h1 {{ margin-top:34px; font-size:94px; line-height:0.95; font-weight:900; text-transform:uppercase; color:{"#FCFBF7" if breaking else "#141619"}; -webkit-text-stroke:{"5px #141619" if breaking else "0"}; text-shadow:8px 8px 0 {"#141619" if breaking else "rgba(255,255,255,0.65)"}; }}
      .host-svg, .host-img {{ width:470px; max-height:590px; margin-bottom:-24px; }}
    </style></head><body><div class="wrap">{bg}
      <div class="left"><div><span class="brand">{emblem}<span>{BRAND_NAME}</span></span><span class="pill">{_esc(badge)}</span></div><h1>{_esc(short_t)}</h1></div>
      <div class="right">{host}</div>
    </div></body></html>'''
    return _render_static_html(html_text, Path(out_dir) / "thumb.jpg", 1280, 720)


def _synth_preview_audio(text, out_wav):
    """Use locked en-US-AndrewNeural voice when available; fall back to silence only if offline."""
    import numpy as np
    import soundfile as sf
    try:
        import tts
        parts = [s.strip() for s in text.replace("\n", " ").split(".") if s.strip()]
        audio, words, start, rate = [], [], 0.0, 24000
        for sentence in parts:
            samples, rate = tts.synth(sentence + ".")
            length = len(samples) / rate
            toks = (sentence + ".").split()
            weights = [len(w) + 2 for w in toks]
            done = 0
            for w, wt in zip(toks, weights):
                words.append((round(start + length * done / sum(weights), 3), w))
                done += wt
            audio.append(samples)
            start += length
        full = np.concatenate(audio)
        sf.write(str(out_wav), full, rate)
        return full, rate, words, len(full) / rate
    except Exception as e:
        print("preview voice fallback (silent):", type(e).__name__, str(e)[:120])
        rate = 24000
        toks = text.split()
        dur = max(24.0, len(toks) * 0.34)
        full = np.zeros(int(rate * dur), dtype=np.float32)
        words = [(round(i * dur / max(len(toks), 1), 3), w) for i, w in enumerate(toks)]
        sf.write(str(out_wav), full, rate)
        return full, rate, words, dur


def render_preview_pack(out_dir, use_voice=True):
    """Render sample Short + 16:9 widescreen preview + cover + thumbnail (no uploads)."""
    import numpy as np
    import soundfile as sf
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # --- Sample Short using real comic archetypes & locked narrator voice ---
    short_text = (
        "You think your new AI app is totally free? Wait a second. "
        "It just quietly started saving chats for training. "
        "Look at the pricing jump: twenty percent, twenty-five percent, and thirty percent higher bills for private mode. "
        "Meanwhile, the opt-out switch hides in tiny gray text three menus deep. "
        "Simple rule: check privacy settings before pasting work files. "
        "Hit like if you noticed that, comment your favorite AI tool, and subscribe for daily AI news."
    )
    if use_voice:
        short_samples, rate, short_words, short_dur = _synth_preview_audio(short_text, out_dir / "sample_short_voice.wav")
    else:
        rate, short_dur = 24000, 24.0
        toks = short_text.split()
        short_samples = np.zeros(int(rate * short_dur), dtype=np.float32)
        short_words = [(round(i * short_dur / len(toks), 3), w) for i, w in enumerate(toks)]

    def _s(frac):
        return round(short_dur * frac, 3)

    short_scenes = [
        {"i": 0, "start": 0.0, "end": _s(0.16), "archetype": "hero_card", "theme": "cream_dots", "kicker": "DAILY AI CHECK",
         "headline": "FREE AI APP?", "corner_tag": "$0.00", "host_pose": "shocked", "icon": "phone",
         "use_ai_art": True, "art_prompt": "hand placing a glowing smartphone on a wooden desk, clean comic illustration"},
        {"i": 1, "start": _s(0.16), "end": _s(0.30), "archetype": "sunburst_action", "theme": "coral_rays", "kicker": "WAIT A SECOND...",
         "headline": "SAVING CHATS?!", "host_pose": "shocked", "icon": "lock", "badges": ["WAIT A SECOND"],
         "use_ai_art": True, "art_prompt": "hand flipping a laptop screen showing a padlock icon with motion arrows"},
        {"i": 2, "start": _s(0.30), "end": _s(0.45), "archetype": "sunburst_action", "theme": "yellow_rays", "kicker": "THE REALITY",
         "headline": "NO FREE LUNCH", "host_pose": "shrug", "icon": "warning",
         "badges": ["DUDE, REALLY?", "NO WARNING", "NO DEFAULT OFF"]},
        {"i": 3, "start": _s(0.45), "end": _s(0.63), "archetype": "bar_chart", "theme": "graph_paper", "kicker": "THE TRICK",
         "headline": "PRICE ANCHORING",
         "bars": [
             {"label": "STARTER", "value": 20, "display": "20%", "tag": "CHEAP?"},
             {"label": "PRO", "value": 25, "display": "25%", "tag": "HIGH"},
             {"label": "PRIVATE", "value": 30, "display": "30%", "tag": "YIKES"},
         ]},
        {"i": 4, "start": _s(0.63), "end": _s(0.75), "archetype": "spotlight_reveal", "theme": "dark_spotlight", "kicker": "MEANWHILE...",
         "headline": "TINY GRAY OPT-OUT", "secret_pill": "TURN OFF TRAINING", "host_pose": "magnifying"},
        {"i": 5, "start": _s(0.75), "end": _s(0.87), "archetype": "comparison_rule", "theme": "mint_stripes", "kicker": "SIMPLE RULE",
         "headline": "CHECK BEFORE YOU PASTE", "host_pose": "coffee",
         "good_title": "PRIVATE MODE ON", "good_sub": "Zero silent training.",
         "bad_title": "DEFAULT SETTINGS", "bad_sub": "Your chats stay stored.",
         "rule_pill": "URDAILYAI RULE: 10 SECONDS"},
        {"i": 6, "start": _s(0.87), "end": short_dur, "archetype": "cta_outro", "theme": "cream_dots", "kicker": "URDAILYAI",
         "headline": "URDAILYAI", "subline": BRAND_TAGLINE, "cta_like": "if you saw that", "cta_comment": "favorite AI tool"},
    ]
    art.populate_art(short_scenes, out_dir / "comic_art_short", max_images=2, portrait=True)
    short_wav = out_dir / "sample_short_mixed.wav"
    cuts, pops, dings = _collect_sfx_events(short_scenes)
    sf.write(str(short_wav), sfx.mix(short_samples, rate, cuts, pops, dings, bed_gain=0.065 if use_voice else 0.14), rate)
    short_html = out_dir / "sample_short.html"
    short_html.write_text(_build_html(short_scenes, short_words, short_dur, 1080, 1920, portrait=True), encoding="utf-8")
    short_mp4 = _render_html_to_mp4(short_html, short_wav, out_dir / "sample_short.mp4", short_dur, 1080, 1920, fps=24, long_mode=False)

    # --- Sample 16:9 Long-Form Preview ---
    long_text = (
        "Welcome to UrDailyAi's weekly explainer. This week we break down how AI agents work on your phone. "
        "Part one: what actually changed behind the scenes. "
        "New agents can tap buttons and read screens instead of just replying in chat. "
        "Compare the jump from twenty percent reliability to thirty percent fewer failed steps. "
        "Here is the catch hidden in permissions. "
        "Simple rule: grant one permission at a time and test first. "
        "Thanks for watching, hit like, comment your biggest question, and subscribe for weekly deep dives."
    )
    if use_voice:
        long_samples, rate, long_words, long_dur = _synth_preview_audio(long_text, out_dir / "sample_long_voice.wav")
    else:
        rate, long_dur = 24000, 28.0
        toks = long_text.split()
        long_samples = np.zeros(int(rate * long_dur), dtype=np.float32)
        long_words = [(round(i * long_dur / len(toks), 3), w) for i, w in enumerate(toks)]

    def _l(frac):
        return round(long_dur * frac, 3)

    long_scenes = [
        {"i": 0, "start": 0.0, "end": _l(0.16), "archetype": "hero_card", "theme": "cream_dots", "kicker": "WEEKLY AI EXPLAINER",
         "headline": "AI AGENTS ON YOUR PHONE", "corner_tag": "DEEP DIVE", "host_pose": "point", "icon": "rocket",
         "badges": ["HOW THEY WORK", "PRIVACY"], "use_ai_art": True,
         "art_prompt": "friendly futuristic phone screen surrounded by tiny helpful workflow arrows, comic style"},
        {"i": 1, "start": _l(0.16), "end": _l(0.28), "archetype": "chapter_card", "theme": "coral_rays", "kicker": "PART 01",
         "headline": "WHAT ACTUALLY CHANGED", "subline": "From chatbots to screen actors", "badges": ["KEY SHIFT"]},
        {"i": 2, "start": _l(0.28), "end": _l(0.42), "archetype": "sunburst_action", "theme": "yellow_rays", "kicker": "KEY SHIFT",
         "headline": "TAPS, READS & ACTS", "host_pose": "shrug", "icon": "screen",
         "badges": ["NEW ABILITY", "NO COPY-PASTE"]},
        {"i": 3, "start": _l(0.42), "end": _l(0.57), "archetype": "bar_chart", "theme": "graph_paper", "kicker": "BENCHMARK VIEW",
         "headline": "EXAMPLE STEP COMPARISON",
         "bars": [
             {"label": "OLD BOT", "value": 20, "display": "20%", "tag": "CHAT ONLY"},
             {"label": "NEW AGENT", "value": 30, "display": "30%", "tag": "FEWER FAILS"},
         ]},
        {"i": 4, "start": _l(0.57), "end": _l(0.71), "archetype": "spotlight_reveal", "theme": "dark_spotlight", "kicker": "ZOOMING IN...",
         "headline": "THE HIDDEN CATCH", "secret_pill": "FULL ACCESS PROMPT", "host_pose": "magnifying"},
        {"i": 5, "start": _l(0.71), "end": _l(0.85), "archetype": "comparison_rule", "theme": "mint_stripes", "kicker": "WHAT THIS MEANS FOR YOU",
         "headline": "STAY IN CONTROL", "host_pose": "coffee",
         "good_title": "SCOPED ACCESS", "good_sub": "One app, one task at a time.",
         "bad_title": "BLIND AUTO-RUN", "bad_sub": "Never skip review on payments.",
         "rule_pill": "URDAILYAI RULE: TEST FIRST"},
        {"i": 6, "start": _l(0.85), "end": long_dur, "archetype": "cta_outro", "theme": "cream_dots", "kicker": "THANKS FOR WATCHING",
         "headline": "URDAILYAI", "subline": BRAND_TAGLINE, "cta_like": "found it useful", "cta_comment": "your biggest question"},
    ]
    art.populate_art(long_scenes, out_dir / "comic_art_long", max_images=2, portrait=False)
    long_wav = out_dir / "sample_long_mixed.wav"
    cuts, pops, dings = _collect_sfx_events(long_scenes)
    sf.write(str(long_wav), sfx.mix(long_samples, rate, cuts, pops, dings, bed_gain=0.065 if use_voice else 0.14), rate)
    long_html = out_dir / "sample_long.html"
    long_html.write_text(_build_html(long_scenes, long_words, long_dur, 1280, 720, portrait=False), encoding="utf-8")
    long_mp4 = _render_html_to_mp4(long_html, long_wav, out_dir / "sample_long.mp4", long_dur, 1280, 720, fps=24, long_mode=True)

    cover = render_cover("FREE AI?", "Check this setting now", out_dir, badge="AI NEWS", mood="shocked", breaking=False)
    thumb = render_thumbnail("AI AGENTS EXPLAINED SIMPLY", out_dir, badge="WEEKLY AI", breaking=False)
    print("preview pack ready:", short_mp4, long_mp4, cover, thumb)
    return short_mp4, long_mp4, str(cover), str(thumb)
