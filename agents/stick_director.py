"""The director. It reads the narrative understanding like a film director reads a script: what does the audience need to FEEL here, what is the one thing to look at,
and what shot delivers it? Every scene is composed from the story's own words, names and numbers, never selected from a list of finished scenes.

Directing principles encoded here
  - Open on the person (close, reacting) so the viewer has a face to follow; end on the person asking the question.
  - Alternate wide / close and character / cutaway so the eye keeps moving; never repeat the same composition twice in a row.
  - Escalate: the camera pushes in as the story builds to its biggest idea; a number gets a hard cut to a black card.
  - One focal object per shot. Things appear exactly when the narration says them, and the person points at what matters.
  - Extra people exist only when the story has someone else in it, and they look different from the main character.
"""
import hashlib
import re

CONCEPT_ICONS = {"decline": ["bars_down", "line_down"], "growth": ["bars", "line_chart"], "conflict": ["door", "megaphone", "scale_balance"], "risk": ["warning", "shield", "lock"],
                 "ai_model": ["brain_net", "robot", "chat"], "hardware": ["server", "chip", "cloud"], "health": ["magnifier", "document"], "money": ["coin", "bars"],
                 "geography": ["globe"], "people": ["crowd"], "law": ["scale_balance", "document"], "question": ["question", "bulb"], "comparison": ["scale_balance"], "cause": ["bolt"]}
WORD_ICONS = [  # narration words that name a thing we can draw: the strongest signal, checked before concepts
    (r"video|watch|youtube|film|clip", "video"), (r"phone|mobile|app\b|iphone", "phone"), (r"laptop|computer|code|coding|software|developer", "laptop"),
    (r"week|month|year|delay|delays|delaying|wait|waiting|pause|paused|time|deadline|september|january|november|december|slow", "clock"),
    (r"secur|safety|safe|protect|guard|weights", "shield"), (r"lock|locked|secret|private|restrict", "lock"), (r"model|models|gpt|claude|gemini|neural|train|training|pretrain", "brain_net"),
    (r"robot|agent|agents|automat|assistant", "robot"), (r"chip|gpu|nvidia|processor|silicon", "chip"), (r"server|datacenter|data center|compute|cluster", "server"),
    (r"cloud|aws|azure", "cloud"), (r"world|global|countries|international|worldwide", "globe"), (r"law|regulat|court|rule|ban|government|senate|policy", "scale_balance"),
    (r"money|dollar|billion|million|price|cost|revenue|funding|invest", "coin"), (r"speed|race|fast|launch|record|surge", "bolt"), (r"win|best|beat|first|top\b|leader", "trophy"),
    (r"warn|danger|risk|threat|concern", "warning"), (r"quit|resign|leave|left|walk|exit|fired", "door"), (r"announce|said|says|statement|essay|admit|admitted|propos|claim", "megaphone"),
    (r"comment|reply|tell me|chat|talk|ask|question|\?", "chat"), (r"idea|think|plan|propos|reason|why", "bulb"), (r"research|study|report|paper|document|essay|blog", "document"),
    (r"search|find|found|discover|investigat|look", "magnifier"), (r"people|users|everyone|public|customers|workers|employees", "crowd"), (r"company|firm|lab|labs|headquarters|office", "building"),
    (r"drop|fall|fell|crash|decline|loss|lose|cut|cuts", "bars_down"), (r"rise|grow|growth|increase|gain|higher|more", "bars"),
]
ROLE_WORDS = [(r"\bceo\b|chief executive|founder", "ceo"), (r"engineer|developer|programmer", "engineer"), (r"regulator|lawmaker|senator|government|officials?", "regulator"),
              (r"investor|shareholder", "investor"), (r"doctor|physician|nurse", "doctor"), (r"scientist|researcher|professor|lab team", "scientist"), (r"workers?|employees?|staff", "worker")]
NAME_RX = re.compile(r"(?:CEO|chief executive|founder|engineer|researcher|scientist|president)\s*,?\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)")
MOOD = {"decline": "alarm", "risk": "alarm", "conflict": "alarm", "growth": "growth", "money": "warm", "ai_model": "tech", "hardware": "tech", "law": "legal", "health": "calm"}
POS = {"short": {"main": 0.30, "other": 0.72, "right": 0.66, "mid": 0.5}, "long": {"main": 0.22, "other": 0.78, "right": 0.62, "mid": 0.5}}


class Rng:
    def __init__(self, seed):
        self.h = int(hashlib.sha256(str(seed).encode()).hexdigest(), 16)

    def pick(self, seq):
        self.h, i = divmod(self.h, max(len(seq), 1))
        return seq[i] if seq else None

    def n(self, k):
        self.h, i = divmod(self.h, k)
        return i


