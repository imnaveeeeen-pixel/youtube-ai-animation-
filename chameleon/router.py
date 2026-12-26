"""Story-Type Router & Anti-Repetition Memory for Ur Daily AI.

Routes every script to the visual engine, palette variant, hook archetype,
opener layout, and procedural music bed that best fit THAT story — while
ensuring no two back-to-back videos feel like a repeated template.
"""
import hashlib
import re

STORY_PATTERNS = {
    "investigative": re.compile(
        r"\b(sues?|sued|lawsuit|court|filing|whistleblow\w*|leak\w*|resign\w*|quits?|fired|"
        r"ftc|ban|banned|block\w*|secret\w*|caught|cheat\w*|scandal|safety|risk|breach|hack\w*|"
        r"weapon\w*|regulator\w*|congress|warns?|rogue|incident|steal\w*|admit\w*)\b",
        re.I,
    ),
    "launch_compare": re.compile(
        r"\b(vs\.?|versus|compare\w*|comparison|launch\w*|release\w*|unveil\w*|new model|"
        r"gpt|claude|gemini|benchmark|faster|speed|feature|update|app|tool|mac|iphone|android|"
        r"cost|price|free|tier|coding agent|computer use|voice control|you can now)\b",
        re.I,
    ),
    "myth_debate": re.compile(
        r"\b(myth|truth|actually|think|wrong|believe|why|who is responsible|memory|remember|"
        r"hallucinat\w*|lie|lies|trust|bias|jobs?|replace|copyright|learn|how does|mistake|"
        r"bubble|worth it|really)\b",
        re.I,
    ),
}

ENGINE_FOR_TYPE = {
    "investigative": "dark_investigative",
    "launch_compare": "glass_bento",
    "myth_debate": "paper_collage",
    "viral_fact": "neo_comic",
    "doc_deep": "doc_16x9",
}

MUSIC_FOR_ENGINE = {
    "dark_investigative": "tense_pulse",
    "glass_bento": "bright_synth",
    "paper_collage": "editorial_tick",
    "neo_comic": "minimal_lofi",
    "doc_16x9": "minimal_lofi",
}

PALETTES = {
    "dark_investigative": [
        {"name": "crimson_navy", "bg": "#0A0F1A", "bg2": "#131C2E", "card": "#111827", "ink": "#F8FAFC", "muted": "#94A3B8", "accent": "#EF5A4B", "accent2": "#FFC933", "good": "#1EC48E", "line": "rgba(148,163,184,0.16)"},
        {"name": "amber_obsidian", "bg": "#0E0F13", "bg2": "#1A1B22", "card": "#16181F", "ink": "#FAFAF9", "muted": "#A8A29E", "accent": "#F59E0B", "accent2": "#38BDF8", "good": "#34D399", "line": "rgba(245,158,11,0.14)"},
        {"name": "ice_dossier", "bg": "#08121E", "bg2": "#0F2238", "card": "#0D1C2E", "ink": "#F1F5F9", "muted": "#93C5FD", "accent": "#38BDF8", "accent2": "#FB7185", "good": "#2DD4BF", "line": "rgba(56,189,248,0.16)"},
    ],
    "glass_bento": [
        {"name": "aurora_slate", "bg": "#0D1526", "bg2": "#192642", "card": "rgba(30,41,59,0.72)", "ink": "#F8FAFC", "muted": "#94A3B8", "accent": "#22D3EE", "accent2": "#1EC48E", "good": "#1EC48E", "line": "rgba(148,163,184,0.22)"},
        {"name": "indigo_glass", "bg": "#111127", "bg2": "#211E44", "card": "rgba(39,36,72,0.72)", "ink": "#F8FAFC", "muted": "#C4B5FD", "accent": "#818CF8", "accent2": "#FBBF24", "good": "#34D399", "line": "rgba(165,180,252,0.22)"},
        {"name": "emerald_studio", "bg": "#071A1A", "bg2": "#103230", "card": "rgba(15,44,43,0.76)", "ink": "#F0FDFA", "muted": "#99F6E4", "accent": "#1EC48E", "accent2": "#FACC15", "good": "#2DD4BF", "line": "rgba(94,234,212,0.22)"},
    ],
    "paper_collage": [
        {"name": "newsprint_coral", "bg": "#F4EFE4", "bg2": "#E8E0CE", "card": "#FCFBF7", "ink": "#141619", "muted": "#525660", "accent": "#E85346", "accent2": "#F6C328", "good": "#148F68", "line": "rgba(20,22,25,0.18)"},
        {"name": "archival_teal", "bg": "#EFECE5", "bg2": "#E2DDD0", "card": "#FFFEF9", "ink": "#141619", "muted": "#4B5563", "accent": "#0F766E", "accent2": "#F59E0B", "good": "#15803D", "line": "rgba(20,22,25,0.18)"},
        {"name": "zine_cobalt", "bg": "#F2F0EA", "bg2": "#E3E2DA", "card": "#FFFFFF", "ink": "#111318", "muted": "#4B5563", "accent": "#2563EB", "accent2": "#FB923C", "good": "#059669", "line": "rgba(17,19,24,0.18)"},
    ],
    "neo_comic": [
        {"name": "cream_mint", "bg": "#F6F2E7", "bg2": "#EBE4D2", "card": "#FFFFFF", "ink": "#141619", "muted": "#4B505B", "accent": "#1EC48E", "accent2": "#FFC933", "good": "#1EC48E", "line": "#141619"},
        {"name": "coral_pop", "bg": "#FFF6ED", "bg2": "#FFE7D4", "card": "#FFFFFF", "ink": "#141619", "muted": "#52525B", "accent": "#EF5A4B", "accent2": "#FACC15", "good": "#16A34A", "line": "#141619"},
        {"name": "sky_zap", "bg": "#EFF6FF", "bg2": "#DBEAFE", "card": "#FFFFFF", "ink": "#141619", "muted": "#475569", "accent": "#0EA5E9", "accent2": "#F59E0B", "good": "#10B981", "line": "#141619"},
    ],
    "doc_16x9": [
        {"name": "studio_slate", "bg": "#0B1120", "bg2": "#131D33", "card": "#162033", "ink": "#F8FAFC", "muted": "#94A3B8", "accent": "#22D3EE", "accent2": "#FFC933", "good": "#1EC48E", "line": "rgba(148,163,184,0.20)"},
        {"name": "warm_editorial", "bg": "#151419", "bg2": "#221F28", "card": "#1F1D25", "ink": "#FAF7F2", "muted": "#B8B2A6", "accent": "#F59E0B", "accent2": "#EF5A4B", "good": "#34D399", "line": "rgba(250,247,242,0.16)"},
        {"name": "deep_forest", "bg": "#0A1718", "bg2": "#122728", "card": "#122425", "ink": "#F0FDFA", "muted": "#99B8B6", "accent": "#1EC48E", "accent2": "#FBBF24", "good": "#2DD4BF", "line": "rgba(153,184,182,0.18)"},
    ],
}

