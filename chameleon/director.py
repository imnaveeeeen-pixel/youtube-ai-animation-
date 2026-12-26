"""Script-specific Visual Director for Ur Daily AI (Adaptive Chameleon + KAI).

Every single script gets its OWN visual storyboard driven directly by THAT script's
narration words, claims, contrasts, numbers, and narrative beats (Hook -> Setup ->
Rehook 1 -> Proof -> Rehook 2 -> Final Answer + Loop). No fixed template order.

Supports 16 composable HTML/CSS/SVG visual components plus a sanitized per-script
`custom_svg` vector metaphor so consecutive videos genuinely look uniquely crafted.
"""
import json
import os
import re
from xml.etree import ElementTree as ET

COMPONENTS = (
    "headline_slam",
    "doc_highlight",
    "vs_split",
    "metric_bars",
    "big_stat",
    "flow_chain",
    "timeline_steps",
    "quote_focus",
    "risk_meter",
    "layer_stack",
    "checklist_grid",
    "terminal_code",
    "myth_bust",
    "spot_reveal",
    "custom_diagram",
    "verdict_loop",
)

HOST_LAYOUTS = ("left", "right", "bottom_center", "corner_pip", "full_stage")
TRANSITIONS = ("slide_up", "zoom_punch", "wipe_left", "fade_scale", "snap_tilt")
ICON_KINDS = ("brain", "shield", "gavel", "cpu", "lock", "eye", "bolt", "server", "chat", "scale", "alert", "compass")
KAI_POSES = ("hook_curious", "shock_point", "skeptical_chin", "explain_open", "evidence_hold", "verdict_confident")

ALLOWED_SVG_TAGS = {"svg", "g", "path", "circle", "ellipse", "rect", "line", "polyline", "polygon", "text"}
ALLOWED_SVG_ATTRS = {
    "viewBox", "xmlns", "d", "cx", "cy", "r", "rx", "ry", "x", "y", "x1", "y1", "x2", "y2",
    "width", "height", "points", "fill", "stroke", "stroke-width", "stroke-linecap",
    "stroke-linejoin", "stroke-dasharray", "opacity", "fill-opacity", "stroke-opacity",
    "transform", "font-size", "font-weight", "text-anchor", "dominant-baseline", "class",
}

SENT_END = re.compile(r"[.!?]['\")]*$")
NUM_RE = re.compile(r"\d+(?:\.\d+)?")


def _nums(text):
    return set(NUM_RE.findall((text or "").replace(",", "")))


def _first_num_token(text):
    m = re.search(r"(\$?\d[\d,.]*\s?(?:%|x|B|M|K|billion|million|trillion|hrs?|days?|weeks?|years?)?)", text or "", re.I)
    if not m:
        return ""
    tok = m.group(1).strip()
    tok = re.sub(r"\s*billion", "B", tok, flags=re.I)
    tok = re.sub(r"\s*million", "M", tok, flags=re.I)
    tok = re.sub(r"\s*trillion", "T", tok, flags=re.I)
    return tok.upper()[:10]


_EDGE_STOP = {"at", "of", "to", "in", "on", "for", "with", "and", "or", "the", "a", "an", "by", "from", "as", "is", "it", "if", "that", "which", "so"}


def _short_words(text, max_words=4):
    cleaned = re.sub(r"[^A-Za-z0-9$%'?. -]", " ", text or "")
    ws = [w for w in cleaned.split() if len(w) > 0]
    while ws and ws[0].lower() in _EDGE_STOP and len(ws) > 2:
        ws = ws[1:]
    picked = ws[:max_words]
    while picked and picked[-1].lower() in _EDGE_STOP and len(picked) > 1:
        picked = picked[:-1]
    return " ".join(picked).upper() or "KEY SHIFT"