def icons_for(seg, used_recent, rng, limit=3):
    text = seg["narration"].lower()
    out = []
    for rx, ic in WORD_ICONS:
        m = re.search(rx, text)
        if m and ic not in out:
            full = re.search(r"\b" + re.escape(m.group(0)) + r"\w*", text)
            out.append((m.start(), ic, full.group(0) if full else m.group(0)))
    out.sort()
    chosen, seen_w = [], set()
    for _, ic, w in out:
        if w.lower()[:5] not in seen_w:  # one drawn thing per spoken word: the same word never gets two icons
            seen_w.add(w.lower()[:5])
            chosen.append((ic, w))
    for c in seg.get("concepts", []):
        opts = [i for i in CONCEPT_ICONS.get(c, []) if i not in [x for x, _ in chosen]]
        if opts and len(chosen) < limit:
            chosen.append((rng.pick(opts), c))
    fresh = [x for x in chosen if x[0] not in used_recent] or chosen
    rest = [x for x in chosen if x not in fresh]
    res = (fresh + rest)[:limit]
    nm = NAME_RX.search(seg["narration"])
    if nm and len(seg["narration"].split()) < 8:  # a person is being introduced: show their name, not a generic icon
        res = [("sign", nm.group(1).split()[0].lower())] + [x for x in res if x[0] not in ("crowd",)][:1]
    return res or [("bulb", "idea")]


def people_in(text):
    ppl = []
    m = NAME_RX.search(text)
    for rx, role in ROLE_WORDS:
        mm = re.search(rx, text, re.I)
        if mm:
            label = m.group(1) if (m and role == "ceo") else {"regulator": "Regulators", "investor": "Investors", "doctor": "Doctors", "scientist": "Researchers", "worker": "Workers", "engineer": "Engineer"}.get(role)
            ppl.append({"role": role, "label": label, "word": mm.group(0)})
    return ppl[:1]


