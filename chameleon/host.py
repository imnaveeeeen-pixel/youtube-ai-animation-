"""Refined animated SVG host for Ur Daily AI: KAI (Minimalist Tech Analyst).

Designed for crisp HTML/CSS/SVG rendering inside Playwright across ALL Adaptive
Chameleon themes (dark_investigative, glass_bento, paper_collage, neo_comic,
and doc_16x9). Supports dynamic lip-sync, eye blinking, 6 expressive poses,
theme-aware accent pin / rim treatment, and subtle breathing transforms.
"""

POSES = (
    "hook_curious",
    "shock_point",
    "skeptical_chin",
    "explain_open",
    "evidence_hold",
    "verdict_confident",
)

EXPRESSIONS = ("curious", "shock", "skeptical", "explain", "serious", "confident")

POSE_DEFAULT_EXPR = {
    "hook_curious": "curious",
    "shock_point": "shock",
    "skeptical_chin": "skeptical",
    "explain_open": "explain",
    "evidence_hold": "serious",
    "verdict_confident": "confident",
}


def _palette_for_theme(theme_mode, accent="#1EC48E", accent2="#FFC933"):
    """Harmonize KAI's outline, sheen, and pin badge with the active visual world."""
    if theme_mode == "dark_investigative":
        return dict(
            stroke="#080C14",
            jacket="#1D4B5C",
            jacket_sh="#133340",
            jacket_hi="#2B677D",
            shirt="#ECE8DF",
            hair="#1A2230",
            hair_hi="#3B4961",
            skin="#E8BA96",
            skin_sh="#C99672",
            glass_fill="rgba(255,201,51,0.10)",
            rim="rgba(255,201,51,0.22)",
            pin=accent,
            prop_bg="#0F172A",
            prop_border=accent2,
            shadow="none",
        )
    if theme_mode == "glass_bento":
        return dict(
            stroke="#0B1220",
            jacket="#1D5166",
            jacket_sh="#143A4A",
            jacket_hi="#2E748F",
            shirt="#F1F5F9",
            hair="#182233",
            hair_hi="#3F526E",
            skin="#E9BC99",
            skin_sh="#CB9A76",
            glass_fill="rgba(34,211,238,0.14)",
            rim="rgba(34,211,238,0.28)",
            pin=accent,
            prop_bg="#0F172A",
            prop_border=accent,
            shadow="drop-shadow(0 14px 28px rgba(0,0,0,0.42))",
        )
    if theme_mode == "paper_collage":
        return dict(
            stroke="#141619",
            jacket="#215364",
            jacket_sh="#173C48",
            jacket_hi="#326E82",
            shirt="#F7F3EA",
            hair="#1D222B",
            hair_hi="#475060",
            skin="#E7B792",
            skin_sh="#C9946F",
            glass_fill="rgba(255,255,255,0.22)",
            rim="none",
            pin=accent,
            prop_bg="#FCFBF7",
            prop_border="#141619",
            shadow="drop-shadow(5px 7px 0px rgba(20,22,25,0.20))",
        )
    if theme_mode == "neo_comic":
        return dict(
            stroke="#141619",
            jacket="#1E5A6C",
            jacket_sh="#143E4B",
            jacket_hi="#327A90",
            shirt="#FCFBF7",
            hair="#1C2430",
            hair_hi="#46566E",
            skin="#ECC09C",
            skin_sh="#CE9B76",
            glass_fill="rgba(255,255,255,0.20)",
            rim="none",
            pin=accent2,
            prop_bg="#FCFBF7",
            prop_border="#141619",
            shadow="drop-shadow(6px 6px 0px #141619)",
        )
    # doc_16x9 default
    return dict(
        stroke="#0A101B",
        jacket="#1E4F61",
        jacket_sh="#153A48",
        jacket_hi="#2D6D84",
        shirt="#EFECE4",
        hair="#1B2432",
        hair_hi="#3D4C64",
        skin="#E9BC98",
        skin_sh="#CC9B76",
        glass_fill="rgba(103,232,249,0.12)",
        rim="rgba(103,232,249,0.18)",
        pin=accent,
        prop_bg="#111827",
        prop_border=accent,
        shadow="drop-shadow(0 12px 24px rgba(0,0,0,0.34))",
    )