def _pick_icon(text):
    low = (text or "").lower()
    mapping = [
        (r"sue|lawsuit|court|judge|legal|ftc|filing", "gavel"),
        (r"law|policy|regulat|rule|balance|rights", "scale"),
        (r"warn|risk|danger|unsafe|crash|fail|threat|attack", "alert"),
        (r"lock|privacy|secret|password|block|ban|encrypted", "lock"),
        (r"shield|safe|protect|guard|defense", "shield"),
        (r"chip|gpu|nvidia|hardware|processor|model", "cpu"),
        (r"server|cloud|data ?center|energy|power|water", "server"),
        (r"brain|memory|learn|reason|think|hallucinat|smart", "brain"),
        (r"chat|prompt|reply|message|text|bot|talk", "chat"),
        (r"watch|see|eye|camera|vision|photo|video|notice", "eye"),
        (r"fast|speed|bolt|instant|boost|agent|auto", "bolt"),
    ]
    for pat, icon in mapping:
        if re.search(pat, low):
            return icon
    return "compass"


def sanitize_svg(raw_svg):
    """Strictly validate any model-generated SVG fragment so nothing unsafe or broken renders."""
    if not isinstance(raw_svg, str) or "<svg" not in raw_svg or len(raw_svg) > 5500:
        return ""
    try:
        # Strip accidental markdown fences
        cleaned = re.sub(r"^```[a-z]*\s*|\s*```$", "", raw_svg.strip(), flags=re.I)
        root = ET.fromstring(cleaned)
    except Exception:
        return ""

    def _strip_ns(tag):
        return tag.split("}", 1)[-1] if "}" in tag else tag

    if _strip_ns(root.tag) != "svg":
        return ""

    def _clean(el):
        tag = _strip_ns(el.tag)
        if tag not in ALLOWED_SVG_TAGS:
            return None
        el.tag = tag
        bad = [k for k in list(el.attrib.keys()) if k not in ALLOWED_SVG_ATTRS or "javascript:" in str(el.attrib[k]).lower() or "url(" in str(el.attrib[k]).lower()]
        for k in bad:
            del el.attrib[k]
        # Disallow raw untrusted inline scripts or events implicitly via tag/attr allowlists
        keep_children = []
        for ch in list(el):
            cleaned_ch = _clean(ch)
            if cleaned_ch is not None:
                keep_children.append(cleaned_ch)
        el[:] = keep_children
        if tag == "text" and el.text:
            el.text = el.text[:28]
        return el

    clean_root = _clean(root)
    if clean_root is None or len(list(clean_root)) < 2:
        return ""
    if "viewBox" not in clean_root.attrib:
        clean_root.attrib["viewBox"] = "0 0 420 260"
    clean_root.attrib["class"] = "custom-svg-art"
    return ET.tostring(clean_root, encoding="unicode")


def _align_beat_spans(beat_texts, words, total):
    """Map script beat strings sequentially onto exact timed WordBoundary word indices."""
    n = len(words)
    if not beat_texts or n == 0:
        return [{"i": 0, "a": 0, "b": max(n - 1, 0), "start": 0.0, "end": max(total, 1.0), "text": "", "role": "hook"}]
    spans = []
    cursor = 0
    for idx, bt in enumerate(beat_texts):
        count = max(len(str(bt["text"]).split()), 1)
        a = min(cursor, n - 1)
        b = min(cursor + count - 1, n - 1) if idx < len(beat_texts) - 1 else n - 1
        if b < a:
            b = a
        cursor = b + 1
        spans.append({
            "i": idx,
            "a": a,
            "b": b,
            "text": " ".join(w for _, w in words[a:b + 1]) or str(bt["text"]),
            "role": bt.get("role", "build"),
            "label": bt.get("label", ""),
        })
    for idx, sp in enumerate(spans):
        sp["start"] = 0.0 if idx == 0 else float(words[sp["a"]][0])
        sp["end"] = float(total) if idx == len(spans) - 1 else max(float(words[spans[idx + 1]["a"]][0]), sp["start"] + 0.45)
    # Clamp strictly monotonic
    for idx in range(len(spans) - 1):
        if spans[idx]["end"] > spans[idx + 1]["start"]:
            spans[idx]["end"] = spans[idx + 1]["start"]
    return spans


