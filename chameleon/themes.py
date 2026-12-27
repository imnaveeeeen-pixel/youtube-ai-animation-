"""HTML/CSS/SVG visual world builder for Ur Daily AI (Adaptive Chameleon + KAI).

Renders 4 distinct Shorts engines + calmer 16:9 documentary engine:
- dark_investigative : blueprint grid, court/memo highlights, crimson/amber glows
- glass_bento        : aurora slate gradient, frosted glass cards, crisp UI bars
- paper_collage      : warm newsprint paper, masking-tape pills, highlighter swipes
- neo_comic          : cream/coral/sky dot-grid, bold ink outlines, hard shadows
- doc_16x9           : calm 1920x1080 widescreen documentary with chapter strip

All 16 visual components are fully self-contained (zero CDN calls, zero stock photos,
zero external assets) and animate deterministically via window.__seek(t, talk).
"""
import html
import json
import math

from . import host


def _esc(s):
    return html.escape(str(s or ""))


def _icon_svg(kind, color="#1EC48E", stroke="#141619"):
    """12 crisp domain vector icons for visual beats & custom_diagram fallbacks."""
    s = stroke
    c = color
    paths = {
        "gavel": f'<rect x="18" y="20" width="40" height="18" rx="4" transform="rotate(-35 38 29)" fill="{c}" stroke="{s}" stroke-width="4"/><line x1="40" y1="36" x2="68" y2="64" stroke="{s}" stroke-width="7" stroke-linecap="round"/><rect x="16" y="64" width="42" height="10" rx="4" fill="{s}"/>',
        "scale": f'<line x1="42" y1="14" x2="42" y2="68" stroke="{s}" stroke-width="5" stroke-linecap="round"/><line x1="16" y1="26" x2="68" y2="26" stroke="{s}" stroke-width="5" stroke-linecap="round"/><path d="M18 26 L10 48 L26 48 Z" fill="{c}" stroke="{s}" stroke-width="3.5"/><path d="M66 26 L58 48 L74 48 Z" fill="{c}" stroke="{s}" stroke-width="3.5"/><rect x="26" y="66" width="32" height="8" rx="4" fill="{s}"/>',
        "alert": f'<path d="M42 12 L74 68 L10 68 Z" fill="{c}" stroke="{s}" stroke-width="4.5" stroke-linejoin="round"/><line x1="42" y1="30" x2="42" y2="49" stroke="{s}" stroke-width="6" stroke-linecap="round"/><circle cx="42" cy="59" r="4" fill="{s}"/>',
        "lock": f'<path d="M26 38 V26 A16 16 0 0 1 58 26 V38" fill="none" stroke="{s}" stroke-width="6"/><rect x="18" y="36" width="48" height="36" rx="8" fill="{c}" stroke="{s}" stroke-width="4.5"/><circle cx="42" cy="54" r="5" fill="{s}"/>',
        "shield": f'<path d="M42 10 L70 22 V44 C70 60 56 71 42 76 C28 71 14 60 14 44 V22 Z" fill="{c}" stroke="{s}" stroke-width="4.5" stroke-linejoin="round"/><path d="M30 43 L39 52 L56 34" fill="none" stroke="{s}" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/>',
        "cpu": f'<rect x="22" y="22" width="40" height="40" rx="8" fill="{c}" stroke="{s}" stroke-width="4.5"/><rect x="33" y="33" width="18" height="18" rx="3" fill="{s}"/><path d="M30 10 V22 M42 10 V22 M54 10 V22 M30 62 V74 M42 62 V74 M54 62 V74 M10 30 H22 M10 42 H22 M10 54 H22 M62 30 H74 M62 42 H74 M62 54 H74" stroke="{s}" stroke-width="4.5" stroke-linecap="round"/>',
        "server": f'<rect x="14" y="14" width="56" height="18" rx="5" fill="{c}" stroke="{s}" stroke-width="4"/><rect x="14" y="35" width="56" height="18" rx="5" fill="{c}" opacity="0.82" stroke="{s}" stroke-width="4"/><rect x="14" y="56" width="56" height="18" rx="5" fill="{c}" opacity="0.65" stroke="{s}" stroke-width="4"/><circle cx="26" cy="23" r="3" fill="{s}"/><circle cx="26" cy="44" r="3" fill="{s}"/><circle cx="26" cy="65" r="3" fill="{s}"/>',
        "brain": f'<circle cx="32" cy="34" r="16" fill="{c}" stroke="{s}" stroke-width="4"/><circle cx="52" cy="34" r="16" fill="{c}" stroke="{s}" stroke-width="4"/><circle cx="34" cy="52" r="14" fill="{c}" stroke="{s}" stroke-width="4"/><circle cx="50" cy="52" r="14" fill="{c}" stroke="{s}" stroke-width="4"/><path d="M42 18 V66" stroke="{s}" stroke-width="4"/>',
        "chat": f'<rect x="12" y="16" width="60" height="42" rx="14" fill="{c}" stroke="{s}" stroke-width="4.5"/><path d="M26 58 L20 72 L40 58 Z" fill="{c}" stroke="{s}" stroke-width="4" stroke-linejoin="round"/><line x1="26" y1="33" x2="58" y2="33" stroke="{s}" stroke-width="4.5" stroke-linecap="round"/><line x1="26" y1="45" x2="46" y2="45" stroke="{s}" stroke-width="4.5" stroke-linecap="round"/>',
        "eye": f'<path d="M8 42 Q42 10 76 42 Q42 74 8 42 Z" fill="{c}" stroke="{s}" stroke-width="4.5" stroke-linejoin="round"/><circle cx="42" cy="42" r="12" fill="{s}"/><circle cx="46" cy="38" r="4" fill="#FFF"/>',
        "bolt": f'<polygon points="48,8 18,46 40,46 34,76 66,36 44,36" fill="{c}" stroke="{s}" stroke-width="4.5" stroke-linejoin="round"/>',
        "compass": f'<circle cx="42" cy="42" r="30" fill="{c}" stroke="{s}" stroke-width="4.5"/><polygon points="42,20 50,42 42,64 34,42" fill="{s}"/>',
    }
    inner = paths.get(kind, paths["compass"])
    return f'<svg class="beat-icon" viewBox="0 0 84 84">{inner}</svg>'


