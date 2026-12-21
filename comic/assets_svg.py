"""Crisp editorial comic-infographic SVG illustrations for UrDailyAi.

If raster PNGs with matching names exist in comic/assets/ (e.g. host_shrug.png,
urdailyai_emblem.png), comic/renderer.py automatically prefers them over these SVGs.
"""
import base64
from pathlib import Path

ASSETS_DIR = Path(__file__).parent / "assets"

INK = "#141619"
SKIN = "#F4C9A4"
SKIN_SH = "#DEAA82"
HAIR = "#5B3B24"
HAIR_HI = "#785033"
HAIR_SH = "#3F2716"
TEAL = "#1FA887"
TEAL_SH = "#148066"
TEAL_HI = "#3CC4A2"
PANTS = "#262C34"
PANTS_SH = "#191E24"
YELLOW = "#FFC933"
CORAL = "#EF5A4B"
MINT = "#22C593"
CREAM = "#FCFBF7"


def _png_data_uri(name):
    path = ASSETS_DIR / f"{name}.png"
    if path.is_file() and path.stat().st_size > 1000:
        b64 = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"data:image/png;base64,{b64}"
    return None


def _head(expr="smirk", look="center"):
    """Detailed comic head matching UrDailyAi (curly brown hair + round glasses)."""
    px = {"left": -3.5, "right": 3.5, "center": 0.0}.get(look, 0.0)
    brows = {
        "smirk": f'<path d="M167 109 Q180 101 193 107" fill="none" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>'
                 f'<path d="M208 106 Q221 98 234 106" fill="none" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>',
        "shock": f'<path d="M166 102 Q180 91 194 99" fill="none" stroke="{INK}" stroke-width="5.5" stroke-linecap="round"/>'
                 f'<path d="M207 99 Q221 91 235 102" fill="none" stroke="{INK}" stroke-width="5.5" stroke-linecap="round"/>',
        "focus": f'<path d="M166 108 L194 114" fill="none" stroke="{INK}" stroke-width="5.5" stroke-linecap="round"/>'
                 f'<path d="M207 113 L235 106" fill="none" stroke="{INK}" stroke-width="5.5" stroke-linecap="round"/>',
        "calm": f'<path d="M167 110 Q180 104 192 108" fill="none" stroke="{INK}" stroke-width="4.8" stroke-linecap="round"/>'
                f'<path d="M209 108 Q221 104 234 110" fill="none" stroke="{INK}" stroke-width="4.8" stroke-linecap="round"/>',
        "point": f'<path d="M167 108 Q180 100 193 107" fill="none" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>'
                 f'<path d="M208 105 Q222 97 234 105" fill="none" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>',
    }.get(expr, "")

    mouth = {
        "smirk": f'<path d="M188 158 Q203 166 216 155" fill="none" stroke="{INK}" stroke-width="4.5" stroke-linecap="round"/>'
                 f'<path d="M214 152 Q219 154 218 158" fill="none" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>',
        "shock": f'<ellipse cx="201" cy="161" rx="11" ry="14" fill="#6E1E28" stroke="{INK}" stroke-width="4.5"/>'
                 f'<path d="M192 153 Q201 157 210 153" fill="{CREAM}"/>'
                 f'<ellipse cx="201" cy="169" rx="6" ry="3.5" fill="#E06D75"/>',
        "focus": f'<path d="M191 160 Q200 157 212 160" fill="none" stroke="{INK}" stroke-width="4.5" stroke-linecap="round"/>',
        "calm": f'<path d="M184 155 Q201 171 218 155 Z" fill="{CREAM}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>',
        "point": f'<path d="M185 155 Q201 174 217 155 Q201 160 185 155 Z" fill="#6E1E28" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
                 f'<path d="M188 156 Q201 160 214 156" stroke="{CREAM}" stroke-width="3.5" fill="none" stroke-linecap="round"/>',
    }.get(expr, "")

    eye_r = 5.4 if expr == "shock" else 4.6
    return f'''
    <!-- neck -->
    <path d="M182 178 L182 214 Q200 226 218 214 L218 178 Z" fill="{SKIN}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>
    <path d="M182 182 Q200 198 218 182 L218 196 Q200 210 182 196 Z" fill="{SKIN_SH}"/>
    <!-- back curly hair volume -->
    <path d="M137 118 C126 95 137 64 162 59 C168 41 196 34 216 47 C242 40 264 59 262 84 C273 96 270 118 258 128 Z"
          fill="{HAIR_SH}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>
    <!-- ears -->
    <ellipse cx="147" cy="128" rx="11" ry="15" fill="{SKIN}" stroke="{INK}" stroke-width="4.5"/>
    <path d="M145 123 Q151 128 146 135" fill="none" stroke="{SKIN_SH}" stroke-width="3" stroke-linecap="round"/>
    <ellipse cx="253" cy="128" rx="11" ry="15" fill="{SKIN}" stroke="{INK}" stroke-width="4.5"/>
    <path d="M255 123 Q249 128 254 135" fill="none" stroke="{SKIN_SH}" stroke-width="3" stroke-linecap="round"/>
    <!-- face shape -->
    <path d="M150 105 C148 72 252 72 250 105 L248 134 C246 170 224 188 200 188 C176 188 154 170 152 134 Z"
          fill="{SKIN}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>
    <!-- subtle cheek shadow -->
    <path d="M154 138 C156 168 176 184 198 184 C178 178 164 163 160 138 Z" fill="{SKIN_SH}" opacity="0.6"/>
    <!-- front curly hair tufts -->
    <path d="M147 110 C138 92 146 72 162 67 C163 50 184 40 202 48 C219 38 242 48 244 65 C261 70 264 91 253 110
             C248 97 238 91 226 95 C220 84 202 82 192 92 C182 84 166 87 160 97 C153 96 149 102 147 110 Z"
          fill="{HAIR}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>
    <path d="M169 65 Q183 55 198 60" fill="none" stroke="{HAIR_HI}" stroke-width="4.5" stroke-linecap="round"/>
    <path d="M214 58 Q228 53 238 63" fill="none" stroke="{HAIR_HI}" stroke-width="4" stroke-linecap="round"/>
    <!-- eyebrows -->
    {brows}
    <!-- eyes -->
    <ellipse cx="{180 + px}" cy="126" rx="{eye_r}" ry="{eye_r + 1.2}" fill="{INK}"/>
    <circle cx="{178.5 + px}" cy="124" r="1.8" fill="#FFFFFF"/>
    <ellipse cx="{220 + px}" cy="126" rx="{eye_r}" ry="{eye_r + 1.2}" fill="{INK}"/>
    <circle cx="{218.5 + px}" cy="124" r="1.8" fill="#FFFFFF"/>
    <!-- round thin glasses -->
    <circle cx="180" cy="126" r="19" fill="rgba(255,255,255,0.12)" stroke="{INK}" stroke-width="4.2"/>
    <circle cx="220" cy="126" r="19" fill="rgba(255,255,255,0.12)" stroke="{INK}" stroke-width="4.2"/>
    <path d="M199 124 Q200 120 201 124" fill="none" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>
    <line x1="150" y1="120" x2="161" y2="123" stroke="{INK}" stroke-width="3.8"/>
    <line x1="239" y1="123" x2="250" y2="120" stroke="{INK}" stroke-width="3.8"/>
    <path d="M168 117 Q173 112 178 113" fill="none" stroke="#FFFFFF" stroke-width="2.6" stroke-linecap="round" opacity="0.75"/>
    <path d="M208 117 Q213 112 218 113" fill="none" stroke="#FFFFFF" stroke-width="2.6" stroke-linecap="round" opacity="0.75"/>
    <!-- nose -->
    <path d="M200 132 L197 146 Q201 149 205 146" fill="none" stroke="{INK}" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>
    <!-- mouth -->
    {mouth}
    '''