def split_short_beats(script, words, total):
    """Build 6-8 tight visual beats from a Chameleon Short script aligned to real WordBoundary timestamps."""
    parts = [
        ("hook", script.get("hook", ""), "HOOK"),
        ("setup", script.get("setup", ""), "CONTEXT"),
        ("rehook_1", script.get("rehook_1", ""), "TWIST"),
        ("proof", script.get("proof", ""), "PROOF"),
        ("rehook_2", script.get("rehook_2", ""), "STAKES"),
        ("answer", script.get("final_answer", ""), "VERDICT"),
    ]
    parts = [(r, t.strip(), lbl) for r, t, lbl in parts if t and t.strip()]
    if not parts:
        # Backwards compatible with hook/body/closer
        parts = [
            ("hook", str(script.get("hook", "")), "HOOK"),
            ("proof", str(script.get("body", "")), "PROOF"),
            ("answer", str(script.get("closer", "")), "VERDICT"),
        ]
    expanded = []
    for role, text, lbl in parts:
        ws = text.split()
        # Split longer middle beats into crisp ~2s visual sub-beats
        if role in ("proof", "setup") and len(ws) >= 12:
            mid = len(ws) // 2
            # Snap near sentence/clause break
            for probe in range(max(4, mid - 3), min(len(ws) - 3, mid + 4)):
                if SENT_END.search(ws[probe - 1]) or ws[probe - 1].endswith((",", ":", ";", "—")):
                    mid = probe
                    break
            expanded.append({"role": role, "text": " ".join(ws[:mid]), "label": lbl})
            expanded.append({"role": role + "_b", "text": " ".join(ws[mid:]), "label": lbl})
        else:
            expanded.append({"role": role, "text": text, "label": lbl})
    return _align_beat_spans(expanded, words, total)


def split_long_beats(segs, words, total):
    """Split a 6-minute documentary into ~20-28 crisp visual boards (10-18s each with internal progressive reveals)."""
    raw = []
    for seg in segs:
        kind = seg.get("kind", "chapter")
        title = seg.get("title", "")
        text = str(seg.get("text", "")).strip()
        if not text:
            continue
        if kind in ("intro", "outro"):
            raw.append({"role": "hook" if kind == "intro" else "answer", "text": text, "label": title or ("INTRO" if kind == "intro" else "FINAL ANSWER")})
            continue
        ws = text.split()
        target = 34  # ~13-15 seconds per board at calm documentary pace
        if len(ws) <= target * 1.35:
            raw.append({"role": seg.get("role", "build"), "text": text, "label": title})
            continue
        pos = 0
        sub_i = 0
        while pos < len(ws):
            end = min(pos + target, len(ws))
            if len(ws) - end < 14:
                end = len(ws)
            elif end < len(ws):
                # Snap to nearest sentence ending
                best = end
                for p in range(max(pos + 16, end - 10), min(len(ws) - 5, end + 10)):
                    if SENT_END.search(ws[p - 1]):
                        best = p
                        break
                end = best
            role = seg.get("role", "build")
            if sub_i == 0 and seg.get("is_rehook"):
                role = "rehook_1" if seg.get("n", 1) == 1 else "rehook_2"
            raw.append({"role": role, "text": " ".join(ws[pos:end]), "label": title})
            pos = end
            sub_i += 1
    return _align_beat_spans(raw, words, total)