HOOK_ARCHETYPES = ("myth_break", "hidden_detail", "personal_stake", "impossible_claim", "contradiction")
OPENER_LAYOUTS = ("center_slam", "split_host_left", "split_host_right", "evidence_zoom", "metric_lead")


def classify_story(text, is_long=False, hint=""):
    """Score script text to determine the strongest natural visual storytelling mode."""
    if is_long:
        return "doc_deep"
    if hint in ENGINE_FOR_TYPE:
        return hint
    scores = {k: len(p.findall(text or "")) for k, p in STORY_PATTERNS.items()}
    best = max(scores, key=scores.get)
    if scores[best] == 0:
        return "viral_fact"
    return best


def _seed_idx(title, salt=""):
    digest = hashlib.sha256(f"{title}|{salt}".encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


def _pick_fresh(options, blocked, seed):
    available = [o for o in options if o not in blocked]
    pool = available or list(options)
    return pool[seed % len(pool)]


def choose_style(title, body_text, style_log=None, is_long=False, story_type_hint=""):
    """Select a complete, non-repetitive visual + audio identity for this single script."""
    log = list(style_log or [])[-10:]
    last = log[-1] if log else {}
    recent_engines = [x.get("engine") for x in log[-2:]]
    recent_palettes = [x.get("palette") for x in log[-3:]]
    recent_hooks = [x.get("hook_archetype") for x in log[-2:]]
    recent_openers = [x.get("opener_layout") for x in log[-2:]]
    recent_beds = [x.get("music_bed") for x in log[-1:]]

    story_type = classify_story(f"{title} {body_text}", is_long=is_long, hint=story_type_hint)
    seed = _seed_idx(title, str(len(log)))

    if is_long:
        engine = "doc_16x9"
        music_candidates = ["minimal_lofi", "editorial_tick", "tense_pulse"]
        music_bed = _pick_fresh(music_candidates, set(recent_beds), seed + 5)
    else:
        natural = ENGINE_FOR_TYPE[story_type]
        short_engines = ["dark_investigative", "glass_bento", "paper_collage", "neo_comic"]
        if natural == last.get("engine"):
            # Rotate to the next best fitting style so two consecutive Shorts never look cloned
            ranked = [e for e in short_engines if e != last.get("engine") and e not in recent_engines[-1:]]
            engine = ranked[seed % len(ranked)]
        else:
            engine = natural
        natural_bed = MUSIC_FOR_ENGINE[engine]
        if natural_bed == last.get("music_bed"):
            alt_beds = [b for b in ("tense_pulse", "bright_synth", "editorial_tick", "minimal_lofi") if b != last.get("music_bed")]
            music_bed = alt_beds[seed % len(alt_beds)]
        else:
            music_bed = natural_bed

    pal_options = PALETTES[engine]
    pal_names = [p["name"] for p in pal_options]
    picked_pal_name = _pick_fresh(pal_names, set(recent_palettes), seed + 11)
    palette = next(p for p in pal_options if p["name"] == picked_pal_name)

    hook_archetype = _pick_fresh(HOOK_ARCHETYPES, set(recent_hooks), seed + 17)
    opener_layout = _pick_fresh(OPENER_LAYOUTS, set(recent_openers), seed + 23)

    profile = {
        "story_type": story_type,
        "engine": engine,
        "palette": palette,
        "palette_name": palette["name"],
        "hook_archetype": hook_archetype,
        "opener_layout": opener_layout,
        "music_bed": music_bed,
    }
    return profile


def log_entry(profile, title="", format_name="short"):
    return {
        "format": format_name,
        "title": title[:60],
        "story_type": profile["story_type"],
        "engine": profile["engine"],
        "palette": profile["palette_name"],
        "hook_archetype": profile["hook_archetype"],
        "opener_layout": profile["opener_layout"],
        "music_bed": profile["music_bed"],
    }