def _torso_base():
    return f'''
    <!-- sweater torso -->
    <path d="M126 226 C128 205 154 196 178 194 L222 194 C246 196 272 205 274 226 L268 354 L132 354 Z"
          fill="{TEAL}" stroke="{INK}" stroke-width="5.5" stroke-linejoin="round"/>
    <path d="M128 228 L152 228 L156 350 L132 350 Z" fill="{TEAL_SH}" opacity="0.45"/>
    <path d="M242 232 Q256 280 250 348" fill="none" stroke="{TEAL_SH}" stroke-width="6" opacity="0.38" stroke-linecap="round"/>
    <path d="M164 218 Q174 236 168 258" fill="none" stroke="{TEAL_HI}" stroke-width="4.5" opacity="0.45" stroke-linecap="round"/>
    <!-- undershirt peek + ribbed collar -->
    <path d="M174 194 Q200 225 226 194 L217 188 Q200 206 183 188 Z" fill="{CREAM}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>
    <path d="M172 194 Q200 232 228 194 Q224 216 200 222 Q176 216 172 194 Z" fill="{TEAL_SH}" stroke="{INK}" stroke-width="4.5" stroke-linejoin="round"/>
    <!-- ribbed hem -->
    <rect x="132" y="340" width="136" height="18" rx="6" fill="{TEAL_SH}" stroke="{INK}" stroke-width="5"/>
    '''