def _brows_svg(expr, stroke):
    if expr == "shock":
        return (
            f'<path d="M113 94 Q129 81 144 93" fill="none" stroke="{stroke}" stroke-width="5.2" stroke-linecap="round"/>'
            f'<path d="M156 93 Q171 81 187 94" fill="none" stroke="{stroke}" stroke-width="5.2" stroke-linecap="round"/>'
        )
    if expr == "skeptical":
        return (
            f'<path d="M114 102 L144 107" fill="none" stroke="{stroke}" stroke-width="5.2" stroke-linecap="round"/>'
            f'<path d="M156 106 Q171 97 187 101" fill="none" stroke="{stroke}" stroke-width="5.2" stroke-linecap="round"/>'
        )
    if expr == "curious":
        return (
            f'<path d="M115 103 Q129 97 143 102" fill="none" stroke="{stroke}" stroke-width="4.8" stroke-linecap="round"/>'
            f'<path d="M156 97 Q172 86 187 97" fill="none" stroke="{stroke}" stroke-width="5" stroke-linecap="round"/>'
        )
    if expr == "serious":
        return (
            f'<path d="M114 103 L143 106" fill="none" stroke="{stroke}" stroke-width="5" stroke-linecap="round"/>'
            f'<path d="M157 106 L186 103" fill="none" stroke="{stroke}" stroke-width="5" stroke-linecap="round"/>'
        )
    if expr == "confident":
        return (
            f'<path d="M115 103 Q129 96 143 102" fill="none" stroke="{stroke}" stroke-width="4.8" stroke-linecap="round"/>'
            f'<path d="M157 102 Q171 95 186 103" fill="none" stroke="{stroke}" stroke-width="4.8" stroke-linecap="round"/>'
        )
    return (
        f'<path d="M115 102 Q129 96 143 101" fill="none" stroke="{stroke}" stroke-width="4.8" stroke-linecap="round"/>'
        f'<path d="M157 101 Q171 96 185 102" fill="none" stroke="{stroke}" stroke-width="4.8" stroke-linecap="round"/>'
    )


def _base_mouth_svg(expr, stroke):
    if expr == "shock":
        return f'<ellipse cx="150" cy="171" rx="10" ry="11" fill="#5D1B25" stroke="{stroke}" stroke-width="4"/>'
    if expr == "skeptical":
        return f'<path d="M138 168 L163 164" fill="none" stroke="{stroke}" stroke-width="4.4" stroke-linecap="round"/>'
    if expr == "curious":
        return f'<path d="M137 167 Q150 162 164 166" fill="none" stroke="{stroke}" stroke-width="4.4" stroke-linecap="round"/>'
    if expr == "serious":
        return f'<path d="M138 167 L162 167" fill="none" stroke="{stroke}" stroke-width="4.4" stroke-linecap="round"/>'
    if expr == "confident":
        return f'<path d="M134 163 Q151 177 168 160" fill="none" stroke="{stroke}" stroke-width="4.6" stroke-linecap="round"/>'
    return f'<path d="M135 164 Q150 174 165 164" fill="none" stroke="{stroke}" stroke-width="4.4" stroke-linecap="round"/>'