def layout(kind, ics, seg, fmt, with_figure, rng):
    """Place things. Coordinates are fractions of the frame. Returns elements; each has a trigger word that sets when it appears."""
    short = fmt == "short"
    P = POS[fmt]
    els = []
    sizes = {"focus": 520 if short else 420, "two": 400 if short else 340, "three": 320 if short else 300}
    x0 = P["right"] if with_figure else 0.5
    ents = [e for e in seg.get("entities", []) if e.lower() not in ("the story",)]
    ent = ents[0] if ents else None
    num = seg["numbers"][0].strip() if seg.get("numbers") else None
    cap = lambda w: (w or "").upper()[:14]
    if kind == "focus" or len(ics) == 1:
        ic, w = ics[0]
        if ic == "sign":
            nm = NAME_RX.search(seg["narration"])
            els.append({"type": "sign", "x": x0, "y": 0.40 if short else 0.46, "size": 420, "label": nm.group(1) if nm else (ent or ""), "trigger": w, "punch": True})
            return els
        els.append({"type": ic, "x": x0, "y": 0.40 if short else 0.46, "size": sizes["focus"], "trigger": w, "punch": True})
        if ent:
            els.append({"type": "sign", "x": x0, "y": 0.59 if short else 0.74, "size": 300, "label": ent, "trigger": ent.split()[0].lower()})
    elif kind == "versus":
        (a, wa), (b, wb) = ics[0], ics[1]
        if short:
            els += [{"type": a, "x": x0 if with_figure else 0.5, "y": 0.28, "size": sizes["two"], "trigger": wa, "punch": True, "caption": cap(wa)},
                    {"type": "text", "label": "VS", "x": x0 if with_figure else 0.5, "y": 0.44, "size": 90, "trigger": wa, "color": (225, 55, 60), "stroke": 3},
                    {"type": b, "x": x0 if with_figure else 0.5, "y": 0.60, "size": sizes["two"], "trigger": wb, "punch": True, "caption": cap(wb)}]
        else:
            els += [{"type": a, "x": 0.35 if with_figure else 0.3, "y": 0.45, "size": sizes["two"], "trigger": wa, "punch": True}, {"type": "text", "label": "VS", "x": 0.5 + (0.08 if with_figure else 0), "y": 0.45, "size": 90, "trigger": wa, "color": (225, 55, 60)},
                    {"type": b, "x": 0.78 if with_figure else 0.7, "y": 0.45, "size": sizes["two"], "trigger": wb, "punch": True}]
    elif kind == "flow":
        use = (ics + [("bolt", "then")])[:3]
        for i, (ic, w) in enumerate(use):
            if short:
                els.append({"type": ic, "x": x0 if with_figure else 0.5, "y": 0.2 + i * 0.25, "size": 270, "trigger": w, "punch": i == 0, "caption": cap(w)})
                if i:
                    els.append({"type": "arrow", "x": x0 if with_figure else 0.5, "y": 0.2 + (i - 1) * 0.25 + 0.115, "to": (x0 if with_figure else 0.5, 0.2 + i * 0.25 - 0.085), "trigger": w, "color": (24, 24, 32)})
            else:
                xx = (0.42 if with_figure else 0.2) + i * (0.24 if with_figure else 0.3)
                els.append({"type": ic, "x": xx, "y": 0.46, "size": sizes["three"], "trigger": w, "punch": i == 0, "caption": cap(w)})
                if i:
                    els.append({"type": "arrow", "x": xx - 0.17, "y": 0.46, "to": (xx - 0.08, 0.46), "trigger": w, "color": (24, 24, 32)})
    elif kind == "metric":
        ic, w = ics[0]
        els += [{"type": "text", "label": num or "?", "x": x0, "y": 0.34 if short else 0.40, "size": 230 if short else 200, "trigger": (num or "x").lower(), "color": (225, 55, 60) if seg.get("concepts") and seg["concepts"][0] in ("decline", "risk") else (30, 160, 90), "stroke": 4, "punch": True},
                {"type": ic, "x": x0, "y": 0.55 if short else 0.66, "size": 300 if short else 250, "trigger": w}]
    elif kind == "cluster":
        hub, wh = ics[0]
        els.append({"type": hub, "x": x0, "y": 0.42 if short else 0.46, "size": sizes["two"], "trigger": wh, "punch": True})
        for i, (ic, w) in enumerate(ics[1:3]):
            sx = x0 + (-0.2 if i == 0 else 0.2) * (0.6 if short else 0.7)
            els.append({"type": ic, "x": sx, "y": 0.62 if short else 0.72, "size": 240, "trigger": w, "caption": cap(w)})
            els.append({"type": "arrow", "x": x0 + (-0.04 if i == 0 else 0.04), "y": 0.5 if short else 0.56, "to": (sx, 0.57 if short else 0.64), "trigger": w, "color": (24, 24, 32)})
    elif kind == "timeline":
        y = 0.44
        els.append({"type": "arrow", "x": 0.08 if not with_figure else 0.42, "y": y, "to": (0.92, y), "trigger": ics[0][1], "color": (24, 24, 32), "grow": 1.0})
        for i, (ic, w) in enumerate(ics[:3]):
            xx = (0.2 if not with_figure else 0.5) + i * (0.28 if not with_figure else 0.2)
            els.append({"type": ic, "x": xx, "y": y - 0.14, "size": 290 if short else 240, "trigger": w, "punch": i == 0, "caption": cap(w)})
    if ent and kind not in ("focus", "metric") and not with_figure and len(ics) > 1:
        els.append({"type": "banner", "x": 0.5, "y": 0.09, "size": 100, "label": ent, "trigger": ent.split()[0].lower()})
    return els


def choose_layout(seg, ics, beat):
    t = seg["narration"].lower()
    if seg.get("numbers") and re.search(r"\d", " ".join(seg["numbers"])):
        return "metric"
    if re.search(r"\bvs\b|versus|instead|rather than|but |while |however|than ", t) and len(ics) >= 2:
        return "versus"
    if re.search(r"because|so |then|after|led to|means|causing|next|before", t) and len(ics) >= 2:
        return "flow"
    if re.search(r"week|month|year|september|january|first|then|later|before|since|delay", t) and len(ics) >= 2:
        return "timeline"
    if len(ics) >= 3:
        return "cluster"
    return "focus"