def host_svg(pose="shrug"):
    """Returns an HTML <img> (if custom PNG exists) or crisp inline comic SVG for the UrDailyAi host."""
    uri = _png_data_uri(f"host_{pose}")
    if uri:
        return f'<img src="{uri}" class="host-img" alt="UrDailyAi host" />'

    if pose == "shocked":
        return f'''<svg viewBox="0 0 400 390" class="host-svg" xmlns="http://www.w3.org/2000/svg">
          {_torso_base()}
          <!-- left arm raised to cheek -->
          <path d="M132 220 C84 236 62 290 98 310 C114 318 128 296 122 260 L144 248" fill="{TEAL}" stroke="{INK}" stroke-width="5.5" stroke-linejoin="round"/>
          <path d="M112 246 C94 226 88 196 102 184 C112 175 124 185 126 202 C128 190 138 190 140 208 C142 224 134 242 126 250 Z"
                fill="{SKIN}" stroke="{INK}" stroke-width="4.5" stroke-linejoin="round"/>
          <!-- right arm raised to cheek -->
          <path d="M268 220 C316 236 338 290 302 310 C286 318 272 296 278 260 L256 248" fill="{TEAL}" stroke="{INK}" stroke-width="5.5" stroke-linejoin="round"/>
          <path d="M288 246 C306 226 312 196 298 184 C288 175 276 185 274 202 C272 190 262 190 260 208 C258 224 266 242 274 250 Z"
                fill="{SKIN}" stroke="{INK}" stroke-width="4.5" stroke-linejoin="round"/>
          {_head("shock", "center")}
          <!-- comic shock lines -->
          <path d="M112 72 L94 58 M104 94 L82 90 M288 72 L306 58 M296 94 L318 90" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>
        </svg>'''

    if pose == "magnifying":
        # Full-body crouched leaning right with magnifying glass (spotlight reveal beat!)
        return f'''<svg viewBox="0 0 430 430" class="host-svg" xmlns="http://www.w3.org/2000/svg">
          <g transform="translate(0, 14)">
            <!-- legs & shoes -->
            <path d="M150 300 L128 362 L144 398" fill="none" stroke="{PANTS}" stroke-width="34" stroke-linecap="round" stroke-linejoin="round"/>
            <path d="M150 300 L128 362 L144 398" fill="none" stroke="{INK}" stroke-width="40" stroke-linecap="round" stroke-linejoin="round" opacity="1"/>
            <path d="M150 300 L128 362 L144 398" fill="none" stroke="{PANTS}" stroke-width="30" stroke-linecap="round" stroke-linejoin="round"/>
            <path d="M208 300 L238 352 L222 396" fill="none" stroke="{INK}" stroke-width="40" stroke-linecap="round" stroke-linejoin="round"/>
            <path d="M208 300 L238 352 L222 396" fill="none" stroke="{PANTS}" stroke-width="30" stroke-linecap="round" stroke-linejoin="round"/>
            <!-- sneakers -->
            <path d="M126 392 C126 382 152 380 166 390 C176 396 174 405 162 405 L126 405 Z" fill="{CREAM}" stroke="{INK}" stroke-width="4.5" stroke-linejoin="round"/>
            <path d="M208 392 C208 382 236 380 250 390 C260 396 258 405 246 405 L208 405 Z" fill="{CREAM}" stroke="{INK}" stroke-width="4.5" stroke-linejoin="round"/>
            <!-- leaning torso -->
            <g transform="translate(-14, 24) rotate(13 195 250)">
              <path d="M132 190 C134 170 156 164 182 162 L218 162 C244 164 264 174 264 196 L252 300 L144 300 Z"
                    fill="{TEAL}" stroke="{INK}" stroke-width="5.5" stroke-linejoin="round"/>
              <path d="M144 285 L254 285 L252 302 L144 302 Z" fill="{TEAL_SH}" stroke="{INK}" stroke-width="4.5"/>
              <path d="M174 162 Q200 190 226 162" fill="{CREAM}" stroke="{INK}" stroke-width="4"/>
              <!-- back arm for balance -->
              <path d="M138 196 C100 218 82 252 72 280" fill="none" stroke="{INK}" stroke-width="34" stroke-linecap="round"/>
              <path d="M138 196 C100 218 82 252 72 280" fill="none" stroke="{TEAL}" stroke-width="24" stroke-linecap="round"/>
              <circle cx="70" cy="285" r="14" fill="{SKIN}" stroke="{INK}" stroke-width="4.5"/>
              <!-- forward arm holding magnifying glass -->
              <path d="M244 200 C276 220 296 208 310 184" fill="none" stroke="{INK}" stroke-width="34" stroke-linecap="round"/>
              <path d="M244 200 C276 220 296 208 310 184" fill="none" stroke="{TEAL}" stroke-width="24" stroke-linecap="round"/>
              <!-- magnifying glass -->
              <g transform="translate(324, 134) rotate(-18)">
                <rect x="-8" y="34" width="16" height="58" rx="7" fill="#9E6234" stroke="{INK}" stroke-width="4.5"/>
                <circle cx="0" cy="0" r="40" fill="{YELLOW}" stroke="{INK}" stroke-width="5"/>
                <circle cx="0" cy="0" r="30" fill="rgba(166,238,255,0.42)" stroke="{INK}" stroke-width="4"/>
                <path d="M-17 -14 Q-6 -24 10 -16" fill="none" stroke="#FFFFFF" stroke-width="5" stroke-linecap="round" opacity="0.8"/>
              </g>
              <circle cx="314" cy="186" r="15" fill="{SKIN}" stroke="{INK}" stroke-width="4.5"/>
              <g transform="translate(0, -34) scale(0.95)">
                {_head("focus", "right")}
              </g>
            </g>
          </g>
        </svg>'''

    if pose == "coffee":
        # Calm friendly host holding coffee cup & gesturing open (simple rule beat!)
        return f'''<svg viewBox="0 0 400 390" class="host-svg" xmlns="http://www.w3.org/2000/svg">
          {_torso_base()}
          <!-- left arm holding coffee cup near chest -->
          <path d="M132 224 C98 250 100 302 146 296" fill="none" stroke="{INK}" stroke-width="40" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M132 224 C98 250 100 302 146 296" fill="none" stroke="{TEAL}" stroke-width="29" stroke-linecap="round" stroke-linejoin="round"/>
          <!-- takeout coffee cup -->
          <g transform="translate(174, 240)">
            <path d="M4 22 L38 22 L33 78 L9 78 Z" fill="{CREAM}" stroke="{INK}" stroke-width="4.5" stroke-linejoin="round"/>
            <path d="M6 40 L36 40 L34 62 L8 62 Z" fill="{TEAL}" stroke="{INK}" stroke-width="3.5"/>
            <rect x="0" y="12" width="42" height="11" rx="4" fill="{CREAM}" stroke="{INK}" stroke-width="4.5"/>
            <path d="M7 6 L35 6 L38 13 L4 13 Z" fill="{CREAM}" stroke="{INK}" stroke-width="4"/>
            <path d="M16 0 Q12 -10 18 -18 M28 0 Q24 -10 30 -18" fill="none" stroke="{INK}" stroke-width="3" stroke-linecap="round" opacity="0.45"/>
          </g>
          <path d="M150 284 C162 276 178 278 182 292 C184 304 168 312 152 308 Z" fill="{SKIN}" stroke="{INK}" stroke-width="4.5" stroke-linejoin="round"/>
          <!-- right arm open gesturing toward checklist -->
          <path d="M268 224 C308 240 318 282 342 268" fill="none" stroke="{INK}" stroke-width="40" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M268 224 C308 240 318 282 342 268" fill="none" stroke="{TEAL}" stroke-width="29" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M332 262 C344 252 362 246 372 252 C379 256 374 264 362 266 C376 266 381 273 374 279 C366 286 346 286 334 280 Z"
                fill="{SKIN}" stroke="{INK}" stroke-width="4.5" stroke-linejoin="round"/>
          {_head("calm", "right")}
        </svg>'''

    if pose == "point":
        return f'''<svg viewBox="0 0 400 390" class="host-svg" xmlns="http://www.w3.org/2000/svg">
          {_torso_base()}
          <!-- left arm resting -->
          <path d="M132 224 C98 258 98 308 118 338" fill="none" stroke="{INK}" stroke-width="40" stroke-linecap="round"/>
          <path d="M132 224 C98 258 98 308 118 338" fill="none" stroke="{TEAL}" stroke-width="29" stroke-linecap="round"/>
          <circle cx="122" cy="342" r="14" fill="{SKIN}" stroke="{INK}" stroke-width="4.5"/>
          <!-- right arm pointing enthusiastically right -->
          <path d="M268 224 C306 232 326 226 344 206" fill="none" stroke="{INK}" stroke-width="40" stroke-linecap="round"/>
          <path d="M268 224 C306 232 326 226 344 206" fill="none" stroke="{TEAL}" stroke-width="29" stroke-linecap="round"/>
          <path d="M336 208 C346 198 370 184 378 190 C385 196 375 206 362 212 C370 218 364 230 350 230 C338 230 330 220 336 208 Z"
                fill="{SKIN}" stroke="{INK}" stroke-width="4.5" stroke-linejoin="round"/>
          {_head("point", "right")}
        </svg>'''

    # Default: shrug (exact signature Wallet Quirks reaction pose!)
    return f'''<svg viewBox="0 0 440 390" class="host-svg" xmlns="http://www.w3.org/2000/svg">
      <g transform="translate(20, 0)">
        {_torso_base()}
        <!-- left shrugging arm -->
        <path d="M132 226 C92 264 78 242 56 206" fill="none" stroke="{INK}" stroke-width="42" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M132 226 C92 264 78 242 56 206" fill="none" stroke="{TEAL}" stroke-width="31" stroke-linecap="round" stroke-linejoin="round"/>
        <!-- left ribbed cuff -->
        <path d="M44 214 L68 198 L75 210 L51 226 Z" fill="{TEAL_SH}" stroke="{INK}" stroke-width="4.5" stroke-linejoin="round"/>
        <!-- left open shrugging hand -->
        <path d="M56 204 C40 198 22 184 18 176 C14 168 23 163 32 170 C28 158 34 152 43 162 C44 150 53 150 56 164 C60 154 68 156 67 170 L66 196 Z"
              fill="{SKIN}" stroke="{INK}" stroke-width="4.2" stroke-linejoin="round"/>
        <!-- right shrugging arm -->
        <path d="M268 226 C308 264 322 242 344 206" fill="none" stroke="{INK}" stroke-width="42" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M268 226 C308 264 322 242 344 206" fill="none" stroke="{TEAL}" stroke-width="31" stroke-linecap="round" stroke-linejoin="round"/>
        <!-- right ribbed cuff -->
        <path d="M356 214 L332 198 L325 210 L349 226 Z" fill="{TEAL_SH}" stroke="{INK}" stroke-width="4.5" stroke-linejoin="round"/>
        <!-- right open shrugging hand -->
        <path d="M344 204 C360 198 378 184 382 176 C386 168 377 163 368 170 C372 158 366 152 357 162 C356 150 347 150 344 164 C340 154 332 156 333 170 L334 196 Z"
              fill="{SKIN}" stroke="{INK}" stroke-width="4.2" stroke-linejoin="round"/>
        {_head("smirk", "center")}
      </g>
    </svg>'''