def _arms_svg(pose, p, accent, accent2):
    s = p["stroke"]
    j, jsh, jhi = p["jacket"], p["jacket_sh"], p["jacket_hi"]
    sk, sksh = p["skin"], p["skin_sh"]
    if pose == "shock_point":
        # Articulated raised right sleeve + hand pointing up smoothly
        return f'''
        <g class="kai-arm-right" style="transform-origin:210px 255px;">
          <path d="M206 236 C228 242 238 228 236 196 L256 196 C262 236 244 268 206 266 Z"
                fill="{j}" stroke="{s}" stroke-width="4.8" stroke-linejoin="round"/>
          <path d="M238 196 L255 196" stroke="{jhi}" stroke-width="3.5" stroke-linecap="round"/>
          <g transform="translate(245,190) rotate(8)">
            <rect x="-11" y="-12" width="22" height="22" rx="9" fill="{sk}" stroke="{s}" stroke-width="4.2"/>
            <rect x="-5" y="-33" width="10" height="26" rx="5" fill="{sk}" stroke="{s}" stroke-width="4"/>
            <rect x="4" y="-12" width="8" height="14" rx="4" fill="{sksh}" stroke="{s}" stroke-width="3"/>
          </g>
        </g>'''
    if pose == "skeptical_chin":
        # Proper bent sleeve + thoughtful hand resting beneath chin
        return f'''
        <g class="kai-arm-right" style="transform-origin:196px 282px;">
          <path d="M198 258 C210 278 196 306 164 300 L166 276 C182 276 186 268 184 252 Z"
                fill="{j}" stroke="{s}" stroke-width="4.8" stroke-linejoin="round"/>
          <path d="M148 198 C154 188 168 188 172 198 L174 224 C174 234 166 244 156 244 L148 240 L146 210 Z"
                fill="{sk}" stroke="{s}" stroke-width="4.2" stroke-linejoin="round"/>
          <path d="M146 206 L156 204 M147 215 L157 213" stroke="{sksh}" stroke-width="2.6" stroke-linecap="round"/>
          <path d="M146 238 L176 236 L178 298 L142 298 Z" fill="{jsh}" stroke="{s}" stroke-width="4.5" stroke-linejoin="round"/>
        </g>'''
    if pose == "evidence_hold":
        # Holding up a crisp glowing/accent evidence card cleanly beside chest
        return f'''
        <g class="kai-arm-right" style="transform-origin:206px 258px;">
          <g transform="translate(234,224) rotate(-6)">
            <rect x="-34" y="-44" width="68" height="88" rx="9" fill="{p['prop_bg']}" stroke="{p['prop_border']}" stroke-width="4.2"/>
            <rect x="-23" y="-31" width="46" height="11" rx="3" fill="{accent}"/>
            <rect x="-23" y="-12" width="38" height="6" rx="2" fill="{accent2}" opacity="0.9"/>
            <rect x="-23" y="2" width="46" height="6" rx="2" fill="#94A3B8" opacity="0.72"/>
            <rect x="-23" y="15" width="30" height="6" rx="2" fill="#94A3B8" opacity="0.55"/>
          </g>
          <path d="M196 244 C210 250 220 252 228 242 L242 254 C232 276 212 278 192 270 Z"
                fill="{j}" stroke="{s}" stroke-width="4.8" stroke-linejoin="round"/>
          <rect x="206" y="226" width="20" height="24" rx="8" fill="{sk}" stroke="{s}" stroke-width="4.2"/>
        </g>'''
    if pose == "hook_curious":
        return f'''
        <g class="kai-arm-right" style="transform-origin:204px 264px;">
          <g transform="translate(232,240) rotate(-12)">
            <rect x="-26" y="-34" width="52" height="68" rx="9" fill="{p['prop_bg']}" stroke="{p['prop_border']}" stroke-width="3.8"/>
            <circle cx="0" cy="-12" r="9" fill="{accent2}" opacity="0.9"/>
            <rect x="-15" y="4" width="30" height="5" rx="2.5" fill="{accent}"/>
            <rect x="-15" y="14" width="20" height="5" rx="2.5" fill="#94A3B8" opacity="0.75"/>
          </g>
          <path d="M202 250 L224 248 L226 266 L202 270 Z" fill="{j}" stroke="{s}" stroke-width="4.4"/>
          <circle cx="222" cy="254" r="10" fill="{sk}" stroke="{s}" stroke-width="4"/>
        </g>'''
    if pose == "explain_open":
        return f'''
        <g class="kai-arm-left" style="transform-origin:86px 262px;">
          <path d="M98 258 C70 264 46 254 38 226 L62 218 C68 234 80 238 100 236 Z" fill="{j}" stroke="{s}" stroke-width="4.8" stroke-linejoin="round"/>
          <ellipse cx="48" cy="214" rx="14" ry="13" fill="{sk}" stroke="{s}" stroke-width="4.2"/>
          <path d="M40 212 L48 212 M41 218 L50 218" stroke="{sksh}" stroke-width="2.5" stroke-linecap="round"/>
        </g>
        <g class="kai-arm-right" style="transform-origin:214px 262px;">
          <path d="M202 258 C230 264 254 254 262 226 L238 218 C232 234 220 238 200 236 Z" fill="{j}" stroke="{s}" stroke-width="4.8" stroke-linejoin="round"/>
          <ellipse cx="252" cy="214" rx="14" ry="13" fill="{sk}" stroke="{s}" stroke-width="4.2"/>
          <path d="M250 212 L259 212 M249 218 L258 218" stroke="{sksh}" stroke-width="2.5" stroke-linecap="round"/>
        </g>'''
    # verdict_confident: unmistakable crisp checkmark badge held cleanly at shoulder (zero ambiguous finger shapes!)
    return f'''
    <g class="kai-arm-right" style="transform-origin:210px 258px;">
      <g transform="translate(238,224)">
        <circle cx="0" cy="0" r="24" fill="{accent}" stroke="{s}" stroke-width="4.5"/>
        <path d="M-10 1 L-3 9 L12 -8" fill="none" stroke="#0B1220" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
      </g>
      <path d="M196 266 C214 270 226 262 226 244 L244 248 C242 276 220 288 194 282 Z" fill="{j}" stroke="{s}" stroke-width="4.6" stroke-linejoin="round"/>
    </g>'''