def direct(understanding, fmt="short", seed="story"):
    segs = understanding["segments"]
    n = len(segs)
    rng = Rng(seed)
    scenes, recent_icons, last_kinds, last_layout = [], [], [], None
    last_env = None
    for i, seg in enumerate(segs):
        concepts = seg.get("concepts", [])
        mood = next((MOOD[c] for c in concepts if c in MOOD), "calm")
        env = seg["environment"]
        pos = i / max(n - 1, 1)
        tone = seg["emotional_tone"]
        expr = {"serious": "serious", "worried": "worried", "excited": "excited", "curious": "curious"}.get(tone, "neutral")
        ics = icons_for(seg, recent_icons, rng)
        people = people_in(seg["narration"])
        has_q = "?" in seg["narration"]
        if i == 0:
            kind = "hook"
        elif i == n - 1:
            kind = "payoff"
        elif seg.get("numbers") and "card" not in last_kinds[-2:] and pos > 0.2:
            kind = "card"
        elif last_kinds[-1:] == ["cutaway"] or last_kinds[-2:] == ["reveal", "reveal"]:
            kind = "reaction" if (last_kinds[-3:-1].count("reaction") == 0 and tone != "neutral") else "reveal"
            if last_kinds[-1:] == ["cutaway"] and kind == "reveal" and people:
                kind = "reveal"
        elif last_kinds[-1:] == ["reveal"] or last_kinds[-1:] == ["hook"]:
            kind = "cutaway"
        else:
            kind = "reveal" if i % 2 else "cutaway"
        if kind == "reveal" and last_kinds[-1:] == ["reveal"]:
            kind = "cutaway"
        lay = choose_layout(seg, ics, kind)
        if lay == last_layout and lay != "focus":
            lay = "focus"
        spec = {
            "scene_id": f"scene_{i + 1:03d}", "segment_id": seg["segment_id"], "narration": seg["narration"], "kind": kind, "environment": {"type": env, "description": seg["visual_concept"]},
            "palette": mood if kind != "hook" else "calm", "seed": rng.n(10_000_000), "semantic_description": seg["visual_concept"], "narrative_purpose": seg["transition_reason"],
            "camera": {"shot": "medium", "movement": "push", "format": fmt}, "objects": [], "elements": [], "figures": [], "protagonist": None, "layout": lay, "transition": "cut",
            "numbers": seg.get("numbers", []),
        }
        P = POS[fmt]
        main = {"id": "main_character", "x": P["main"], "speaks": True, "expression": expr, "facing": 1, "pose": "stand"}
        g = 1360 if fmt == "short" else 800
        DH = 1920 if fmt == "short" else 1080
        head_fy = (g - 470) / DH
        if kind == "hook":
            main.update(x=0.5, scale=1.25, expression="curious" if has_q else "surprised", pose="explain", pose_to="shock" if has_q else "explain", pose_at=0.5)
            spec["figures"] = [main]
            hy = (g - 406 * 1.25 + 150) / DH
            zz = (2.2, 2.7) if fmt == "short" else (1.7, 2.1)
            spec["camera"] = {"shot": "close_up", "movement": "push", "z0": zz[0], "z1": zz[1], "fx0": 0.5, "fx1": 0.5, "fy0": hy, "fy1": hy - 0.01, "format": fmt}
            if has_q:
                spec["elements"] = [{"type": "question", "x": 0.64 if fmt == "short" else 0.62, "y": 0.36 if fmt == "short" else 0.3, "size": 240, "trigger": "?", "punch": True}]
        elif kind == "payoff":
            main.update(x=0.5 if fmt == "short" else 0.35, scale=1.1, expression="curious", pose="present", pose_to="explain", pose_at=1.2)
            spec["figures"] = [main]
            spec["camera"] = {"shot": "medium", "movement": "push", "z0": 1.0, "z1": 1.3, "fx0": 0.5, "fx1": 0.5, "fy0": 0.5, "fy1": 0.62 if fmt == "short" else 0.55, "format": fmt}
            ic = [("chat", "comment")] if re.search(r"comment|tell me|let me know", seg["narration"].lower()) else ics[:1]
            spec["elements"] = layout("focus", ic, seg, fmt, True, rng)
            for e in spec["elements"]:
                e["size"] = 300 if fmt == "short" else 280
                if fmt == "short":
                    e["x"], e["y"] = 0.5, 0.17
            spec["bubble"] = {"text": re.sub(r"\s+", " ", seg["narration"]).strip()[:60], "at": 0.4, "size": 60 if fmt == "short" else 56}
        elif kind == "card":
            num = seg["numbers"][0].strip()
            words = re.sub(r"[^\w$%\s]", "", seg["narration"]).split()
            nw = num.lower().split()
            idx = next((j for j in range(len(words)) if [w.lower() for w in words[j:j + len(nw)]] == nw), 0)
            lo, hi = max(0, idx - 3), min(len(words), idx + len(nw) + 1)  # the number with a little context: the line the viewer should remember
            spec["card"] = {"text": " ".join(words[lo:hi]).upper(), "hot": {w.lower().strip("$") for w in nw} | {num.lower()}, "size": 130 if fmt == "short" else 120}
            spec["palette"] = mood
            spec["camera"] = {"shot": "card", "movement": "static", "z0": 1, "z1": 1, "fx0": 0.5, "fx1": 0.5, "fy0": 0.5, "fy1": 0.5, "format": fmt}
        elif kind == "cutaway":
            spec["elements"] = layout(lay, ics, seg, fmt, False, rng)
            spec["camera"] = {"shot": "object_focus", "movement": "push", "z0": 1.0, "z1": 1.14, "fx0": 0.5, "fx1": 0.5, "fy0": 0.45, "fy1": 0.44, "format": fmt}
            spec["environment"]["type"] = env
        elif kind == "reaction":
            main.update(x=0.5, scale=1.15, expression="surprised" if tone in ("excited",) else "worried" if tone != "serious" else "serious", pose="stand", pose_to="shock" if tone == "excited" else "worry", pose_at=0.35)
            spec["figures"] = [main]
            ic, w = ics[0]
            spec["elements"] = [{"type": ic, "x": 0.74 if fmt == "short" else 0.7, "y": 0.34 if fmt == "short" else 0.35, "size": 300 if fmt == "short" else 260, "trigger": w, "punch": True}]
            spec["camera"] = {"shot": "close_up", "movement": "push", "z0": 1.4, "z1": 1.65, "fx0": 0.55, "fx1": 0.56, "fy0": (g - 406 * 1.15 + 140) / DH, "fy1": (g - 406 * 1.15 + 120) / DH, "format": fmt}
        else:  # reveal: person on one side, the thing that matters on the other, person points at it
            els = layout(lay, ics, seg, fmt, True, rng)
            first = next((e for e in els if e["type"] not in ("arrow", "text")), None)
            main.update(scale=1.3 if fmt == "short" else 1.2, pose="explain", pose_to="explain", pose_at=0.6, expression=expr)
            if first:
                main.update(point_xy=(first["x"], first["y"]), pose_to="stand", point_side="r")
            spec["figures"] = [main]
            for p in people:
                spec["figures"].append({"id": "extra", "role": p["role"], "label": p["label"], "x": 0.7, "scale": 1.3 if fmt == "short" else 1.2, "facing": -1, "expression": "serious", "pose": "stand",
                                        "enter": {"from": 1.2, "dur": 0.9}, "trigger": p["word"]})
                main["x"] = 0.3
                main["point_xy"] = None
                main["pose_to"] = "explain"
            spec["elements"] = [e for e in els if e["type"] != "sign"] if people else els
            spec["camera"] = {"shot": "medium_wide" if not people else "two_shot", "movement": "push", "z0": 1.12 if people else 1.0, "z1": 1.25 if people else 1.1, "fx0": 0.5, "fx1": 0.5, "fy0": 0.6 if fmt == "short" else 0.5, "fy1": 0.6 if fmt == "short" else 0.5, "format": fmt}
        if kind == "establish":
            pass
        spec["objects"] = [{"type": e["type"]} for e in spec["elements"]]
        spec["camera"]["shot"] = spec["camera"].get("shot", "medium")
        if spec["figures"]:
            spec["protagonist"] = {"character_id": "main_character"}
        recent_icons = (recent_icons + [e["type"] for e in spec["elements"] if e["type"] not in ("arrow", "text", "sign")])[-4:]
        last_kinds.append(kind)
        last_layout = lay if kind in ("cutaway", "reveal") else last_layout
        last_env = env
        scenes.append(spec)
    return {"engine": understanding.get("engine"), "format": fmt, "topic": understanding.get("main_topic"), "scenes": scenes}


def bind_timing(spec, words):
    """words: [(word, start, end)] relative to the scene start. Things appear when they are SPOKEN; fallbacks are staggered."""
    clean = [(re.sub(r"[^\w$%?]", "", w).lower(), s, e) for w, s, e in words]
    dur = words[-1][2] if words else 3.0

    def when(trig, i):
        t = (trig or "").lower().strip("$")
        for w, s, _ in clean:
            if t and (t in w or w.startswith(t[:4]) and len(t) >= 4):
                return max(0.15, s - 0.05)
        return min(0.3 + i * 0.5, dur * 0.6)
    for i, e in enumerate(spec["elements"]):
        e["at"] = when(e.get("trigger"), i)
    for f in spec["figures"]:
        if f.get("trigger"):
            f["enter"] = dict(f["enter"], dur=f["enter"]["dur"])
    first = next((e["at"] for e in spec["elements"] if e["type"] not in ("arrow", "text")), 0.6)
    for f in spec["figures"]:
        if f.get("point_xy"):
            f["pose_at"] = first + 0.1
    if spec.get("bubble"):
        spec["bubble"]["at"] = 0.3
    return spec