def emblem_svg(size_class="emblem-svg"):
    """Circular brand emblem for UrDailyAi: folded mint newspaper + yellow magnifier + coral AI chip."""
    uri = _png_data_uri("urdailyai_emblem")
    if uri:
        return f'<img src="{uri}" class="{size_class}" alt="UrDailyAi" />'
    return f'''<svg viewBox="0 0 220 220" class="{size_class}" xmlns="http://www.w3.org/2000/svg">
      <!-- coral AI spark badge peeking behind newspaper -->
      <g transform="translate(120, 62) rotate(10)">
        <rect x="-32" y="-32" width="64" height="64" rx="14" fill="{CORAL}" stroke="{INK}" stroke-width="6"/>
        <path d="M-42 -12 L-32 -12 M-42 12 L-32 12 M32 -12 L42 -12 M32 12 L42 12 M-12 -42 L-12 -32 M12 -42 L12 -32"
              stroke="{INK}" stroke-width="6" stroke-linecap="round"/>
        <path d="M0 -18 L5 -5 L18 0 L5 5 L0 18 L-5 5 L-18 0 L-5 -5 Z" fill="{YELLOW}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>
      </g>
      <!-- folded mint daily newspaper -->
      <g transform="translate(36, 62) rotate(-8)">
        <rect x="0" y="0" width="124" height="114" rx="14" fill="{CREAM}" stroke="{INK}" stroke-width="6"/>
        <rect x="14" y="16" width="54" height="22" rx="6" fill="{MINT}" stroke="{INK}" stroke-width="4.5"/>
        <rect x="78" y="16" width="32" height="22" rx="6" fill="{YELLOW}" stroke="{INK}" stroke-width="4.5"/>
        <line x1="14" y1="54" x2="108" y2="54" stroke="{INK}" stroke-width="5.5" stroke-linecap="round"/>
        <line x1="14" y1="72" x2="96" y2="72" stroke="{INK}" stroke-width="5.5" stroke-linecap="round"/>
        <line x1="14" y1="90" x2="78" y2="90" stroke="{INK}" stroke-width="5.5" stroke-linecap="round"/>
      </g>
      <!-- golden magnifying glass overlapping corner -->
      <g transform="translate(132, 126) rotate(-32)">
        <rect x="-10" y="34" width="20" height="46" rx="9" fill="#9E6234" stroke="{INK}" stroke-width="6"/>
        <circle cx="0" cy="0" r="36" fill="{YELLOW}" stroke="{INK}" stroke-width="6"/>
        <circle cx="0" cy="0" r="24" fill="#BFF2FF" stroke="{INK}" stroke-width="5"/>
        <path d="M-13 -11 Q-3 -19 9 -12" fill="none" stroke="#FFFFFF" stroke-width="5.5" stroke-linecap="round"/>
      </g>
    </svg>'''