def _render_component(beat, pal, engine, is_long):
    comp = beat.get("component", "headline_slam")
    kicker = _esc(beat.get("kicker", "AI BRIEF"))
    headline = _esc(beat.get("headline", ""))
    subline = _esc(beat.get("subline", ""))
    badge = _esc(beat.get("badge", ""))
    accent = pal["accent"]
    accent2 = pal["accent2"]
    dark = engine in ("dark_investigative", "glass_bento", "doc_16x9")
    icon_stroke = "#0B1220" if dark else "#141619"
    icon_html = _icon_svg(beat.get("icon", "compass"), color=accent if engine != "dark_investigative" else accent2, stroke=icon_stroke)
    badge_html = f'<span class="chip accent2 rv" data-d="0.22">{badge}</span>' if badge else ""

    head_block = (
        f'<div class="b-head">'
        f'<div class="kicker-row"><span class="kicker rv" data-d="0.04">{kicker}</span>{badge_html}</div>'
        f'<h1 class="headline rv" data-d="0.09">{headline}</h1>'
        f'</div>'
    )

    if comp == "headline_slam":
        return f'''
        <div class="comp comp-slam">
          <div class="kicker-row"><span class="kicker rv" data-d="0.02">{kicker}</span>{badge_html}</div>
          <h1 class="slam-title rv" data-d="0.06">{headline}</h1>
          <div class="slam-rule rv-scale" data-d="0.16"></div>
          <p class="subline rv" data-d="0.20">{subline}</p>
        </div>'''

    if comp == "doc_highlight":
        tag = _esc(beat.get("doc_tag", "RECORD FILE"))
        excerpt = _esc(beat.get("doc_excerpt") or beat.get("subline") or beat.get("narration", "")[:125])
        return f'''
        {head_block}
        <div class="comp panel doc-card rv" data-d="0.14">
          <div class="doc-top"><span class="doc-dot"></span><span>{tag}</span></div>
          <div class="doc-lines">
            <div class="dline w90"></div>
            <div class="dline w75"></div>
            <div class="doc-quote">
              <span class="hl-wipe" data-d="0.32"></span>
              <span class="doc-quote-txt">{excerpt}</span>
            </div>
            <div class="dline w82"></div>
            <div class="dline w60"></div>
          </div>
          <div class="doc-stamp rv" data-d="0.46">KEY LINE</div>
        </div>'''

    if comp in ("vs_split", "myth_bust"):
        lt = _esc(beat.get("left_title", "MYTH" if comp == "myth_bust" else "BEFORE"))
        lb = _esc(beat.get("left_body", ""))
        rt = _esc(beat.get("right_title", "REALITY" if comp == "myth_bust" else "NOW"))
        rb = _esc(beat.get("right_body", ""))
        cls_l = "split-box bad rv" + (" strike" if comp == "myth_bust" else "")
        return f'''
        {head_block}
        <div class="comp split-grid">
          <div class="panel {cls_l}" data-d="0.14">
            <div class="split-tag">{"✕ " if comp == "myth_bust" else ""}{lt}</div>
            <div class="split-txt">{lb}</div>
          </div>
          <div class="vs-pill rv-scale" data-d="0.24">{"→" if comp == "myth_bust" else "VS"}</div>
          <div class="panel split-box good rv" data-d="0.30">
            <div class="split-tag">✓ {rt}</div>
            <div class="split-txt">{rb}</div>
          </div>
        </div>'''

    if comp == "metric_bars":
        bars = beat.get("bars") or []
        max_v = max((float(b.get("value", 1)) for b in bars), default=1.0) or 1.0
        rows = []
        colors = (accent, accent2, pal["good"])
        for bi, bar in enumerate(bars[:3]):
            pct = max(18, min(98, int(round(float(bar.get("value", 0)) / max_v * 94))))
            rows.append(
                f'<div class="mbar-row rv" data-d="{0.14 + bi * 0.12:.2f}">'
                f'<div class="mbar-top"><span>{_esc(bar.get("label", ""))}</span><strong>{_esc(bar.get("display", ""))}</strong></div>'
                f'<div class="mbar-track"><div class="mbar-fill" data-target="{pct}" data-d="{0.22 + bi * 0.12:.2f}" style="background:{colors[bi % 3]};"></div></div>'
                f'</div>'
            )
        return f'{head_block}<div class="comp panel bars-card">{"".join(rows)}</div>'

    if comp == "big_stat":
        stat = _esc(beat.get("stat_big") or badge or "!")
        slbl = _esc(beat.get("stat_label") or subline[:40])
        return f'''
        {head_block}
        <div class="comp panel stat-card rv-scale" data-d="0.14">
          <div class="stat-num">{stat}</div>
          <div class="stat-lbl">{slbl}</div>
          <div class="stat-sub">{subline}</div>
        </div>'''

    if comp == "flow_chain":
        nodes = [str(x) for x in (beat.get("nodes") or ["INPUT", "MODEL", "IMPACT"])[:4]]
        html_nodes = []
        for ni, nd in enumerate(nodes):
            html_nodes.append(f'<div class="panel flow-node rv" data-d="{0.14 + ni * 0.14:.2f}"><span class="fn-idx">0{ni + 1}</span><span>{_esc(nd)}</span></div>')
            if ni < len(nodes) - 1:
                html_nodes.append(f'<div class="flow-arrow rv" data-d="{0.20 + ni * 0.14:.2f}">{"→" if is_long else "↓"}</div>')
        return f'{head_block}<div class="comp flow-wrap {"row" if is_long else "col"}">{"".join(html_nodes)}</div>'

    if comp == "timeline_steps":
        items = [str(x) for x in (beat.get("items") or ["BEFORE", "SHIFT", "NEXT"])[:4]]
        steps = "".join(
            f'<div class="tstep rv" data-d="{0.14 + ti * 0.14:.2f}"><div class="tdot"></div><div class="panel tbox">{_esc(it)}</div></div>'
            for ti, it in enumerate(items)
        )
        return f'{head_block}<div class="comp timeline-wrap"><div class="tline"></div>{steps}</div>'

    if comp == "quote_focus":
        qt = _esc(beat.get("quote_text") or subline)
        by = _esc(beat.get("quote_by") or "KEY LINE")
        return f'''
        {head_block}
        <div class="comp panel quote-card rv" data-d="0.14">
          <div class="qmark">“</div>
          <p class="qtxt">{qt}</p>
          <div class="qby">— {by}</div>
        </div>'''

    if comp == "risk_meter":
        pct = max(10, min(98, int(beat.get("meter_pct", 76))))
        mlbl = _esc(beat.get("meter_label", "RISK LEVEL"))
        # Semicircle arc length ~ 251.3
        dash_len = 251.3
        return f'''
        {head_block}
        <div class="comp panel meter-card rv" data-d="0.14">
          <svg class="meter-svg" viewBox="0 0 220 130">
            <path d="M22 112 A88 88 0 0 1 198 112" fill="none" stroke="rgba(148,163,184,0.25)" stroke-width="18" stroke-linecap="round"/>
            <path class="meter-arc" data-target="{pct}" data-len="{dash_len}" d="M22 112 A88 88 0 0 1 198 112" fill="none" stroke="{accent}" stroke-width="18" stroke-linecap="round" stroke-dasharray="{dash_len}" stroke-dashoffset="{dash_len}"/>
          </svg>
          <div class="meter-lbl">{mlbl}</div>
        </div>'''

    if comp == "layer_stack":
        items = [str(x) for x in (beat.get("items") or ["SURFACE", "MODEL LAYER", "OUTCOME"])[:3]]
        layers = "".join(
            f'<div class="panel layer-slab l{li} rv" data-d="{0.14 + li * 0.14:.2f}"><span>L{li + 1}</span><strong>{_esc(it)}</strong></div>'
            for li, it in enumerate(items)
        )
        return f'{head_block}<div class="comp stack-wrap">{layers}</div>'

    if comp == "checklist_grid":
        items = [str(x) for x in (beat.get("items") or [subline[:48], "Check the proof"])[:4]]
        rows = "".join(
            f'<div class="panel check-row rv" data-d="{0.14 + ci * 0.13:.2f}"><span class="ck-dot">{ci + 1}</span><span>{_esc(it)}</span></div>'
            for ci, it in enumerate(items)
        )
        return f'{head_block}<div class="comp check-wrap">{rows}</div>'

    if comp == "terminal_code":
        lines = [str(x) for x in (beat.get("code_lines") or ["> INPUT: prompt", "· MODEL: predicting", "! CHECK: verify"])[:4]]
        body = "".join(f'<div class="term-ln rv" data-d="{0.16 + li * 0.13:.2f}">{_esc(ln)}</div>' for li, ln in enumerate(lines))
        return f'''
        {head_block}
        <div class="comp term-card rv" data-d="0.12">
          <div class="term-bar"><i></i><i></i><i></i><span>LIVE TRACE</span></div>
          <div class="term-body">{body}</div>
        </div>'''

    if comp == "spot_reveal":
        detail = _esc(beat.get("subline") or beat.get("doc_excerpt") or beat.get("narration", "")[:115])
        return f'''
        {head_block}
        <div class="comp panel spot-card rv-scale" data-d="0.14">
          <div class="spot-beam"></div>
          <div class="spot-icon">{icon_html}</div>
          <div class="spot-txt">{detail}</div>
          <div class="spot-tag rv" data-d="0.32">{badge or "UNCOVERED"}</div>
        </div>'''

    if comp == "verdict_loop":
        answer = _esc(beat.get("subline") or beat.get("narration", "")[:125])
        return f'''
        <div class="comp verdict-wrap">
          <div class="kicker-row"><span class="kicker good rv" data-d="0.04">FINAL ANSWER</span><span class="chip accent2 rv" data-d="0.16">↻ LOOP</span></div>
          <h1 class="slam-title rv" data-d="0.08">{headline}</h1>
          <div class="panel verdict-card rv-scale" data-d="0.18">
            <div class="vcheck">✓</div>
            <p class="vtxt">{answer}</p>
          </div>
        </div>'''

    # custom_diagram: bespoke script-specific SVG metaphor (or crisp icon card fallback)
    csvg = beat.get("custom_svg") or ""
    art = csvg if csvg.startswith("<svg") else f'<div class="fallback-icon">{icon_html}</div>'
    return f'''
    {head_block}
    <div class="comp panel diag-card rv" data-d="0.14">
      {art}
      <div class="diag-sub">{subline}</div>
    </div>'''


