"""Storyboard planner for UrDailyAi's neo-brutalist comic-infographic videos.

Maps timed narration words -> structured Wallet-Quirks-style scenes (kicker, headline,
theme, archetype, tilted callout badges, host pose, AI comic spot-art prompt, verified
chart/comparison data). Falls back cleanly to a smart rule-based planner if Gemini is
offline or returns invalid output.
"""
import json
import os
import re

THEMES = ("cream_dots", "coral_rays", "yellow_rays", "graph_paper", "dark_spotlight", "mint_stripes")
ARCHETYPES = ("hero_card", "sunburst_action", "bar_chart", "spotlight_reveal", "comparison_rule", "quote_stat", "chapter_card", "cta_outro")
POSES = ("shrug", "shocked", "magnifying", "coffee", "point")
ICON_KINDS = ("chip", "phone", "money", "warning", "rocket", "lock", "scale", "screen", "spark")

STOP_WORDS = set("the and for with from that this are was were will has have its new says say how why what who can after over into about more than out you your just".split())
SENT_END = re.compile(r"[.!?]['\")]*$")


def _nums(text):
    return set(re.findall(r"\d+(?:\.\d+)?", (text or "").replace(",", "")))


def _pick_icon(text):
    low = (text or "").lower()
    checks = [
        (r"dollar|billion|million|price|cost|money|fund|pay|invest|free|revenue", "money"),
        (r"phone|app|android|iphone|pixel|mobile|chat", "phone"),
        (r"lock|privacy|security|hack|secret|ban|block|password", "lock"),
        (r"warn|risk|danger|scam|unsafe|threat|crash|problem", "warning"),
        (r"law|court|sue|lawsuit|ftc|regulat|judge|policy|rule", "scale"),
        (r"launch|release|unveil|new|debut|fast|boost|agent", "rocket"),
        (r"screen|browser|search|computer|laptop|tool|model|website", "screen"),
        (r"chip|gpu|nvidia|hardware|data center|server", "chip"),
    ]
    for pat, kind in checks:
        if re.search(pat, low):
            return kind
    return "spark"


def _extract_badge_num(text):
    m = re.search(r"(\$?\d[\d,.]*\s?(?:%|B|M|K|billion|million|x)?)", text or "", re.I)
    if not m:
        return ""
    val = m.group(1).strip()
    val = re.sub(r"\s*billion", "B", val, flags=re.I)
    val = re.sub(r"\s*million", "M", val, flags=re.I)
    return val.upper()[:10]


def _keywords_phrase(text, max_words=4):
    cleaned = re.sub(r"[^A-Za-z0-9$%'. -]", " ", text or "")
    words = [w for w in cleaned.split() if len(w) > 1]
    if not words:
        return "AI UPDATE"
    return " ".join(words[:max_words]).upper()