def spot_icon_svg(kind="chip"):
    """Bold comic-outlined fallback spot illustrations when AI image APIs are unavailable."""
    shapes = {
        "chip": f'''
          <g transform="translate(160,125)">
            <g stroke="{INK}" stroke-width="8" stroke-linecap="round">
              <line x1="-102" y1="-44" x2="-66" y2="-44"/><line x1="-102" y1="0" x2="-66" y2="0"/><line x1="-102" y1="44" x2="-66" y2="44"/>
              <line x1="66" y1="-44" x2="102" y2="-44"/><line x1="66" y1="0" x2="102" y2="0"/><line x1="66" y1="44" x2="102" y2="44"/>
              <line x1="-44" y1="-102" x2="-44" y2="-66"/><line x1="0" y1="-102" x2="0" y2="-66"/><line x1="44" y1="-102" x2="44" y2="-66"/>
              <line x1="-44" y1="66" x2="-44" y2="102"/><line x1="0" y1="66" x2="0" y2="102"/><line x1="44" y1="66" x2="44" y2="102"/>
            </g>
            <rect x="-72" y="-72" width="144" height="144" rx="22" fill="{MINT}" stroke="{INK}" stroke-width="8"/>
            <rect x="-42" y="-42" width="84" height="84" rx="12" fill="{YELLOW}" stroke="{INK}" stroke-width="7"/>
            <path d="M0 -24 L7 -7 L24 0 L7 7 L0 24 L-7 7 L-24 0 L-7 -7 Z" fill="{CORAL}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>
          </g>''',
        "phone": f'''
          <g transform="translate(160,125) rotate(-7)">
            <rect x="-54" y="-92" width="108" height="184" rx="18" fill="#2A323C" stroke="{INK}" stroke-width="8"/>
            <rect x="-40" y="-70" width="80" height="130" rx="8" fill="{CREAM}" stroke="{INK}" stroke-width="5"/>
            <rect x="-30" y="-56" width="60" height="24" rx="8" fill="{MINT}" stroke="{INK}" stroke-width="4.5"/>
            <rect x="-30" y="-22" width="46" height="20" rx="8" fill="{YELLOW}" stroke="{INK}" stroke-width="4.5"/>
            <rect x="-16" y="8" width="46" height="22" rx="8" fill="{CORAL}" stroke="{INK}" stroke-width="4.5"/>
            <circle cx="0" cy="74" r="8" fill="{CREAM}" stroke="{INK}" stroke-width="4"/>
          </g>''',
        "money": f'''
          <g transform="translate(160,125)">
            <circle cx="-48" cy="24" r="44" fill="{YELLOW}" stroke="{INK}" stroke-width="8"/>
            <text x="-48" y="42" text-anchor="middle" font-family="Arial Black,sans-serif" font-size="52" fill="{INK}">$</text>
            <rect x="-10" y="-66" width="106" height="72" rx="14" fill="{MINT}" stroke="{INK}" stroke-width="8" transform="rotate(8)"/>
            <path d="M12 -46 L74 -46 M12 -24 L56 -24" stroke="{INK}" stroke-width="7" stroke-linecap="round" transform="rotate(8)"/>
            <path d="M40 50 L62 12 L84 50 Z" fill="{CORAL}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>
          </g>''',
        "warning": f'''
          <g transform="translate(160,125)">
            <path d="M0 -86 L96 76 L-96 76 Z" fill="{YELLOW}" stroke="{INK}" stroke-width="9" stroke-linejoin="round"/>
            <rect x="-10" y="-36" width="20" height="58" rx="9" fill="{INK}"/>
            <circle cx="0" cy="48" r="12" fill="{INK}"/>
          </g>''',
        "rocket": f'''
          <g transform="translate(160,125) rotate(22)">
            <path d="M0 -94 C36 -56 44 -4 36 46 L-36 46 C-44 -4 -36 -56 0 -94 Z" fill="{CREAM}" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>
            <path d="M-36 22 L-66 64 L-30 52 Z" fill="{CORAL}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>
            <path d="M36 22 L66 64 L30 52 Z" fill="{CORAL}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>
            <circle cx="0" cy="-22" r="20" fill="{MINT}" stroke="{INK}" stroke-width="7"/>
            <path d="M-18 52 L0 98 L18 52 Z" fill="{YELLOW}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>
          </g>''',
        "lock": f'''
          <g transform="translate(160,125)">
            <path d="M-40 -14 L-40 -52 C-40 -82 40 -82 40 -52 L40 -14" fill="none" stroke="{INK}" stroke-width="22" stroke-linecap="round"/>
            <path d="M-40 -14 L-40 -52 C-40 -82 40 -82 40 -52 L40 -14" fill="none" stroke="#B8C4D0" stroke-width="11" stroke-linecap="round"/>
            <rect x="-66" y="-20" width="132" height="106" rx="18" fill="{YELLOW}" stroke="{INK}" stroke-width="8"/>
            <circle cx="0" cy="24" r="16" fill="{INK}"/>
            <rect x="-7" y="28" width="14" height="30" rx="5" fill="{INK}"/>
          </g>''',
        "scale": f'''
          <g transform="translate(160,125)">
            <rect x="-56" y="72" width="112" height="20" rx="8" fill="{MINT}" stroke="{INK}" stroke-width="7"/>
            <rect x="-9" y="-66" width="18" height="142" rx="6" fill="#2A323C" stroke="{INK}" stroke-width="6"/>
            <line x1="-88" y1="-44" x2="88" y2="-44" stroke="{INK}" stroke-width="10" stroke-linecap="round"/>
            <path d="M-88 -44 L-108 14 L-68 14 Z" fill="none" stroke="{INK}" stroke-width="5"/>
            <path d="M-112 14 Q-88 42 -64 14 Z" fill="{YELLOW}" stroke="{INK}" stroke-width="6"/>
            <path d="M88 -44 L68 14 L108 14 Z" fill="none" stroke="{INK}" stroke-width="5"/>
            <path d="M64 14 Q88 42 112 14 Z" fill="{CORAL}" stroke="{INK}" stroke-width="6"/>
          </g>''',
        "screen": f'''
          <g transform="translate(160,125)">
            <rect x="-96" y="-70" width="192" height="128" rx="16" fill="{CREAM}" stroke="{INK}" stroke-width="8"/>
            <rect x="-96" y="-70" width="192" height="28" rx="12" fill="{MINT}" stroke="{INK}" stroke-width="7"/>
            <circle cx="-72" cy="-56" r="6" fill="{CORAL}" stroke="{INK}" stroke-width="3"/>
            <circle cx="-52" cy="-56" r="6" fill="{YELLOW}" stroke="{INK}" stroke-width="3"/>
            <rect x="-74" y="-22" width="66" height="58" rx="8" fill="{YELLOW}" stroke="{INK}" stroke-width="6"/>
            <rect x="6" y="-22" width="68" height="18" rx="6" fill="{CORAL}" stroke="{INK}" stroke-width="5"/>
            <rect x="6" y="8" width="52" height="16" rx="6" fill="#DCE5EC" stroke="{INK}" stroke-width="4"/>
            <rect x="-26" y="58" width="52" height="18" fill="#2A323C" stroke="{INK}" stroke-width="6"/>
            <rect x="-58" y="72" width="116" height="16" rx="8" fill="#2A323C" stroke="{INK}" stroke-width="6"/>
          </g>''',
        "spark": f'''
          <g transform="translate(160,125)">
            <path d="M0 -88 L22 -22 L88 0 L22 22 L0 88 L-22 22 L-88 0 L-22 -22 Z" fill="{YELLOW}" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>
            <circle cx="0" cy="0" r="22" fill="{CORAL}" stroke="{INK}" stroke-width="7"/>
            <path d="M68 -68 L74 -52 L90 -46 L74 -40 L68 -24 L62 -40 L46 -46 L62 -52 Z" fill="{MINT}" stroke="{INK}" stroke-width="4.5" stroke-linejoin="round"/>
          </g>''',
    }
    body = shapes.get(kind, shapes["chip"])
    return f'''<svg viewBox="0 0 320 250" class="spot-svg" xmlns="http://www.w3.org/2000/svg">{body}</svg>'''