def _base_css(W, H, pal, engine, is_long):
    bg, bg2, card = pal["bg"], pal["bg2"], pal["card"]
    ink, muted, accent, accent2, good, line = pal["ink"], pal["muted"], pal["accent"], pal["accent2"], pal["good"], pal["line"]
    dark = engine in ("dark_investigative", "glass_bento", "doc_16x9")

    # Distinct canvas textures per Chameleon visual world!
    if engine == "dark_investigative":
        bg_css = f"""
          background:
            radial-gradient(circle at 80% 18%, {accent}22 0%, transparent 45%),
            radial-gradient(circle at 18% 82%, {accent2}18 0%, transparent 45%),
            linear-gradient({line} 1px, transparent 1px),
            linear-gradient(90deg, {line} 1px, transparent 1px),
            linear-gradient(160deg, {bg} 0%, {bg2} 100%);
          background-size: 100% 100%, 100% 100%, 44px 44px, 44px 44px, 100% 100%;
        """
        panel_css = f"background:{card}; border:2px solid {line}; box-shadow: 0 22px 50px rgba(0,0,0,0.48); border-radius:20px;"
        kicker_css = f"background:{accent}24; color:{accent}; border:1.5px solid {accent}; border-radius:8px;"
        title_font = "'Archivo Black','Liberation Sans','DejaVu Sans',sans-serif"
    elif engine == "glass_bento":
        bg_css = f"""
          background:
            radial-gradient(circle at 16% 20%, {accent}2B 0%, transparent 46%),
            radial-gradient(circle at 86% 74%, {accent2}26 0%, transparent 48%),
            linear-gradient(145deg, {bg} 0%, {bg2} 100%);
        """
        panel_css = f"background:{card}; border:1.5px solid {line}; box-shadow: inset 0 1px 0 rgba(255,255,255,0.12), 0 24px 60px rgba(0,0,0,0.42); border-radius:28px;"
        kicker_css = f"background:rgba(255,255,255,0.09); color:{accent}; border:1.5px solid {accent}88; border-radius:999px;"
        title_font = "'Liberation Sans','DejaVu Sans',sans-serif"
    elif engine == "paper_collage":
        bg_css = f"""
          background:
            radial-gradient(rgba(20,22,25,0.06) 1px, transparent 1px),
            linear-gradient(180deg, {bg} 0%, {bg2} 100%);
          background-size: 10px 10px, 100% 100%;
        """
        panel_css = f"background:{card}; border:3px solid {ink}; box-shadow: 8px 10px 0px rgba(20,22,25,0.18); border-radius:6px;"
        kicker_css = f"background:{accent}; color:#FFFFFF; border-radius:4px; transform:rotate(-1.5deg);"
        title_font = "'Archivo Black','Liberation Serif','DejaVu Serif',serif"
    elif engine == "neo_comic":
        bg_css = f"""
          background:
            radial-gradient(rgba(20,22,25,0.12) 2px, transparent 2px),
            linear-gradient(160deg, {bg} 0%, {bg2} 100%);
          background-size: 28px 28px, 100% 100%;
        """
        panel_css = f"background:{card}; border:5px solid #141619; box-shadow: 10px 10px 0px #141619; border-radius:24px;"
        kicker_css = f"background:{accent}; color:#141619; border:3.5px solid #141619; box-shadow:4px 4px 0 #141619; border-radius:999px; transform:rotate(-1.5deg);"
        title_font = "'Archivo Black','Liberation Sans','DejaVu Sans',sans-serif"
    else:  # doc_16x9
        bg_css = f"""
          background:
            radial-gradient(circle at 82% 20%, {accent}1B 0%, transparent 45%),
            linear-gradient(135deg, {bg} 0%, {bg2} 100%);
        """
        panel_css = f"background:{card}; border:1.5px solid {line}; box-shadow: 0 24px 64px rgba(0,0,0,0.44); border-radius:24px;"
        kicker_css = f"background:{accent}22; color:{accent}; border:1.5px solid {accent}88; border-radius:999px;"
        title_font = "'Archivo Black','Liberation Sans','DejaVu Sans',sans-serif"

    pad_x = 68 if not is_long else 86
    head_sz = 64 if not is_long else 54
    slam_sz = 82 if not is_long else 68
    cap_bg = "rgba(10,14,24,0.82)" if dark else "#141619"

    return f"""
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: {W}px; height: {H}px; overflow: hidden;
      font-family: 'Liberation Sans', 'DejaVu Sans', system-ui, sans-serif;
      color: {ink};
      {bg_css}
    }}
    .progress-track {{ position: fixed; top: 0; left: 0; width: 100%; height: {"10px" if not is_long else "7px"}; background: rgba(128,128,128,0.22); z-index: 50; }}
    .progress-fill {{ height: 100%; width: 0%; background: linear-gradient(90deg, {accent}, {accent2}); }}
    .brand-bar {{
      position: fixed; top: {"38px" if not is_long else "28px"}; left: {pad_x}px; right: {pad_x}px;
      display: flex; justify-content: space-between; align-items: center; z-index: 40;
    }}
    .brand-pill {{
      font-weight: 900; font-size: {"24px" if not is_long else "20px"}; letter-spacing: 2px;
      padding: {"10px 22px" if not is_long else "8px 18px"};
      {"background:#141619; color:#FFF; border:3px solid #141619;" if engine == "paper_collage" else f"background:{card}; color:{ink}; border:3px solid {'#141619' if not dark else line};"}
      border-radius: {"999px" if engine != "paper_collage" else "4px"};
      {"box-shadow: 4px 4px 0 #141619;" if engine == "neo_comic" else ""}
    }}
    .meta-tag {{
      font-size: {"20px" if not is_long else "18px"}; font-weight: 800; letter-spacing: 1.8px; color: {muted};
      text-transform: uppercase;
    }}
    .scene {{
      position: fixed; inset: 0;
      display: none;
      opacity: 0;
    }}
    .scene.active {{ display: block; opacity: 1; }}
    .stage {{
      position: absolute;
      {"top: 120px; left: 64px; right: 64px; bottom: 720px;" if not is_long else "top: 100px; left: 86px; width: 1120px; bottom: 168px;"}
      display: flex; flex-direction: column; justify-content: center; gap: {"28px" if not is_long else "24px"};
    }}
    .stage.wide {{ width: {"auto" if not is_long else "1748px"}; }}
    .b-head {{ display: flex; flex-direction: column; gap: 16px; }}
    .kicker-row {{ display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }}
    .kicker {{
      display: inline-block; font-weight: 900; font-size: {"22px" if not is_long else "18px"};
      letter-spacing: 2px; padding: {"8px 20px" if not is_long else "6px 16px"}; text-transform: uppercase;
      {kicker_css}
    }}
    .kicker.good {{ background: {good}; color: #0B1220; border-color: {good}; }}
    .chip.accent2 {{
      display: inline-block; font-weight: 900; font-size: {"21px" if not is_long else "17px"}; letter-spacing: 1px;
      padding: 7px 16px; border-radius: 999px; background: {accent2}; color: #141619;
      {"border:3px solid #141619; box-shadow:3px 3px 0 #141619;" if engine == "neo_comic" else ""}
    }}
    .headline {{
      font-family: {title_font}; font-size: {head_sz}px; line-height: 1.04; letter-spacing: -1px;
      text-transform: uppercase;
    }}
    .slam-title {{
      font-family: {title_font}; font-size: {slam_sz}px; line-height: 1.0; letter-spacing: -1.5px;
      text-transform: uppercase;
    }}
    .slam-rule {{ width: 220px; height: 10px; background: {accent}; border-radius: 999px; }}
    .subline {{ font-size: {"34px" if not is_long else "28px"}; line-height: 1.32; color: {muted}; font-weight: 600; }}
    .panel {{ {panel_css} padding: {"34px" if not is_long else "30px"}; position: relative; overflow: hidden; }}
    .comp-slam {{ display: flex; flex-direction: column; gap: 22px; }}

    /* doc_highlight */
    .doc-card {{ transform: rotate(-1.2deg); background: #FAF7F0; color: #141619; border: 3px solid #141619; }}
    .doc-top {{ display: flex; align-items: center; gap: 10px; font-weight: 900; font-size: 20px; letter-spacing: 2px; color: #4B5563; margin-bottom: 22px; }}
    .doc-dot {{ width: 12px; height: 12px; border-radius: 50%; background: {accent}; }}
    .dline {{ height: 14px; border-radius: 6px; background: rgba(20,22,25,0.12); margin-bottom: 14px; }}
    .dline.w90 {{ width: 92%; }} .dline.w82 {{ width: 82%; }} .dline.w75 {{ width: 75%; }} .dline.w60 {{ width: 60%; }}
    .doc-quote {{ position: relative; padding: 14px 16px; margin: 18px 0; }}
    .hl-wipe {{ position: absolute; left: 0; top: 4px; bottom: 4px; width: 0%; background: {accent2}; opacity: 0.72; border-radius: 6px; }}
    .doc-quote-txt {{ position: relative; font-size: {"34px" if not is_long else "30px"}; font-weight: 900; line-height: 1.25; color: #141619; }}
    .doc-stamp {{ position: absolute; top: 24px; right: 24px; padding: 6px 14px; border: 4px solid {accent}; color: {accent}; font-weight: 900; font-size: 19px; letter-spacing: 1.5px; transform: rotate(9deg); border-radius: 6px; }}

    /* vs_split & myth_bust */
    .split-grid {{ display: flex; flex-direction: {"row" if is_long else "column"}; align-items: stretch; gap: 18px; position: relative; }}
    .split-box {{ flex: 1; display: flex; flex-direction: column; gap: 12px; }}
    .split-box.bad {{ border-color: {accent}; opacity: 0.9; }}
    .split-box.good {{ border-color: {good}; }}
    .split-box.strike .split-txt {{ text-decoration: line-through; text-decoration-color: {accent}; text-decoration-thickness: 5px; opacity: 0.72; }}
    .split-tag {{ font-weight: 900; font-size: 22px; letter-spacing: 1.5px; color: {accent}; }}
    .split-box.good .split-tag {{ color: {good}; }}
    .split-txt {{ font-size: {"32px" if not is_long else "28px"}; font-weight: 800; line-height: 1.25; }}
    .vs-pill {{ align-self: center; background: {accent2}; color: #141619; font-weight: 900; font-size: 28px; padding: 10px 22px; border-radius: 999px; border: 3px solid #141619; }}

    /* metric_bars */
    .bars-card {{ display: flex; flex-direction: column; gap: 24px; }}
    .mbar-top {{ display: flex; justify-content: space-between; font-weight: 900; font-size: 26px; margin-bottom: 10px; }}
    .mbar-track {{ height: 34px; border-radius: 999px; background: rgba(148,163,184,0.22); overflow: hidden; }}
    .mbar-fill {{ height: 100%; width: 0%; border-radius: 999px; }}

    /* big_stat */
    .stat-card {{ text-align: center; padding: 48px 34px; }}
    .stat-num {{ font-family: {title_font}; font-size: {"148px" if not is_long else "132px"}; line-height: 0.98; color: {accent}; }}
    .stat-lbl {{ font-size: 32px; font-weight: 900; letter-spacing: 1.5px; margin-top: 12px; text-transform: uppercase; }}
    .stat-sub {{ font-size: 25px; color: {muted}; margin-top: 14px; line-height: 1.3; }}

    /* flow_chain */
    .flow-wrap {{ display: flex; align-items: center; gap: 16px; }}
    .flow-wrap.col {{ flex-direction: column; align-items: stretch; }}
    .flow-wrap.row {{ flex-direction: row; }}
    .flow-node {{ display: flex; align-items: center; gap: 16px; padding: 24px 28px; font-size: {"30px" if not is_long else "24px"}; font-weight: 900; flex: 1; }}
    .fn-idx {{ background: {accent}; color: #0B1220; font-size: 20px; padding: 6px 12px; border-radius: 8px; }}
    .flow-arrow {{ font-size: 40px; font-weight: 900; color: {accent2}; text-align: center; }}

    /* timeline */
    .timeline-wrap {{ display: flex; flex-direction: column; gap: 18px; position: relative; padding-left: 36px; }}
    .tline {{ position: absolute; left: 12px; top: 14px; bottom: 14px; width: 6px; background: {accent}; border-radius: 3px; }}
    .tstep {{ position: relative; display: flex; align-items: center; }}
    .tdot {{ position: absolute; left: -33px; width: 24px; height: 24px; border-radius: 50%; background: {accent2}; border: 4px solid {ink}; }}
    .tbox {{ flex: 1; padding: 22px 26px; font-size: 29px; font-weight: 800; }}

    /* quote_focus */
    .quote-card {{ padding: 42px; }}
    .qmark {{ font-family: Georgia, serif; font-size: 110px; line-height: 0.6; color: {accent}; }}
    .qtxt {{ font-size: {"36px" if not is_long else "32px"}; font-weight: 800; line-height: 1.28; margin-top: 12px; }}
    .qby {{ font-size: 22px; font-weight: 900; letter-spacing: 2px; color: {accent2}; margin-top: 18px; }}

    /* risk_meter */
    .meter-card {{ display: flex; flex-direction: column; align-items: center; gap: 14px; padding: 36px; }}
    .meter-svg {{ width: {"420px" if not is_long else "380px"}; height: auto; }}
    .meter-lbl {{ font-size: 32px; font-weight: 900; letter-spacing: 2px; text-transform: uppercase; }}

    /* layer_stack */
    .stack-wrap {{ display: flex; flex-direction: column; gap: 16px; }}
    .layer-slab {{ display: flex; align-items: center; gap: 20px; font-size: 30px; font-weight: 900; padding: 26px 30px; }}
    .layer-slab span {{ background: {accent}; color: #0B1220; padding: 6px 14px; border-radius: 8px; font-size: 22px; }}
    .layer-slab.l1 {{ margin-left: 26px; }} .layer-slab.l2 {{ margin-left: 52px; border-color: {accent2}; }}

    /* checklist */
    .check-wrap {{ display: flex; flex-direction: column; gap: 14px; }}
    .check-row {{ display: flex; align-items: center; gap: 18px; font-size: 29px; font-weight: 800; padding: 22px 26px; }}
    .ck-dot {{ min-width: 42px; height: 42px; border-radius: 12px; background: {good}; color: #0B1220; display: flex; align-items: center; justify-content: center; font-weight: 900; }}

    /* terminal */
    .term-card {{ background: #0B1120; border: 2px solid {accent}; border-radius: 18px; overflow: hidden; box-shadow: 0 22px 48px rgba(0,0,0,0.45); }}
    .term-bar {{ background: #1E293B; padding: 14px 20px; display: flex; align-items: center; gap: 10px; font-weight: 800; font-size: 18px; color: #94A3B8; letter-spacing: 1.5px; }}
    .term-bar i {{ width: 13px; height: 13px; border-radius: 50%; background: {accent}; display: inline-block; }}
    .term-bar i:nth-child(2) {{ background: {accent2}; }}
    .term-bar i:nth-child(3) {{ background: {good}; }}
    .term-body {{ padding: 28px; font-family: 'DejaVu Sans Mono', monospace; font-size: 26px; line-height: 1.55; color: #E2E8F0; }}
    .term-ln:first-child {{ color: {accent}; font-weight: 700; }}

    /* spot_reveal */
    .spot-card {{ display: flex; flex-direction: column; align-items: center; text-align: center; gap: 22px; padding: 44px 36px; }}
    .spot-icon .beat-icon {{ width: 128px; height: 128px; }}
    .spot-txt {{ font-size: {"34px" if not is_long else "30px"}; font-weight: 800; line-height: 1.28; }}
    .spot-tag {{ background: {accent}; color: #0B1220; font-weight: 900; font-size: 22px; letter-spacing: 2px; padding: 8px 22px; border-radius: 999px; }}

    /* custom_diagram */
    .diag-card {{ display: flex; flex-direction: column; align-items: center; gap: 18px; padding: 30px; }}
    .custom-svg-art {{ width: 100%; max-height: {"360px" if not is_long else "320px"}; height: auto; }}
    .fallback-icon .beat-icon {{ width: 148px; height: 148px; }}
    .diag-sub {{ font-size: 26px; color: {muted}; text-align: center; font-weight: 700; line-height: 1.3; }}

    /* verdict_loop */
    .verdict-wrap {{ display: flex; flex-direction: column; gap: 22px; }}
    .verdict-card {{ display: flex; align-items: center; gap: 24px; border: 4px solid {good}; padding: 36px; }}
    .vcheck {{ min-width: 78px; height: 78px; border-radius: 22px; background: {good}; color: #0B1220; font-size: 46px; font-weight: 900; display: flex; align-items: center; justify-content: center; }}
    .vtxt {{ font-size: {"34px" if not is_long else "30px"}; font-weight: 900; line-height: 1.28; }}

    /* Host KAI placement — diverse framing modes including inset circle cam & full-bleed off-stage */
    .host-slot {{ position: fixed; z-index: 30; pointer-events: none; }}
    .host-slot.short-bottom_center {{ width: 370px; height: 395px; left: 50%; transform: translateX(-50%); bottom: 326px; }}
    .host-slot.short-left {{ width: 360px; height: 384px; left: 56px; bottom: 326px; }}
    .host-slot.short-right {{ width: 360px; height: 384px; right: 56px; bottom: 326px; }}
    .host-slot.short-corner_pip {{ width: 290px; height: 310px; right: 58px; bottom: 336px; }}
    .host-slot.short-inset_cam {{
      width: 248px; height: 248px; right: 64px; bottom: 344px;
      border-radius: 50%; overflow: hidden;
      background: {card}; border: 5px solid {accent};
      box-shadow: 0 18px 40px rgba(0,0,0,0.38); padding: 14px 10px 0;
    }}
    .host-slot.short-hidden_full {{ display: none; }}
    .host-slot.long-right {{ width: 490px; height: 520px; right: 86px; bottom: 142px; }}
    .host-slot.long-left {{ width: 490px; height: 520px; right: 86px; bottom: 142px; }}
    .host-slot.long-corner_pip {{ width: 310px; height: 330px; right: 64px; bottom: 126px; }}
    .host-slot.long-inset_cam {{
      width: 260px; height: 260px; right: 76px; bottom: 140px;
      border-radius: 50%; overflow: hidden;
      background: {card}; border: 5px solid {accent};
      box-shadow: 0 18px 42px rgba(0,0,0,0.42); padding: 16px 12px 0;
    }}
    .host-slot.long-hidden_full {{ display: none; }}
    .kai-svg {{ width: 100%; height: 100%; display: block; }}

    /* Per-beat silhouette variation & background motifs */
    .stage.mode-full_bleed {{ {"bottom: 370px; top: 150px;" if not is_long else "width: 1748px; left: 86px; right: 86px; bottom: 140px;"} }}
    .stage.mode-editorial_split {{ {"top: 150px; bottom: 700px; left: 76px; right: 76px;" if not is_long else "top: 100px; left: 86px; width: 1120px; bottom: 168px;"} }}
    .scene-motif {{ position: fixed; inset: 0; pointer-events: none; z-index: 1; opacity: 0.48; }}
    .scene-motif.motif-diag {{ background-image: repeating-linear-gradient(-45deg, {line} 0px, {line} 2px, transparent 2px, transparent 26px); }}
    .scene-motif.motif-dots {{ background-image: radial-gradient({line} 2.2px, transparent 2.2px); background-size: 32px 32px; }}
    .scene-motif.motif-grid {{ background-image: linear-gradient({line} 1px, transparent 1px), linear-gradient(90deg, {line} 1px, transparent 1px); background-size: 48px 48px; }}
    .scene-motif.motif-rings {{ background-image: radial-gradient(circle at 80% 30%, transparent 110px, {line} 112px, transparent 114px), radial-gradient(circle at 80% 30%, transparent 210px, {line} 212px, transparent 214px); }}
    .scene-motif.motif-glow {{ background-image: radial-gradient(circle at 50% 42%, {accent}26 0%, transparent 56%); }}
    .scene-motif.motif-clean {{ background-image: none; }}
    .stage, .host-slot {{ z-index: 20; }}

    /* Distinct caption treatments per visual world (kills identical-template look!) */
    .captions {{
      position: fixed;
      {"left: 48px; right: 48px; bottom: 230px;" if not is_long else "left: 160px; right: 160px; bottom: 44px;"}
      display: flex; justify-content: center; flex-wrap: {"nowrap" if not is_long else "wrap"}; gap: {"8px 10px" if not is_long else "8px 10px"};
      z-index: 45;
    }}
    .cap-w {{
      font-weight: 900;
      font-size: {"38px" if not is_long else "30px"};
      line-height: 1.1;
      white-space: nowrap;
      padding: {"7px 13px" if not is_long else "4px 10px"};
      border-radius: {"12px" if not is_long else "8px"};
      {"background: transparent; color: #F8FAFC; border-bottom: 4px solid transparent; padding: 4px 8px; border-radius: 0; letter-spacing: 0.5px;" if engine == "dark_investigative" else
       f"background: rgba(15,23,42,0.58); color: #F8FAFC; border: 1.5px solid {line}; border-radius: 14px;" if engine == "glass_bento" else
       "background: #141619; color: #FCFBF7; border-radius: 3px; transform: rotate(-0.6deg);" if engine == "paper_collage" else
       f"background: {cap_bg}; color: #FFFFFF;"}
      text-transform: {"uppercase" if not is_long else "none"};
    }}
    .cap-w.active {{
      {"background: transparent; color: " + accent2 + "; border-bottom: 5px solid " + accent + ";" if engine == "dark_investigative" else
       f"background: {accent}; color: #0B1220; border-color: {accent};" if engine == "glass_bento" else
       f"background: {accent}; color: #FFFFFF; transform: rotate(1.2deg) scale(1.06);" if engine == "paper_collage" else
       f"background: {accent2}; color: #141619; transform: scale(1.08) rotate(-1.5deg);"}
    }}
    """