def _rule_beat(span, idx, total_beats, profile, title):
    """Smart story-aware fallback planner: reads actual nouns, contrasts, numbers, quotes & roles."""
    text = span["text"]
    low = text.lower()
    role = span["role"]
    engine = profile["engine"]
    is_long = engine == "doc_16x9"
    icon = _pick_icon(text)
    num_tok = _first_num_token(text)
    has_vs = bool(re.search(r"\b(vs\.?|versus|instead|not\s+\w+\s+but|difference|compare|while|wrong)\b", low))
    has_quote = '"' in text or "“" in text or "admitted" in low or "warned" in low or "said" in low
    has_prompt = bool(re.search(r"\b(prompt|chatgpt|claude|gemini|system|token|context|window|model)\b", low))
    has_flow = bool(re.search(r"\b(then|causes?|triggers?|turns into|because|leads to|first|step)\b", low))
    has_time = bool(re.search(r"\b(before|after|today|week|month|year|later|now|first|next)\b", low))
    nums = sorted(_nums(text))

    # Layout rotation keeps KAI visible in every script without sticking to one corner
    host_side = ("right", "left", "bottom_center" if not is_long else "right")[idx % 3]
    trans = TRANSITIONS[idx % len(TRANSITIONS)]

    base = {
        "component": "custom_diagram",
        "kicker": span.get("label") or ("REHOOK" if "rehook" in role else "AI BRIEF"),
        "headline": _short_words(text, 4 if not is_long else 6),
        "subline": text[:90],
        "host_pose": "explain_open",
        "host_layout": host_side,
        "transition": trans,
        "icon": icon,
        "sfx": "whoosh",
        "badge": num_tok or "",
        "items": [],
        "bars": [],
        "nodes": [],
        "custom_svg": "",
    }

    if role == "hook":
        comp = "headline_slam" if profile["opener_layout"] in ("center_slam", "metric_lead") else "doc_highlight" if engine == "dark_investigative" else "myth_bust" if "wrong" in low or "myth" in low else "headline_slam"
        base.update({
            "component": comp,
            "kicker": "BREAKING" if profile["story_type"] == "investigative" else "START HERE",
            "headline": _short_words(title or text, 5),
            "subline": text[:96],
            "host_pose": "hook_curious",
            "host_layout": "right" if profile["opener_layout"] == "split_host_right" else "left" if profile["opener_layout"] == "split_host_left" else "bottom_center" if not is_long else "right",
            "sfx": "sub_hit" if engine == "dark_investigative" else "riser",
            "left_title": "WHAT YOU THINK",
            "left_body": _short_words(text, 4),
            "right_title": "THE REALITY",
            "right_body": "Hold till the end.",
            "doc_tag": "OPEN FILE",
            "doc_excerpt": text[:115],
        })
        return base

    if role == "answer":
        base.update({
            "component": "verdict_loop",
            "kicker": "FINAL ANSWER",
            "headline": _short_words(text, 5),
            "subline": text[:120],
            "host_pose": "verdict_confident",
            "host_layout": "bottom_center" if not is_long else "right",
            "sfx": "chime",
            "badge": "LOOP",
            "items": [text[:68]],
        })
        return base

    if "rehook" in role:
        is_r1 = "1" in role
        comp = "spot_reveal" if (is_r1 and engine in ("dark_investigative", "neo_comic")) else "myth_bust" if has_vs else "doc_highlight" if has_quote and engine != "glass_bento" else "risk_meter" if re.search(r"risk|warn|danger|fail|cost|trust|confiden", low) else "spot_reveal"
        base.update({
            "component": comp,
            "kicker": "WAIT — THE CATCH" if is_r1 else "WHAT ACTUALLY CHANGES",
            "headline": _short_words(text, 4 if not is_long else 6),
            "subline": text[:110],
            "host_pose": "shock_point" if is_r1 else "skeptical_chin",
            "host_layout": "left" if idx % 2 else "right",
            "transition": "zoom_punch",
            "sfx": "riser",
            "badge": num_tok or ("LAYER 1" if is_r1 else "LAYER 2"),
            "meter_pct": 78 if is_r1 else 86,
            "meter_label": "STAKES SHIFT" if is_r1 else "KEY FACTOR",
            "doc_tag": "KEY DETAIL",
            "doc_excerpt": text[:120],
            "left_title": "SURFACE STORY",
            "left_body": "Easy to assume.",
            "right_title": "HIDDEN TURN",
            "right_body": text[:52],
        })
        return base

    if len(nums) >= 2:
        # Ground bars strictly to the real numbers appearing in this narration chunk
        vals = []
        for k, raw in enumerate(nums[:3]):
            try:
                v = float(raw)
                if v > 0:
                    vals.append({"label": f"DATA {k + 1}", "value": v, "display": raw[:8]})
            except ValueError:
                pass
        if len(vals) >= 2:
            base.update({"component": "metric_bars", "kicker": "BY THE NUMBERS", "bars": vals, "host_pose": "evidence_hold", "sfx": "pop"})
            return base

    if num_tok and idx % 2 == 1:
        base.update({"component": "big_stat", "stat_big": num_tok, "stat_label": _short_words(text, 4), "host_pose": "evidence_hold", "sfx": "shutter"})
        return base
    if has_vs:
        base.update({
            "component": "vs_split",
            "kicker": "THE SPLIT",
            "left_title": "OLD WAY",
            "left_body": _short_words(text, 4),
            "right_title": "WHAT'S REAL",
            "right_body": "Watch the shift.",
            "host_pose": "skeptical_chin",
            "sfx": "whoosh",
        })
        return base
    if has_quote:
        base.update({"component": "quote_focus", "kicker": "KEY SIGNAL", "quote_text": text[:125], "quote_by": "REPORTED", "host_pose": "evidence_hold", "sfx": "shutter"})
        return base
    if has_prompt and engine in ("glass_bento", "doc_16x9"):
        base.update({
            "component": "terminal_code",
            "kicker": "INSIDE THE MODEL",
            "code_lines": [f"> INPUT: {_short_words(text, 4)}", "· PROCESS: PATTERN MATCH", "· RESULT: WATCH THIS"],
            "host_pose": "explain_open",
            "sfx": "type_tick",
        })
        return base
    if has_flow:
        ws = [w for w in re.sub(r"[^A-Za-z0-9 ]", " ", text).split() if len(w) > 3]
        n1 = (ws[0] if len(ws) > 0 else "INPUT").upper()[:12]
        n2 = (ws[len(ws) // 2] if len(ws) > 2 else "MODEL").upper()[:12]
        n3 = (ws[-1] if len(ws) > 1 else "IMPACT").upper()[:12]
        base.update({"component": "flow_chain", "kicker": "HOW IT UNFOLDS", "nodes": [n1, n2, n3], "host_pose": "explain_open", "sfx": "pop"})
        return base
    if has_time:
        base.update({"component": "timeline_steps", "kicker": "TIMELINE", "items": ["BEFORE", _short_words(text, 3), "WHAT'S NEXT"], "host_pose": "hook_curious", "sfx": "pop"})
        return base
    if idx % 3 == 0:
        base.update({"component": "layer_stack", "kicker": "UNDER THE HOOD", "items": ["SURFACE CLAIM", "REAL MECHANISM", "USER IMPACT"], "host_pose": "explain_open", "sfx": "whoosh"})
        return base
    if idx % 3 == 1:
        base.update({"component": "checklist_grid", "kicker": "CHECKLIST", "items": [text[:44], "Verify before trusting"], "host_pose": "evidence_hold", "sfx": "pop"})
        return base
    return base


def _sanitize_beat(raw, fallback, span, prev_comp, engine):
    """Validate model storyboard JSON strictly: allowlists, lengths, anti-repeat, zero invented numbers."""
    allowed_nums = _nums(span["text"])
    out = dict(fallback)
    if not isinstance(raw, dict):
        return out

    comp = raw.get("component")
    if comp in COMPONENTS and comp != prev_comp:
        out["component"] = comp
    if raw.get("host_pose") in KAI_POSES:
        out["host_pose"] = raw["host_pose"]
    if raw.get("host_layout") in HOST_LAYOUTS:
        out["host_layout"] = raw["host_layout"]
    if raw.get("transition") in TRANSITIONS:
        out["transition"] = raw["transition"]
    if raw.get("icon") in ICON_KINDS:
        out["icon"] = raw["icon"]
    if raw.get("sfx") in ("whoosh", "pop", "riser", "sub_hit", "type_tick", "shutter", "chime"):
        out["sfx"] = raw["sfx"]

    # Force answer beat to stay verdict_loop so the ending always feels decisive + loop-ready
    if span["role"] == "answer":
        out["component"] = "verdict_loop"
        out["host_pose"] = "verdict_confident"
        out["sfx"] = "chime"

    for key, lim in (
        ("kicker", 24), ("headline", 44), ("subline", 115), ("badge", 16),
        ("doc_tag", 20), ("doc_excerpt", 130), ("left_title", 20), ("left_body", 64),
        ("right_title", 20), ("right_body", 64), ("quote_text", 135), ("quote_by", 26),
        ("stat_big", 12), ("stat_label", 36), ("meter_label", 24),
    ):
        val = raw.get(key)
        if isinstance(val, str) and val.strip():
            # Reject invented numbers in visible text fields
            if _nums(val) - allowed_nums:
                continue
            out[key] = val.strip()[:lim]

    if isinstance(raw.get("meter_pct"), (int, float)):
        out["meter_pct"] = max(10, min(98, int(raw["meter_pct"])))

    for lk, lim_n, lim_s in (("items", 4, 62), ("nodes", 4, 18), ("code_lines", 4, 38)):
        arr = raw.get(lk)
        if isinstance(arr, list):
            clean = []
            for x in arr[:lim_n]:
                xs = str(x).strip()[:lim_s]
                if xs and not (_nums(xs) - allowed_nums):
                    clean.append(xs)
            if clean:
                out[lk] = clean

    if out["component"] == "metric_bars":
        bars = raw.get("bars")
        valid = []
        if isinstance(bars, list):
            for row in bars[:3]:
                if isinstance(row, dict):
                    lbl = str(row.get("label", "")).strip().upper()[:14]
                    disp = str(row.get("display", "")).strip()[:10]
                    try:
                        val = float(row.get("value", 0))
                    except (TypeError, ValueError):
                        continue
                    if lbl and disp and val > 0 and not (_nums(disp) - allowed_nums):
                        valid.append({"label": lbl, "value": val, "display": disp})
        if len(valid) >= 2:
            out["bars"] = valid
        else:
            out["component"] = fallback["component"] if fallback["component"] != "metric_bars" else "big_stat"

    # Optional bespoke per-script SVG illustration
    if isinstance(raw.get("custom_svg"), str) and raw["custom_svg"].strip():
        safe_svg = sanitize_svg(raw["custom_svg"])
        if safe_svg:
            out["custom_svg"] = safe_svg
            if out["component"] == "custom_diagram":
                pass  # already set
    elif out["component"] == "custom_diagram" and not out.get("custom_svg"):
        # Clean icon fallback if custom SVG was omitted/invalid
        out["custom_svg"] = ""

    # Avoid two identical consecutive components even after validation
    if out["component"] == prev_comp and span["role"] != "answer":
        alts = [c for c in ("spot_reveal", "flow_chain", "vs_split", "doc_highlight", "big_stat", "layer_stack") if c != prev_comp]
        out["component"] = alts[span["i"] % len(alts)]

    # Keep long-form doc crisp with host on side
    if engine == "doc_16x9" and out["host_layout"] == "bottom_center":
        out["host_layout"] = "right" if span["i"] % 2 else "left"

    return out


def _call_gemini_director(spans, title, profile, models):
    import requests
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        return None
    pal = profile["palette"]
    is_long = profile["engine"] == "doc_16x9"
    fmt = "1920x1080 widescreen documentary" if is_long else "1080x1920 vertical YouTube Short"
    lines = "\n".join(
        f'[{s["i"]}] role={s["role"]} ({s["end"] - s["start"]:.1f}s): "{s["text"][:230]}"'
        for s in spans
    )
    prompt = f"""You are the visual art director for "Ur Daily AI" (host: KAI, a minimalist tech analyst).
Your #1 job: make THIS script look uniquely designed for ITS exact story — never a repeated template.

TITLE: {title}
FORMAT: {fmt}
VISUAL WORLD: {profile['engine']} (palette: bg={pal['bg']}, card={pal['card']}, accent={pal['accent']}, accent2={pal['accent2']}, ink={pal['ink']})
STORY TYPE: {profile['story_type']} | HOOK ARCHETYPE: {profile['hook_archetype']}

Design ONE unique visual board per beat index below:
{lines}

Allowed `component` values (NEVER repeat the same component back-to-back!):
- headline_slam (bold hook slam)
- doc_highlight (angled memo/filing with highlighted `doc_excerpt` + `doc_tag`)
- vs_split (`left_title`, `left_body`, `right_title`, `right_body`)
- metric_bars (ONLY if beat quotes >=2 real numbers: `bars`: [{{"label","value","display"}}])
- big_stat (`stat_big`, `stat_label`)
- flow_chain (`nodes`: 2-4 short steps showing cause->effect)
- timeline_steps (`items`: 2-4 milestone labels)
- quote_focus (`quote_text`, `quote_by`)
- risk_meter (`meter_pct` 10..98, `meter_label`)
- layer_stack (`items`: 2-3 stacked conceptual layers)
- checklist_grid (`items`: 2-4 crisp bullet takeaways)
- terminal_code (`code_lines`: 2-4 mock prompt/system lines)
- myth_bust (`left_title`/`left_body` myth crossed out vs `right_title`/`right_body` truth)
- spot_reveal (dramatic reveal card for rehook_1 / rehook_2)
- custom_diagram (write a clean simple flat-vector `custom_svg` metaphor with viewBox="0 0 420 240", using only rect/circle/ellipse/path/line/polygon/text, palette colors {pal['accent']}, {pal['accent2']}, {pal['ink']})
- verdict_loop (use for role=answer)

Allowed `host_pose`: hook_curious | shock_point | skeptical_chin | explain_open | evidence_hold | verdict_confident
Allowed `host_layout`: left | right | bottom_center | corner_pip | full_stage
Allowed `transition`: slide_up | zoom_punch | wipe_left | fade_scale | snap_tilt
Allowed `icon`: brain | shield | gavel | cpu | lock | eye | bolt | server | chat | scale | alert | compass
Allowed `sfx`: whoosh | pop | riser | sub_hit | type_tick | shutter | chime

STRICT RULES:
1. NEVER invent ANY number. Every digit in visible text/stats/bars must appear verbatim in that beat's quoted text.
2. Give `rehook_1` and `rehook_2` dramatic shifts (`transition:"zoom_punch"`, `sfx:"riser"`, fresh `component`, `host_pose:"shock_point"` or `"skeptical_chin"`).
3. Include at least 1 bespoke `custom_diagram` with a clean `custom_svg` visual metaphor tailored strictly to this script!
4. Keep `kicker` <= 3 words, `headline` <= 5 words (<= 7 on doc_16x9), `subline` <= 12 words.

Return JSON ONLY:
{{"beats": [{{"i":0,"component":"","kicker":"","headline":"","subline":"","badge":"","host_pose":"","host_layout":"","transition":"","icon":"","sfx":"","doc_tag":"","doc_excerpt":"","left_title":"","left_body":"","right_title":"","right_body":"","quote_text":"","quote_by":"","stat_big":"","stat_label":"","meter_pct":70,"meter_label":"","items":[],"nodes":[],"code_lines":[],"bars":[],"custom_svg":""}}]}}"""

    for model in (models or ["gemini-flash-latest", "gemini-flash-lite-latest"]):
        try:
            r = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                headers={"x-goog-api-key": key},
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": 0.8},
                },
                timeout=90,
            )
            r.raise_for_status()
            data = json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
            rows = data.get("beats") if isinstance(data, dict) else data
            if isinstance(rows, list):
                return {int(x["i"]): x for x in rows if isinstance(x, dict) and str(x.get("i", "")).isdigit()}
        except Exception as e:
            print(f"chameleon director: {model} failed:", type(e).__name__, str(e)[:100])
    return None


def plan_beats(spans, title, profile, models=None):
    """Return validated, script-specific visual beats aligned to exact timed spans."""
    ai_map = {}
    if os.getenv("CHAMELEON_DIRECTOR", "ai") != "rules" and os.getenv("GEMINI_API_KEY"):
        batch_size = 12
        for s in range(0, len(spans), batch_size):
            got = _call_gemini_director(spans[s:s + batch_size], title, profile, models)
            if got:
                ai_map.update(got)

    beats = []
    prev_comp = ""
    for idx, sp in enumerate(spans):
        fb = _rule_beat(sp, idx, len(spans), profile, title)
        raw = ai_map.get(sp["i"])
        b = _sanitize_beat(raw, fb, sp, prev_comp, profile["engine"])
        b.update({
            "i": idx,
            "a": sp["a"],
            "b": sp["b"],
            "start": sp["start"],
            "end": sp["end"],
            "role": sp["role"],
            "narration": sp["text"],
        })
        beats.append(b)
        prev_comp = b["component"]

    mode = "gemini+rules" if ai_map else "semantic-rules"
    comps = [b["component"] for b in beats]
    print(f"chameleon director ({profile['engine']} / {profile['palette_name']}): {len(beats)} beats [{mode}] -> {comps}")
    return beats