def kai_svg(pose="hook_curious", theme_mode="glass_bento", accent="#1EC48E", accent2="#FFC933", expr=None, host_id="kai"):
    """Return crisp layered SVG markup for KAI with deterministic animation hooks."""
    pose = pose if pose in POSES else "explain_open"
    expr = expr if expr in EXPRESSIONS else POSE_DEFAULT_EXPR.get(pose, "explain")
    p = _palette_for_theme(theme_mode, accent=accent, accent2=accent2)
    s = p["stroke"]
    eye_r = 5.2 if expr == "shock" else 4.5
    rim_circle = f'<circle cx="150" cy="148" r="108" fill="{p["rim"]}" class="kai-rim"/>' if p["rim"] != "none" else ""
    arms = _arms_svg(pose, p, accent, accent2)
    brows = _brows_svg(expr, s)
    mouth_idle = _base_mouth_svg(expr, s)
    filt = f'filter:{p["shadow"]};' if p["shadow"] != "none" else ""
    return f'''<svg class="kai-svg" data-host="{host_id}" data-pose="{pose}" viewBox="0 0 300 320" style="{filt} overflow:visible;">
  {rim_circle}
  <g class="kai-bob">
    <!-- shoulders & slate-teal utility jacket -->
    <path d="M58 316 C60 246 92 220 128 212 L172 212 C208 220 240 246 242 316 Z"
          fill="{p['jacket']}" stroke="{s}" stroke-width="5" stroke-linejoin="round"/>
    <!-- crisp shoulder highlight -->
    <path d="M72 252 Q96 226 122 220" fill="none" stroke="{p['jacket_hi']}" stroke-width="5" stroke-linecap="round" opacity="0.65"/>
    <path d="M228 252 Q204 226 178 220" fill="none" stroke="{p['jacket_hi']}" stroke-width="5" stroke-linecap="round" opacity="0.45"/>
    <!-- cream crewneck undershirt -->
    <path d="M123 212 L150 288 L177 212 Z" fill="{p['shirt']}" stroke="{s}" stroke-width="4.5" stroke-linejoin="round"/>
    <!-- structured lapels -->
    <path d="M119 214 L145 292 L118 316 L96 238 Z" fill="{p['jacket_sh']}" stroke="{s}" stroke-width="4.2" stroke-linejoin="round"/>
    <path d="M181 214 L155 292 L182 316 L204 238 Z" fill="{p['jacket_sh']}" stroke="{s}" stroke-width="4.2" stroke-linejoin="round"/>
    <!-- subtle center zip + brand pin badge -->
    <line x1="150" y1="286" x2="150" y2="316" stroke="{s}" stroke-width="4"/>
    <circle cx="192" cy="264" r="7.5" fill="{p['pin']}" stroke="{s}" stroke-width="3"/>
    <circle cx="190" cy="262" r="2" fill="#FFFFFF" opacity="0.8"/>
    <!-- neck -->
    <rect x="131" y="182" width="38" height="40" rx="12" fill="{p['skin']}" stroke="{s}" stroke-width="4.8"/>
    <path d="M131 186 Q150 202 169 186 L169 200 Q150 214 131 200 Z" fill="{p['skin_sh']}"/>
    <!-- head assembly -->
    <g class="kai-head" style="transform-origin:150px 186px;">
      <!-- back hair -->
      <path d="M98 126 C92 70 124 42 156 42 C194 42 214 70 206 126 Z" fill="{p['hair']}" stroke="{s}" stroke-width="4.8"/>
      <!-- ears -->
      <ellipse cx="101" cy="134" rx="10" ry="15" fill="{p['skin']}" stroke="{s}" stroke-width="4.4"/>
      <ellipse cx="199" cy="134" rx="10" ry="15" fill="{p['skin']}" stroke="{s}" stroke-width="4.4"/>
      <!-- face -->
      <path d="M104 114 C104 72 196 72 196 114 L192 152 C188 184 170 198 150 198 C130 198 112 184 108 152 Z"
            fill="{p['skin']}" stroke="{s}" stroke-width="4.8"/>
      <path d="M109 148 C113 176 129 192 148 194 C132 188 120 172 116 148 Z" fill="{p['skin_sh']}" opacity="0.55"/>
      <!-- sleek swept dark hair -->
      <path d="M97 115 C95 66 128 45 168 47 C198 49 213 70 202 110 C193 84 169 72 145 76 C126 80 112 92 104 117 Z"
            fill="{p['hair']}" stroke="{s}" stroke-width="4.8" stroke-linejoin="round"/>
      <path d="M118 67 Q148 53 180 63" fill="none" stroke="{p['hair_hi']}" stroke-width="4.5" stroke-linecap="round"/>
      <!-- eyebrows -->
      {brows}
      <!-- eyes (JS toggles blink height cleanly!) -->
      <g class="kai-eyes">
        <ellipse class="kai-eye-l" cx="130" cy="125" rx="{eye_r}" ry="{eye_r}" fill="{s}"/>
        <ellipse class="kai-eye-r" cx="171" cy="125" rx="{eye_r}" ry="{eye_r}" fill="{s}"/>
      </g>
      <!-- modern rectangular glasses -->
      <rect x="114" y="113" width="30" height="23" rx="6" fill="{p['glass_fill']}" stroke="{s}" stroke-width="4.4"/>
      <rect x="156" y="113" width="30" height="23" rx="6" fill="{p['glass_fill']}" stroke="{s}" stroke-width="4.4"/>
      <line x1="144" y1="124" x2="156" y2="124" stroke="{s}" stroke-width="4.4"/>
      <path d="M119 118 L128 118" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round" opacity="0.55"/>
      <path d="M161 118 L170 118" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round" opacity="0.55"/>
      <!-- nose -->
      <path d="M150 130 L147 150 L154 151" fill="none" stroke="{p['skin_sh']}" stroke-width="3.2" stroke-linecap="round"/>
      <!-- mouth layers toggled by audio RMS level -->
      <g class="kai-mouth-idle">{mouth_idle}</g>
      <ellipse class="kai-mouth-half" cx="150" cy="168" rx="11" ry="6" fill="#5D1B25" stroke="{s}" stroke-width="3.8" style="display:none;"/>
      <g class="kai-mouth-open" style="display:none;">
        <ellipse cx="150" cy="169" rx="13" ry="11" fill="#5D1B25" stroke="{s}" stroke-width="4"/>
        <path d="M140 163 Q150 166 160 163" fill="#FFFFFF"/>
        <ellipse cx="150" cy="175" rx="7" ry="3.6" fill="#D96B72"/>
      </g>
    </g>
    <!-- articulated arms / pose props -->
    {arms}
  </g>
</svg>'''