def build_video_html(beats, words, total, profile, title="", is_long=False):
    """Build one self-contained animated HTML page driven deterministically by window.__seek(t, talk)."""
    W, H = (1920, 1080) if is_long else (1080, 1920)
    engine = profile["engine"]
    pal = profile["palette"]
    meta_label = "DEEP DIVE" if is_long else ("AI NEWS" if profile["story_type"] == "investigative" else "AI BRIEF")

    sections = []
    for idx, beat in enumerate(beats):
        inner = _render_component(beat, pal, engine, is_long)
        layout = beat.get("host_layout", "right")
        host_cls = f"host-slot {'long' if is_long else 'short'}-{layout}"
        pose = beat.get("host_pose", "explain_open")
        kai = host.kai_svg(pose=pose, theme_mode=engine, accent=pal["accent"], accent2=pal["accent2"])
        trans = beat.get("transition", "slide_up")
        smode = beat.get("scene_mode", "standard")
        motif = beat.get("bg_motif", "clean")
        sections.append(
            f'<section class="scene" id="sc-{idx}" data-start="{beat["start"]:.4f}" data-end="{beat["end"]:.4f}" data-trans="{trans}">'
            f'<div class="scene-motif motif-{motif}"></div>'
            f'<div class="stage mode-{smode}">{inner}</div>'
            f'<div class="{host_cls}">{kai}</div>'
            f'</section>'
        )

    words_json = json.dumps([[round(float(t), 4), str(w)] for t, w in words])
    beats_json = json.dumps([
        {"i": i, "start": round(float(b["start"]), 4), "end": round(float(b["end"]), 4), "trans": b.get("transition", "slide_up")}
        for i, b in enumerate(beats)
    ])
    win_size = 3 if not is_long else 8

    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>{_base_css(W, H, pal, engine, is_long)}</style>