def _split_short_beats(words, total):
    """Split a ~25-35s Short into 5-6 crisp visual beats (last beat = CTA outro)."""
    if not words:
        return [{"start": 0.0, "end": max(total, 5.0), "a": 0, "b": 0, "text": ""}]
    n = len(words)
    # Try to keep last CTA sentence ("like", "comment", "subscribe") as its own outro beat
    cta_idx = None
    for i in range(max(n // 2, 1), n):
        if re.search(r"\b(comment|subscribe|follow|hit\s+like)\b", words[i][1], re.I):
            # Walk back to start of that sentence if close
            start = i
            while start > max(n // 2, 1) and not SENT_END.search(words[start - 1][1]):
                start -= 1
            if n - start >= 3:
                cta_idx = start
            break

    body_end = cta_idx if cta_idx is not None else max(n - 6, n // 2)
    target_beats = 4 if body_end < 36 else 5
    chunk_sz = max(body_end / target_beats, 6.0)
    spans = []
    cur = 0
    while cur < body_end:
        nxt = min(body_end, int(round(cur + chunk_sz)))
        # Snap slightly forward/back to sentence end or punctuation if close
        best = nxt
        for probe in range(max(cur + 4, nxt - 3), min(body_end, nxt + 4)):
            if probe > 0 and (SENT_END.search(words[probe - 1][1]) or words[probe - 1][1].endswith((",", ":", ";"))):
                best = probe
                break
        if best <= cur:
            best = min(body_end, cur + 6)
        if body_end - best < 5:
            best = body_end
        spans.append((cur, best - 1))
        cur = best

    if body_end < n:
        spans.append((body_end, n - 1))

    beats = []
    for i, (a, b) in enumerate(spans):
        st = 0.0 if i == 0 else words[a][0]
        en = total if i == len(spans) - 1 else words[spans[i + 1][0]][0]
        txt = " ".join(w for _, w in words[a:b + 1])
        beats.append({"i": i, "a": a, "b": b, "start": st, "end": max(en, st + 0.5), "text": txt, "is_cta": i == len(spans) - 1})
    return beats


def _split_long_beats(segs, words, total):
    """Build paced 16:9 widescreen beats from longform segments (~15-22s per visual beat)."""
    beats = []
    cursor = 0
    for seg in segs:
        seg_words = seg.get("text", "").split()
        count = len(seg_words)
        a0 = min(cursor, max(len(words) - 1, 0))
        a1 = min(cursor + count - 1, max(len(words) - 1, 0))
        cursor += count
        if not words or count <= 0:
            continue
        kind = seg.get("kind", "story")
        title = seg.get("title", "")
        outlet = seg.get("outlet", "")
        if kind == "intro":
            beats.append({
                "i": len(beats), "a": a0, "b": a1,
                "start": 0.0 if not beats else words[a0][0],
                "end": words[a1][0] + 0.4,
                "text": seg["text"], "kind": "intro", "headline_hint": title, "outlet": outlet, "is_cta": False,
            })
        elif kind == "outro":
            beats.append({
                "i": len(beats), "a": a0, "b": a1,
                "start": words[a0][0], "end": total,
                "text": seg["text"], "kind": "outro", "headline_hint": title, "outlet": outlet, "is_cta": True,
            })
        else:
            # Chapter opener (~5s / ~14 words) + 3-4 visual beats across the story narration
            n_seg = a1 - a0 + 1
            ch_end = min(a0 + 13, a1)
            sub_spans = [(a0, ch_end, True)]
            rem_start = ch_end + 1
            if rem_start <= a1:
                rem = a1 - rem_start + 1
                parts = 3 if rem >= 75 else 2 if rem >= 35 else 1
                step = rem / parts
                pcur = rem_start
                for pi in range(parts):
                    pnxt = a1 if pi == parts - 1 else min(a1, int(round(pcur + step)))
                    if pnxt >= pcur:
                        sub_spans.append((pcur, pnxt, False))
                    pcur = pnxt + 1
            for si, (sa, sb, is_ch) in enumerate(sub_spans):
                st = words[sa][0]
                en = words[min(sb + 1, len(words) - 1)][0] if sb + 1 < len(words) else total
                txt = " ".join(w for _, w in words[sa:sb + 1])
                beats.append({
                    "i": len(beats), "a": sa, "b": sb,
                    "start": st, "end": max(en, st + 0.5),
                    "text": txt,
                    "kind": "chapter" if is_ch else ("takeaway" if si == len(sub_spans) - 1 else "story"),
                    "chapter_num": seg.get("n", 1),
                    "headline_hint": title,
                    "outlet": outlet,
                    "is_cta": False,
                })
    # Fix monotonic end boundaries cleanly
    for i in range(len(beats) - 1):
        beats[i]["end"] = max(beats[i]["start"] + 0.4, beats[i + 1]["start"])
    if beats:
        beats[0]["start"] = 0.0
        beats[-1]["end"] = total
    return beats


def _rule_short_scene(beat, n, total_beats, title, script_meta):
    txt = beat["text"]
    if beat.get("is_cta"):
        return {
            "archetype": "cta_outro",
            "theme": "cream_dots",
            "kicker": "DAILY AI NEWS",
            "headline": "URDAILYAI",
            "subline": "Daily AI news & updates.",
            "cta_like": "felt that too",
            "cta_comment": (script_meta.get("cta_comment") or "your take below")[:26],
            "host_pose": "coffee",
            "use_ai_art": False,
            "art_prompt": "",
            "badges": [],
            "icon": "spark",
        }
    badge_num = _extract_badge_num(txt) or _extract_badge_num(title)
    icon = _pick_icon(txt)
    if n == 0:
        return {
            "archetype": "hero_card",
            "theme": "cream_dots",
            "kicker": "AI NEWS",
            "headline": _keywords_phrase(txt, 3),
            "corner_tag": badge_num or "NEW!",
            "host_pose": "shocked",
            "use_ai_art": True,
            "art_prompt": f"simple comic object illustrating: {txt[:120]}",
            "badges": [],
            "icon": icon,
        }
    if n == 1:
        return {
            "archetype": "sunburst_action",
            "theme": "coral_rays",
            "kicker": "WAIT A SECOND...",
            "headline": _keywords_phrase(txt, 3),
            "host_pose": "shocked",
            "use_ai_art": True,
            "art_prompt": f"dramatic simple comic scene showing: {txt[:120]}",
            "badges": [badge_num] if badge_num else [],
            "icon": icon,
        }
    if n == 2:
        return {
            "archetype": "sunburst_action",
            "theme": "yellow_rays",
            "kicker": "THE REALITY",
            "headline": _keywords_phrase(txt, 3),
            "host_pose": "shrug",
            "use_ai_art": False,
            "art_prompt": "",
            "badges": ["NO HYPE", "JUST FACTS"],
            "icon": icon,
        }
    if n == total_beats - 2:
        return {
            "archetype": "comparison_rule",
            "theme": "mint_stripes",
            "kicker": "SIMPLE RULE",
            "headline": "WHAT MATTERS",
            "host_pose": "coffee",
            "use_ai_art": False,
            "art_prompt": "",
            "good_title": "REAL IMPACT",
            "good_sub": _keywords_phrase(txt, 3).title(),
            "bad_title": "MARKETING HYPE",
            "bad_sub": "Skip the buzzwords.",
            "rule_pill": "URDAILYAI RULE: CHECK THE FACTS",
            "badges": [],
            "icon": icon,
        }
    return {
        "archetype": "spotlight_reveal",
        "theme": "dark_spotlight",
        "kicker": "MEANWHILE...",
        "headline": _keywords_phrase(txt, 4),
        "secret_pill": (badge_num or _keywords_phrase(txt, 2))[:18],
        "host_pose": "magnifying",
        "use_ai_art": False,
        "art_prompt": "",
        "badges": [],
        "icon": icon,
    }


def _rule_long_scene(beat, n, title):
    txt = beat["text"]
    kind = beat.get("kind", "story")
    icon = _pick_icon(txt + " " + beat.get("headline_hint", ""))
    num = _extract_badge_num(txt)
    if beat.get("is_cta"):
        return {
            "archetype": "cta_outro",
            "theme": "cream_dots",
            "kicker": "THANKS FOR WATCHING",
            "headline": "URDAILYAI",
            "subline": "Daily AI news & updates.",
            "cta_like": "found it useful",
            "cta_comment": "your biggest question",
            "host_pose": "coffee",
            "use_ai_art": False,
            "art_prompt": "",
            "badges": [],
            "icon": "spark",
        }
    if kind == "intro":
        return {
            "archetype": "hero_card",
            "theme": "cream_dots",
            "kicker": "WEEKLY AI EXPLAINER",
            "headline": _keywords_phrase(title, 6),
            "corner_tag": "DEEP DIVE",
            "host_pose": "point",
            "use_ai_art": True,
            "art_prompt": f"editorial comic illustration of: {title[:120]}",
            "badges": [],
            "icon": icon,
        }
    if kind == "chapter":
        ch = beat.get("chapter_num", 1)
        return {
            "archetype": "chapter_card",
            "theme": "coral_rays" if ch % 2 else "yellow_rays",
            "kicker": f"PART {ch:02d}",
            "headline": (beat.get("headline_hint") or _keywords_phrase(txt, 5)).upper()[:48],
            "subline": f"via {beat['outlet']}" if beat.get("outlet") else "Key breakdown",
            "host_pose": "point" if ch % 2 else "shrug",
            "use_ai_art": False,
            "art_prompt": "",
            "badges": [num] if num else [],
            "icon": icon,
        }
    if kind == "takeaway":
        return {
            "archetype": "comparison_rule",
            "theme": "mint_stripes",
            "kicker": "WHAT THIS MEANS FOR YOU",
            "headline": _keywords_phrase(beat.get("headline_hint") or txt, 4),
            "host_pose": "coffee",
            "use_ai_art": False,
            "art_prompt": "",
            "good_title": "PAY ATTENTION",
            "good_sub": _keywords_phrase(txt, 4).title(),
            "bad_title": "IGNORE NOISE",
            "bad_sub": "Watch real adoption, not demos.",
            "rule_pill": f"PART {beat.get('chapter_num', 1):02d} TAKEAWAY",
            "badges": [],
            "icon": icon,
        }
    # Rotate rich story visuals: hero AI art -> spotlight -> stat/quote
    slot = n % 3
    if slot == 0:
        return {
            "archetype": "hero_card",
            "theme": "graph_paper" if num else "cream_dots",
            "kicker": (beat.get("outlet") or "KEY DETAIL").upper()[:20],
            "headline": _keywords_phrase(txt, 4),
            "corner_tag": num or "FACT CHECK",
            "host_pose": "point",
            "use_ai_art": True,
            "art_prompt": f"editorial comic scene showing: {txt[:130]}",
            "badges": [],
            "icon": icon,
        }
    if slot == 1:
        return {
            "archetype": "spotlight_reveal",
            "theme": "dark_spotlight",
            "kicker": "ZOOMING IN...",
            "headline": _keywords_phrase(txt, 4),
            "secret_pill": (num or _keywords_phrase(txt, 2))[:18],
            "host_pose": "magnifying",
            "use_ai_art": True,
            "art_prompt": f"simple comic illustration symbolizing: {txt[:120]}",
            "badges": [],
            "icon": icon,
        }
    return {
        "archetype": "quote_stat",
        "theme": "graph_paper",
        "kicker": "THE BIG PICTURE",
        "headline": _keywords_phrase(txt, 4),
        "stat_big": num or "KEY SHIFT",
        "stat_label": _keywords_phrase(beat.get("headline_hint") or txt, 4),
        "host_pose": "shrug",
        "use_ai_art": False,
        "art_prompt": "",
        "badges": [beat["outlet"].upper()] if beat.get("outlet") else [],
        "icon": icon,
    }


def _sanitize_scene(sc, beat, fallback):
    """Enforce allowed enums, safe text lengths, and strict number grounding."""
    allowed_nums = _nums(beat["text"])
    out = dict(fallback)
    if not isinstance(sc, dict):
        return out

    if sc.get("archetype") in ARCHETYPES and sc.get("archetype") != "cta_outro":
        out["archetype"] = sc["archetype"]
    if sc.get("theme") in THEMES:
        out["theme"] = sc["theme"]
    if sc.get("host_pose") in POSES:
        out["host_pose"] = sc["host_pose"]
    if sc.get("icon") in ICON_KINDS:
        out["icon"] = sc["icon"]

    for key, lim in (("kicker", 24), ("headline", 42), ("subline", 56), ("corner_tag", 14),
                     ("secret_pill", 22), ("good_title", 24), ("good_sub", 46), ("bad_title", 24),
                     ("bad_sub", 46), ("rule_pill", 44), ("stat_big", 14), ("stat_label", 48), ("art_prompt", 180)):
        val = sc.get(key)
        if isinstance(val, str) and val.strip():
            # Reject invented numbers in visible text fields
            if key != "art_prompt" and (_nums(val) - allowed_nums):
                continue
            out[key] = val.strip()[:lim]

    if isinstance(sc.get("badges"), list):
        clean_b = []
        for b in sc["badges"][:3]:
            if isinstance(b, str) and b.strip() and not (_nums(b) - allowed_nums):
                clean_b.append(b.strip().upper()[:22])
        if clean_b:
            out["badges"] = clean_b

    if isinstance(sc.get("use_ai_art"), bool):
        out["use_ai_art"] = sc["use_ai_art"]

    # Validate bar_chart bars strictly against numbers in this beat's narration
    if out["archetype"] == "bar_chart":
        bars = sc.get("bars")
        valid_bars = []
        if isinstance(bars, list):
            for row in bars[:3]:
                if isinstance(row, dict):
                    label = str(row.get("label", "")).strip().upper()[:14]
                    tag = str(row.get("tag", "")).strip().upper()[:12]
                    try:
                        val = float(row.get("value", 0))
                    except (TypeError, ValueError):
                        continue
                    disp = str(row.get("display", "")).strip()[:10]
                    if label and val > 0 and disp and not (_nums(disp) - allowed_nums):
                        valid_bars.append({"label": label, "value": val, "display": disp, "tag": tag})
        if len(valid_bars) >= 2:
            out["bars"] = valid_bars
            out["theme"] = "graph_paper"
            out["use_ai_art"] = False
        else:
            out["archetype"] = "hero_card"

    return out


def _gemini_plan(beats, title, context, portrait, models):
    import requests
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        return None
    beat_lines = "\n".join(f'[{b["i"]}] ({b["end"] - b["start"]:.1f}s) "{b["text"][:220]}"' for b in beats if not b.get("is_cta"))
    fmt = "9:16 vertical Short (very punchy, bold 2-4 word headlines)" if portrait else "16:9 widescreen explainer (balanced, 3-6 word headlines)"
    prompt = f"""You are the art director for UrDailyAi, a neo-brutalist comic-infographic AI news channel (think thick black ink outlines, hard offset shadows, cream dot/graph paper, coral/yellow starbursts, dark charcoal spotlight, mint diagonal stripes).

VIDEO TITLE: {title}
FORMAT: {fmt}
CONTEXT: {context[:500]}

Plan ONE visual beat for EACH narration index below (skip any CTA outro):
{beat_lines}

Allowed values:
- archetype: "hero_card" | "sunburst_action" | "bar_chart" | "spotlight_reveal" | "comparison_rule" | "quote_stat"
- theme: "cream_dots" | "coral_rays" | "yellow_rays" | "graph_paper" | "dark_spotlight" | "mint_stripes"
- host_pose: "shrug" | "shocked" | "magnifying" | "coffee" | "point"
- icon: "chip" | "phone" | "money" | "warning" | "rocket" | "lock" | "scale" | "screen" | "spark"

STRICT RULES:
1. NEVER invent numbers. Only put a number in corner_tag, stat_big, badges, or bars if that exact number appears in THAT beat's quoted text.
2. Only choose "bar_chart" if that beat has 2 or more real numbers to compare.
3. Vary theme and archetype between consecutive beats! Start bold ("cream_dots" hero_card), shift to high-energy ("coral_rays" / "yellow_rays" sunburst_action), reveal hidden detail ("dark_spotlight" spotlight_reveal), end on takeaway ("mint_stripes" comparison_rule).
4. Write concrete, text-free "art_prompt" (under 18 words, objects/hands/scenes with NO text/logos/people names) on visual beats where use_ai_art=true.
5. Keep kicker 1-3 uppercase words, headline 2-4 uppercase words, badges short (1-3 words each).

Return JSON only:
{{"scenes": [{{"i": 0, "archetype": "hero_card", "theme": "cream_dots", "kicker": "", "headline": "", "corner_tag": "", "secret_pill": "", "host_pose": "shocked", "icon": "chip", "use_ai_art": true, "art_prompt": "", "badges": [], "good_title": "", "good_sub": "", "bad_title": "", "bad_sub": "", "rule_pill": "", "stat_big": "", "stat_label": "", "bars": [{{"label": "", "value": 10, "display": "10%", "tag": ""}}]}}]}}"""

    for model in (models or ["gemini-flash-latest", "gemini-flash-lite-latest"]):
        try:
            r = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                headers={"x-goog-api-key": key},
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": 0.7},
                },
                timeout=90,
            )
            r.raise_for_status()
            data = json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
            rows = data.get("scenes") if isinstance(data, dict) else data
            if isinstance(rows, list):
                return {int(x["i"]): x for x in rows if isinstance(x, dict) and str(x.get("i", "")).isdigit()}
        except Exception as e:
            print(f"comic planner: {model} failed:", type(e).__name__, str(e)[:80])
    return None


def plan_short(script, words, total, models=None):
    beats = _split_short_beats(words, total)
    title = script.get("title", "AI News Update")
    context = " ".join(str(script.get(k, "")) for k in ("hook", "body", "closer"))
    ai_map = None if os.getenv("COMIC_PLANNER") == "rules" else _gemini_plan(beats, title, context, True, models)
    scenes = []
    for idx, b in enumerate(beats):
        fb = _rule_short_scene(b, idx, len(beats), title, script)
        if not b.get("is_cta") and ai_map and b["i"] in ai_map:
            sc = _sanitize_scene(ai_map[b["i"]], b, fb)
        else:
            sc = fb
        sc.update({"i": idx, "start": b["start"], "end": b["end"], "a": b["a"], "b": b["b"], "narration": b["text"]})
        scenes.append(sc)
    print(f"comic planner (short): {len(scenes)} scenes ({'gemini' if ai_map else 'rules'})")
    return scenes


def plan_long(segs, words, total, title="", models=None):
    beats = _split_long_beats(segs, words, total)
    context = " | ".join(s.get("title", "") for s in segs if s.get("title"))
    ai_map = None
    if os.getenv("COMIC_PLANNER") != "rules":
        # Batch requests so long videos stay crisp and within Gemini limits
        ai_map = {}
        content_beats = [b for b in beats if not b.get("is_cta") and b.get("kind") != "chapter"]
        for s in range(0, len(content_beats), 12):
            got = _gemini_plan(content_beats[s:s + 12], title, context, False, models)
            if got:
                ai_map.update(got)

    scenes = []
    for idx, b in enumerate(beats):
        fb = _rule_long_scene(b, idx, title)
        if not b.get("is_cta") and b.get("kind") != "chapter" and ai_map and b["i"] in ai_map:
            sc = _sanitize_scene(ai_map[b["i"]], b, fb)
        else:
            sc = fb
        sc.update({"i": idx, "start": b["start"], "end": b["end"], "a": b["a"], "b": b["b"], "narration": b["text"]})
        scenes.append(sc)
    print(f"comic planner (long): {len(scenes)} scenes ({'gemini+rules' if ai_map else 'rules'})")
    return scenes