</head>
<body>
  <div class="progress-track"><div class="progress-fill" id="pfill"></div></div>
  <div class="brand-bar">
    <div class="brand-pill">URDAILYAI</div>
    <div class="meta-tag">{_esc(meta_label)}</div>
  </div>
  {"".join(sections)}
  <div class="captions" id="caps"></div>
<script>
const WORDS = {words_json};
const BEATS = {beats_json};
const TOTAL = {max(float(total), 0.5):.4f};
const WIN = {win_size};

function easeOut(x) {{
  x = Math.max(0, Math.min(1, x));
  return 1 - Math.pow(1 - x, 3);
}}

function findBeat(t) {{
  for (let i = BEATS.length - 1; i >= 0; i--) {{
    if (t >= BEATS[i].start) return i;
  }}
  return 0;
}}

function findWord(t) {{
  let lo = 0, hi = WORDS.length - 1, ans = 0;
  while (lo <= hi) {{
    const mid = (lo + hi) >> 1;
    if (WORDS[mid][0] <= t) {{ ans = mid; lo = mid + 1; }}
    else hi = mid - 1;
  }}
  return ans;
}}

let lastBeat = -1;
let lastCapKey = "";

window.__seek = function(t, talk) {{
  t = Math.max(0, Math.min(TOTAL, Number(t) || 0));
  talk = Math.max(0, Math.min(1, Number(talk) || 0));
  document.getElementById("pfill").style.width = ((t / TOTAL) * 100).toFixed(2) + "%";

  const bi = findBeat(t);
  const b = BEATS[bi];
  const since = Math.max(0, t - b.start);

  if (bi !== lastBeat) {{
    document.querySelectorAll(".scene").forEach((el, idx) => {{
      el.classList.toggle("active", idx === bi);
    }});
    lastBeat = bi;
  }}

  const sc = document.getElementById("sc-" + bi);
  if (sc) {{
    // Transition enter motion
    const tr = b.trans || "slide_up";
    const ek = easeOut(since / 0.28);
    let tf = "none";
    if (ek < 1) {{
      if (tr === "zoom_punch") tf = `scale(${{(1.08 - 0.08 * ek).toFixed(4)}})`;
      else if (tr === "wipe_left") tf = `translateX(${{((1 - ek) * 55).toFixed(1)}}px)`;
      else if (tr === "snap_tilt") tf = `rotate(${{((1 - ek) * -1.8).toFixed(2)}}deg) scale(${{(0.96 + 0.04 * ek).toFixed(4)}})`;
      else if (tr === "fade_scale") tf = `scale(${{(0.95 + 0.05 * ek).toFixed(4)}})`;
      else tf = `translateY(${{((1 - ek) * 38).toFixed(1)}}px)`;
    }}
    const stage = sc.querySelector(".stage");
    if (stage) stage.style.transform = tf;

    // Progressive element reveals (snappy 0.18s settle for crisp Shorts pacing)
    sc.querySelectorAll(".rv").forEach(el => {{
      const d = parseFloat(el.dataset.d || "0");
      const k = easeOut((since - d) / 0.18);
      el.style.opacity = k.toFixed(3);
      el.style.transform = `translateY(${{((1 - k) * 20).toFixed(1)}}px)`;
    }});
    sc.querySelectorAll(".rv-scale").forEach(el => {{
      const d = parseFloat(el.dataset.d || "0");
      const k = easeOut((since - d) / 0.30);
      el.style.opacity = k.toFixed(3);
      el.style.transform = `scale(${{(0.84 + 0.16 * k).toFixed(4)}})`;
    }});
    sc.querySelectorAll(".mbar-fill").forEach(el => {{
      const d = parseFloat(el.dataset.d || "0");
      const target = parseFloat(el.dataset.target || "50");
      const k = easeOut((since - d) / 0.55);
      el.style.width = (target * k).toFixed(2) + "%";
    }});
    sc.querySelectorAll(".hl-wipe").forEach(el => {{
      const d = parseFloat(el.dataset.d || "0.25");
      const k = easeOut((since - d) / 0.48);
      el.style.width = (100 * k).toFixed(2) + "%";
    }});
    sc.querySelectorAll(".meter-arc").forEach(el => {{
      const target = parseFloat(el.dataset.target || "70") / 100;
      const len = parseFloat(el.dataset.len || "251.3");
      const k = easeOut((since - 0.18) / 0.72);
      el.setAttribute("stroke-dashoffset", (len * (1 - target * k)).toFixed(2));
    }});

    // KAI deterministic breathing, blink & lip-sync mouth
    const bob = sc.querySelector(".kai-bob");
    if (bob) {{
      const by = Math.sin(t * 3.1) * 3.5 - talk * 3.0;
      bob.setAttribute("transform", `translate(0 ${{by.toFixed(2)}})`);
    }}
    const head = sc.querySelector(".kai-head");
    if (head) {{
      const tilt = Math.sin(t * 1.45) * 1.6;
      head.setAttribute("transform", `rotate(${{tilt.toFixed(2)}} 150 186)`);
    }}
    const blink = (t % 3.25) < 0.11;
    sc.querySelectorAll(".kai-eye-l, .kai-eye-r").forEach(eye => {{
      eye.setAttribute("ry", blink ? "1.1" : (sc.querySelector(".kai-svg")?.dataset.pose === "shock_point" ? "5.2" : "4.5"));
    }});
    const mIdle = sc.querySelector(".kai-mouth-idle");
    const mHalf = sc.querySelector(".kai-mouth-half");
    const mOpen = sc.querySelector(".kai-mouth-open");
    if (mIdle && mHalf && mOpen) {{
      mIdle.style.display = talk < 0.18 ? "block" : "none";
      mHalf.style.display = (talk >= 0.18 && talk < 0.52) ? "block" : "none";
      mOpen.style.display = talk >= 0.52 ? "block" : "none";
    }}
  }}

  // Real WordBoundary karaoke captions
  if (WORDS.length) {{
    const wi = findWord(t);
    const base = Math.floor(wi / WIN) * WIN;
    const key = base + ":" + wi;
    if (key !== lastCapKey) {{
      const caps = document.getElementById("caps");
      let html = "";
      for (let i = base; i < Math.min(base + WIN, WORDS.length); i++) {{
        html += `<span class="cap-w ${{i === wi ? 'active' : ''}}">${{WORDS[i][1].replace(/</g,'&lt;')}}</span>`;
      }}
      caps.innerHTML = html;
      lastCapKey = key;
    }}
  }}
}};

window.__seek(0, 0);
</script>
</body>
</html>"""


def build_cover_html(main_text, sub_text, profile, is_long=False):
    """Matching Chameleon cover (9:16 Short) or Thumbnail (16:9 Long-Form) featuring KAI."""
    W, H = (1280, 720) if is_long else (1080, 1920)
    pal = profile["palette"]
    engine = profile["engine"]
    pose = "shock_point" if profile["story_type"] == "investigative" else "hook_curious"
    kai = host.kai_svg(pose=pose, theme_mode=engine, accent=pal["accent"], accent2=pal["accent2"])
    badge = "DEEP DIVE" if is_long else ("BREAKING AI" if profile["story_type"] == "investigative" else "DAILY AI")
    return f"""<!doctype html>
<html>
<head><meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: {W}px; height: {H}px; overflow: hidden;
    font-family: 'Archivo Black','Liberation Sans','DejaVu Sans',sans-serif;
    background: linear-gradient(155deg, {pal['bg']} 0%, {pal['bg2']} 100%);
    color: {pal['ink']};
    display: flex; align-items: center; justify-content: {"space-between" if is_long else "center"}; gap: {"40px" if is_long else "76px"};
    padding: {"60px 72px" if is_long else "120px 64px 120px"};
    flex-direction: {"row" if is_long else "column"};
  }}
  .left {{ {"width: 63%;" if is_long else "width: 100%; text-align: center;"} display: flex; flex-direction: column; gap: 28px; {"align-items:flex-start;" if is_long else "align-items:center;"} }}
  .badge {{ background: {pal['accent']}; color: #141619; font-size: {"22px" if is_long else "38px"}; padding: {"10px 26px" if is_long else "14px 32px"}; border-radius: 999px; letter-spacing: 2px; border: 4px solid #141619; }}
  .main {{ font-size: {"124px" if is_long else "132px"}; line-height: 0.92; text-transform: uppercase; letter-spacing: -2px; }}
  .sub {{ font-family: 'Liberation Sans','DejaVu Sans',sans-serif; font-weight: 900; font-size: {"54px" if is_long else "54px"}; color: {pal['accent2']}; }}
  .kai {{ width: {"430px" if is_long else "740px"}; height: {"460px" if is_long else "785px"}; }}
  .kai svg {{ width: 100%; height: 100%; }}
</style></head>
<body>
  <div class="left">
    <div class="badge">{_esc(badge)}</div>
    <div class="main">{_esc(main_text)}</div>
    <div class="sub">{_esc(sub_text)}</div>
  </div>
  <div class="kai">{kai}</div>
</body></html>"""
