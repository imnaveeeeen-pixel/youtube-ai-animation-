"""The scene director: every Short and every long video gets its OWN drawn scenes, written for that exact script.

Flow:  words (with timing)  ->  chunks of narration (one picture each)  ->  an AI director (Gemini) writes a drawing plan per chunk
       ->  every plan is validated  ->  directed2d draws it frame by frame.
No fixed template is used. If the AI director is unreachable, a rule-based director still reads each chunk and draws pictures from ITS words
(numbers, names, topic icons) - this is logged loudly and counted, never silent.
"""
import json
import os
import re

from PIL import Image, ImageDraw

import directed2d as D

BATCH = 12
TREND_NOTE = ""  # set by the pipeline from the YouTube trending research
LAST_REPORT = {}
DEFAULT_MODELS = ["gemini-flash-latest", "gemini-flash-lite-latest"]  # the pipeline replaces this with the channel's own list


def _catalog():
    import toolbox as TB
    return TB.catalog_text()

SHORT_RE = re.compile(r"[.!?]['\")]*$")

def PHOTOS_ON():
    """Real stock photos in the scenes. Off for the US AI channel (props only); DIRECTOR_PHOTOS=1 or 0 overrides."""
    return os.getenv("DIRECTOR_PHOTOS", "0" if os.getenv("TRACK", "ai") == "ai" else "1") == "1"


TOOLBOX = ("""TOOLBOX (the only things the renderer can draw; everything else is invalid):
backdrop.kind: __ROOMS__ (pick the place the words happen in, never a generic one when a specific one exists) (optional backdrop.wall / floor / top / bottom as [r,g,b])
camera.move: push | pull | pan_left | pan_right | still
Elements (x,y are fractions of the frame, 0..1; y is where the thing STANDS or rests; "at" 0..1 = when in the scene it appears; at most 9 elements):
 person   {who:"host"|"boss"|"dev"|"lead"|"exec"|"doc", x, y, scale, pose:"stand|explain|point|cheer|cheeks|chin|hips|type|give|shrug", face:"flat|smile|laugh|frown|worry|angry|shock", look:"left|right", speaker:true}
 robot    {x, y, scale, color:[r,g,b], pose:"stand|give|point"}
 screen   {kind:"browser|chat|chart|number|code|text", x, y, w, h, text, text2, up:true|false}   (number: text = big figure up to 6 characters, text2 = what it counts; text: text = a short phrase)
 sign     {x, y, w, size, text}       a signpost with words (company names, short claims)
 text_card{x, y, w, size, text, color}  big bold words on a dark card for the punchline
 icon     {name, x, y, r, color, text}  names: warning lock shield gear globe document door clock phone building chip brain question check cross magnifier megaphone bolt cloud lightbulb flag bell hourglass pause calendar comment heart dollar fire eye money_bag scale rocket star arrow_up arrow_down
 label    {x, y, text, size, color, w}
 arrow    {x, y, tx, ty, color}   |  link {x, y, tx, ty}
 crowd    {x, y, count, face, scale}  |  desk {x, y, w}  |  rack {x, y, scale}  |  coins {x, y, scale}  |  skyline {x, y, scale}
 quote    {x, y, w, size, text, tx, ty}  a speech bubble pointing at (tx, ty)
 photo    {x, y, w, h, tilt, q:"2-4 word stock-photo search"}  a REAL PHOTO taped into the scene (x,y = centre). Use it in most scenes for the real thing the words talk about (a place, object, situation), literal and concrete, never a famous person, brand or text. In a Short: w 250-300, h 320-380 at x 0.5-0.75 / y 0.32-0.42, beside the host, tilt -4..4. In wide: w 380, h 280.
 bar_race {x, y, items:[[name,0..1],...]}  |  progress {x, y, w, value:0..1, text}
 prop     {name, x, y, scale, color:[r,g,b], flip:true, text}  one of the PROP NAMES below, standing on y. The best way to show a thing: pick the prop whose name is closest to the noun/verb in the words (a drone, a courthouse, a syringe, a self_driving_car...). Prefer a prop over a generic icon.
 pile     {name, n:2..12, x, y, scale}  n copies of one prop (a stack of coins, a row of cars, many servers, many bugs)
 VARIETY RULES: the PROP NAMES list is your full vocabulary (over 600 props and 65 rooms): scan ALL categories for every scene, including the unusual ones (ai_tech, ai_concepts, politics, economy, daily_life, landmarks, world_events). Do not default to the same few props. Inside one video use no prop in more than 2 scenes and no room in more than 2 scenes; aim for 8+ different props per Short. A specific prop beats a generic one (tariff_tag, not a coin pile, for a tariff; eviction_notice, not a paper, for a landlord).
 PROP MATCHING RULES (accuracy matters more than variety):
   1. For EVERY concrete noun or action in the words of the scene (a company's product, a place, a tool, money, a vehicle, a body part, a document), look through the PROP NAMES list and the keywords after each name, and pick the prop whose meaning is the closest match. Read the whole list before choosing; never settle on the first prop that loosely fits.
   2. Match meaning, not sound: "bank run" = bank, "model training" = gpu_card or data_center, "layoffs" = office_tower with an empty briefcase, not a random shape. If two props fit, use both (one prop, one pile).
   3. Never use a prop only because it looks nice. If nothing in the list fits the noun, use a sketch, or a screen with the word on it. Never a wrong prop.
   4. Pick the backdrop room the same way: the room where the sentence happens, not a generic one.
   5. Put the matched prop next to the host, big enough to read (scale 0.9 to 1.3), and use the "text" field to label it when the prop alone could be misread.
 sketch   {x, y, scale, shapes:[...]}  ONLY when no prop name fits: draw the object yourself in a -1..1 box (y down), at most 24 shapes: ["r",x0,y0,x1,y1,fill,round] ["e",cx,cy,rx,ry,fill] ["p",[[x,y],...],fill] ["l",[[x,y],...],width,colour] ["a",cx,cy,rx,ry,a0,a1,width,colour] ["t",x,y,"text",size,colour]. Colours: "A" main, k ink, w white, g/G greys, y yellow, r red, R dark red, o orange, b/B blue, c cyan, m/M green, p pink, u purple, n/N brown, s skin, d dark.
PROP NAMES by category:
""" + _catalog()).replace("__ROOMS__", " | ".join(D.BACKDROPS))

RULES = """You are the DIRECTOR of a hit 2D cartoon news channel. For EACH narration chunk, design the picture a great animator would draw for exactly those words.
- One permanent main character: the HOST (who:"host"), the narrator. In almost every scene he appears with "speaker":true (exactly one speaker per scene, standing at y 0.99, scale 0.9-0.95, x around 0.27, 0.5 or 0.74 so he does not cover the main picture).
- Other people (boss, dev, lead, exec, doc) or a robot appear ONLY when the story has such a character (a CEO, an engineer, an AI system, a crowd of users). Never add extras as decoration.
- Show the story, not a generic backdrop: the people, company names (as signs), numbers (as number screens), actions (arrows, icons) that these words describe. Reveal things one by one with increasing "at" values in time with the words.
- Vary backdrop, host pose/face, camera move and composition from scene to scene; never repeat the previous scene's layout. The host's face should match the emotion of the words (shock, worry, smile...).
- Keep text on screen SHORT (1-4 words, ALL CAPS) and spelled exactly right; do not invent facts or numbers that are not in the narration.
- SHORTS: scene 0 must open on the surprise at once: big text_card of the shocking 1-3 words (ALL CAPS) with the host reacting, no setup. Change something on screen in every scene (camera push or zoom, new icon, number counting up). Use a different camera move from the previous scene. The last scene echoes the first scene's look so the video loops.
- Keep the picture readable: leave room, do not stack things on top of each other. 3 to 7 elements per scene is ideal."""


def _gemini(prompt, models):
    import requests
    last = None
    for model, attempt in [(m, a) for m in models for a in (0, 1)]:
        try:
            r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                              headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
                              json={"contents": [{"parts": [{"text": prompt}]}],
                                    "generationConfig": {"responseMimeType": "application/json", "temperature": 0.9}}, timeout=150)
            r.raise_for_status()
            return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
        except Exception as e:
            last = e
            print("director model", model, "failed:", type(e).__name__, str(e)[:80])
            if attempt == 0:
                import time
                time.sleep(4)
    raise RuntimeError(f"all director models failed: {last}")


# ---------------- narration -> chunks ----------------
def chunks(words, total, long):
    """Split the timed words into picture-sized pieces: a sentence or a clause, ~2.5-4 s in a Short, longer in a long video."""
    lo, hi = (8, 18) if long else (3, 7)  # Shorts: a new picture every ~2 seconds
    out, cur = [], []
    for i, (_, w) in enumerate(words):
        cur.append(i)
        end = bool(SHORT_RE.search(w))
        comma = w.endswith((",", ";", ":")) and len(cur) >= hi * 0.7
        if (end and len(cur) >= lo) or len(cur) >= hi or comma:
            out.append(cur)
            cur = []
    if cur:
        if out and len(cur) < 3:
            out[-1] += cur
        else:
            out.append(cur)
    res = []
    for n, idx in enumerate(out):
        a, b = idx[0], idx[-1]
        start = words[a][0] if n else 0.0
        stop = words[out[n + 1][0]][0] if n + 1 < len(out) else total
        res.append({"i": n, "a": a, "b": b, "start": start, "end": stop, "text": " ".join(w for _, w in words[a:b + 1])})
    return res


# ---------------- the rule-based director (loud fallback) ----------------
ICON_WORDS = [("lock|secur|hack|breach|privacy|password", "lock"), ("shield|safe|protect", "shield"), ("law|court|sue|lawsuit|regulat|ban|judge", "scale"),
              ("billion|million|dollar|price|cost|money|fund|valu|invest|revenue", "dollar"), ("warn|danger|risk|threat|attack|fear", "warning"),
              ("chip|gpu|nvidia|hardware|data ?center", "chip"), ("brain|think|reason|smart|intelligen", "brain"), ("launch|release|unveil|rocket|new", "rocket"),
              ("quit|resign|leave|fired|exit", "door"), ("phone|app|whatsapp|message|text", "phone"), ("why|how|\\?|question|wonder", "question"),
              ("time|week|month|delay|wait|pause|soon", "hourglass"), ("watch|video|see|eye|surveil|camera", "eye"), ("fast|speed|power|energy|boost", "bolt"),
              ("war|weapon|military|defen|fire|battle", "fire"), ("global|world|countr|international", "globe"), ("announc|say|said|claim|tell", "megaphone"),
              ("document|report|paper|study|research", "document"), ("code|software|develop|engineer|program", "gear")]
POSES = ["explain", "point", "chin", "hips", "cheeks", "shrug", "give", "stand"]
FACES = {"shock": r"shock|stun|surpris|never|crazy|wow|suddenly", "worry": r"warn|risk|danger|fear|concern|lose|threat|problem|trap", "smile": r"great|good|win|new|better|launch|help|love",
         "angry": r"quit|fight|attack|fired|sue|against|weapon|ban"}


def _numbers(text):
    m = re.search(r"\$?\d[\d,.]*\s?(?:%|percent|billion|million|trillion|k|x)?", text)
    return m.group(0).strip() if m else ""


def _names(text):
    caps = [w.strip(".,!?'\"") for w in text.split()[1:] if w[:1].isupper() and len(w) > 2 and w.lower() not in ("this", "that", "they", "then", "when", "what", "your", "with")]
    return caps[:2]


def rule_scene(c, n, portrait):
    t = c["text"]
    low = t.lower()
    backs = ["room", "tech", "city", "outdoor", "stage", "plain"]
    host_x = (0.27, 0.74, 0.5)[n % 3]
    face = next((f for f, pat in FACES.items() if re.search(pat, low)), "flat")
    els = [{"type": "person", "who": "host", "x": host_x, "y": 0.99, "scale": 0.93, "pose": POSES[n % len(POSES)], "face": face, "speaker": True}]
    side = 0.74 if host_x < 0.4 else 0.27
    icons = [ic for pat, ic in ICON_WORDS if re.search(pat, low)]
    num = _numbers(t)
    names = _names(t)
    if num and len(re.sub(r"\D", "", num)) and len(num) <= 9:
        els.append({"type": "screen", "kind": "number", "x": side, "y": 0.5, "w": 230, "h": 150, "text": num.upper(), "text2": (names[0] if names else "").upper()[:20], "at": 0.2})
    elif names:
        els.append({"type": "sign", "x": side, "y": 0.5, "w": 200, "size": max(20, min(34, int(300 / max(len(names[0]), 1)))), "text": names[0].upper(), "at": 0.1})
    kw = next((D.TB.KEYWORDS[w] for w in re.findall(r"[a-z]{3,}", low) if w in D.TB.KEYWORDS), None)
    if kw:
        els.append({"type": "prop", "name": kw, "x": side, "y": 0.42, "scale": 1.0, "at": 0.3})
    elif icons:
        els.append({"type": "icon", "name": icons[0], "x": side, "y": 0.22, "r": 62, "at": 0.35})
    if len(icons) > 1:
        els.append({"type": "icon", "name": icons[1], "x": 0.5 if host_x != 0.5 else 0.2, "y": 0.14, "r": 40, "at": 0.55})
    if re.search(r"\b(ai|robot|model|chatbot|gpt|agent)\b", low) and not num:
        els.append({"type": "robot", "x": side, "y": 0.52, "scale": 0.6, "at": 0.25})
    if len(els) == 1:
        els.append({"type": "icon", "name": "lightbulb", "x": side, "y": 0.3, "r": 70, "at": 0.2})
    return {"scene_id": f"scene_{n:03d}", "backdrop": {"kind": next((D.TB.rooms.WORDS[w] for w in re.findall(r"[a-z]{3,}", low) if w in D.TB.rooms.WORDS), backs[n % len(backs)])}, "camera": {"move": ["push", "pull", "pan_left", "pan_right", "push"][n % 5]}, "elements": els}



# ---------------- repair: the AI sometimes writes sloppy plans (wrong keys, numbers as text); fix what is fixable ----------------
ALIAS = {"text": "label", "speech_bubble": "quote", "bubble": "quote", "character": "person", "host": "person", "human": "person", "card": "text_card",
         "textcard": "text_card", "object": "prop", "item": "prop", "thing": "prop", "drawing": "sketch", "props": "pile", "monitor": "screen", "chart": "screen", "number": "screen", "browser": "screen", "chat": "screen", "signpost": "sign"}
NUM = ("x", "y", "w", "h", "r", "size", "scale", "at", "tx", "ty", "count", "value", "n")
STR = ("text", "text2", "name")


def _toolbox():
    if PHOTOS_ON():
        return TOOLBOX
    keep = [l for l in TOOLBOX.split("\n") if not l.lstrip().startswith("photo ")]
    return "\n".join(keep) + ("\n NO PHOTOS in this channel: tell every scene with PROPS. Use 2 or 3 matched props per scene (scale 1.0 to 1.5), a piles of "
                              "items when the words are about amounts, a room backdrop that fits, and a sketch when no prop fits. Never type photo.")


def repair_scene(sc, n=0, portrait=True):
    sc = dict(sc)
    sc["scene_id"] = sc.get("scene_id") or f"scene_{n:03d}"
    bd = sc.get("backdrop") if isinstance(sc.get("backdrop"), dict) else {}
    if bd.get("kind") not in D.BACKDROPS:
        bd = dict(bd, kind=D.TB.rooms.resolve_room(bd.get("kind")) or "room")
    sc["backdrop"] = bd
    cam = sc.get("camera") if isinstance(sc.get("camera"), dict) else {}
    sc["camera"] = {"move": cam.get("move") if cam.get("move") in D.MOVES else "still"}
    out, speaker = [], False
    for e in sc.get("elements") if isinstance(sc.get("elements"), list) else []:
        if not isinstance(e, dict):
            continue
        e = dict(e)
        t = str(e.get("type") or e.get("element") or e.get("kind") or "").lower().strip()
        if t not in D.TYPES and t in ALIAS:
            if t in ("chart", "number", "browser", "chat"):
                e.setdefault("kind", t)
            if t == "host":
                e.setdefault("who", "host")
            t = ALIAS[t]
        if t not in D.TYPES:
            continue
        e["type"] = t
        for k in NUM:
            if k in e:
                try:
                    e[k] = float(e[k])
                except (TypeError, ValueError):
                    del e[k]
        DW, DH = (540.0, 960.0) if portrait else (1280.0, 720.0)
        for k, full in (("w", DW), ("h", DH), ("r", DW)):  # the AI sometimes gives fractions (0.3) instead of design units (160)
            if k in e and 0 < e[k] <= 1.5:
                e[k] *= full
        if "size" in e:
            e["size"] = e["size"] * 100 if 0 < e["size"] <= 1 else e["size"]
            e["size"] = max(e["size"], 22.0 if portrait else 28.0)
        if "w" in e and t in ("sign", "text_card", "label", "quote"):
            e["w"] = max(e["w"], 80.0)
        for k in ("x", "y", "tx", "ty"):
            if k in e:
                e[k] = min(max(e[k], 0.0), 1.0)
        if "at" in e:
            e["at"] = min(max(e["at"], 0.0), 0.95)
        for k in STR:
            if k in e:
                e[k] = str(e[k])[:60]
        if t == "icon" and e.get("name") not in D.ICONS:
            e["name"] = D.TB.resolve(e.get("name")) if e.get("name") else "star"
            e["type"], t = "prop", "prop"
        if t in ("prop", "pile"):
            e["name"] = D.TB.resolve(e.get("name"))
            if "r" in e and e["r"] > 400:
                del e["r"]
        if t == "pile":
            e["n"] = max(2, min(12, int(e.get("n", e.get("count", 4)))))
        if t == "sketch":
            e["shapes"] = D.TB.clean_sketch(e.get("shapes"))
            if not e["shapes"]:
                continue
        if t == "screen" and e.get("kind", "browser") not in D.SCREEN_KINDS:
            e["kind"] = "text"
        if t == "person":
            if e.get("who", "host") not in D.S.CAST:
                e["who"] = "host"
            if e.get("speaker"):
                if speaker or e.get("who", "host") != "host":
                    e["speaker"] = False
                speaker = speaker or bool(e.get("speaker"))
        out.append(e)
    sc["elements"] = out[:9]
    return sc

# ---------------- the AI director ----------------
def _prompt(batch, context, portrait, title, trend_note, prev):
    fmt = ("VERTICAL 9:16 phone video. Design space is about 540 wide x 960 tall units. Screens are about 200-260 wide; keep x between 0.15 and 0.85; things must not overlap the host."
           if portrait else "WIDE 16:9 video. Design space is 1280 wide x 720 tall units. There is lots of horizontal room: screens 300-420 wide, signs 220-300 wide, text sizes 40-70; use the whole width.")
    lines = "\n".join(f'{c["i"]}: "{c["text"]}"  ({c["end"] - c["start"]:.1f}s)' for c in batch)
    return (f"{RULES}\n\n{_toolbox()}\n\nFORMAT: {fmt}\n\nVIDEO TITLE: {title}\nWHAT IS TRENDING IN THIS NICHE RIGHT NOW (match this energy, never copy):\n{trend_note or '-'}\n"
            f"STORY CONTEXT: {context[:700]}\nPREVIOUS SCENES (do not repeat their look): {prev or 'none'}\n\n"
            f"NARRATION CHUNKS (draw each one; keep the numbers/names exactly as written):\n{lines}\n\n"
            'Return JSON only: {"scenes":[{"i":<chunk number>,"backdrop":{"kind":"..."},"camera":{"move":"..."},"elements":[...]}, ...]} with one scene for every chunk above.')


def audit_prompt(batch, got, portrait):
    rows = []
    for c in batch:
        sc = got.get(c["i"])
        if not sc:
            continue
        pic = []
        for e in sc["elements"]:
            bits = [e.get("type", "")] + [str(e[k]) for k in ("name", "kind", "who", "pose", "face", "text", "text2") if e.get(k)]
            pic.append(" ".join(bits))
        rows.append(f'{c["i"]}: NARRATION "{c["text"]}" | PICTURE: ' + "; ".join(pic))
    return (f"{RULES}\n\n{_toolbox()}\n\nYou are the QUALITY CHECKER. Below, each narration chunk is followed by what the picture shows. "
            "A scene PASSES only if a viewer with the sound off would understand the main person, object, number or action in the words from the picture alone. "
            "Generic filler (a lightbulb, a question mark, a random text card) does NOT pass unless the words are about that. ""For each scene, name the main noun or action in the words, then check that a prop or room for THAT noun is on screen; a prop that does not match the words (a coin pile when the words are about a lawsuit, a lightbulb for anything) FAILS. Redraw failing scenes with the best-matching prop from the full PROP NAMES list (search every category, including ai_tech, ai_concepts, politics, economy, daily_life, landmarks, world_events), and a fitting room. "
            'For every scene that does not pass, return a better full scene for the same chunk in the same JSON format. '
            'Return JSON only: {"fixes":[{"i":<chunk number>,"backdrop":{"kind":"..."},"camera":{"move":"..."},"elements":[...]}]}; use {"fixes":[]} if all pass.\n\n' + "\n".join(rows))


def audit_batch(batch, got, portrait, models, report):
    """A second pass: does each picture really show what the narrator says? Weak scenes are redrawn."""
    try:
        data = _gemini(audit_prompt(batch, got, portrait), models)
        fixes = data.get("fixes") if isinstance(data, dict) else data
        fixed = 0
        for sc in (fixes if isinstance(fixes, list) else []):
            if not isinstance(sc, dict):
                continue
            i = int(sc.get("i", -1))
            if i not in got:
                continue
            sc["scene_id"] = f"scene_{i:03d}"
            try:
                sc = repair_scene(sc, i, portrait)
                D.validate_scene(sc)
                D.draw_scene(sc, 270, 480, set(range(len(sc["elements"]))))
                got[i] = sc
                fixed += 1
            except Exception as e:
                report["errors"].append(f"audit {i}: {e}")
        report["redrawn"] = report.get("redrawn", 0) + fixed
    except Exception as e:  # the check is a bonus: a failure never blocks the video
        report["errors"].append(f"audit: {type(e).__name__}: {str(e)[:80]}")


def plan_scenes(words, total, long, title="", context="", trend_note="", models=None, portrait=None):
    """Returns (list of validated plan scenes aligned to chunks, report dict)."""
    portrait = (not long) if portrait is None else portrait
    cs = chunks(words, total, long)
    models = models or DEFAULT_MODELS
    plans, report = {}, {"scenes": len(cs), "ai": 0, "rule_based": 0, "errors": []}
    prev = ""
    use_ai = bool(os.getenv("GEMINI_API_KEY")) and os.getenv("DIRECTOR", "ai") != "rules"
    for s in range(0, len(cs), BATCH):
        batch = cs[s:s + BATCH]
        got = {}
        for attempt in range(4 if use_ai else 0):
            try:
                data = _gemini(_prompt(batch, context, portrait, title, trend_note, prev), models)
                if isinstance(data, list):
                    data = {"scenes": data}
                for sc in (data.get("scenes") if isinstance(data.get("scenes"), list) else []):
                    if not isinstance(sc, dict):
                        continue
                    i = int(sc.get("i", -1))
                    if i in {c["i"] for c in batch} and i not in got:
                        sc["scene_id"] = f"scene_{i:03d}"
                        try:
                            sc = repair_scene(sc, i, portrait)
                            D.validate_scene(sc)
                            D.draw_scene(sc, 270, 480, set(range(len(sc["elements"]))))  # a drawing error now means a retry, not a failed video
                            got[i] = sc
                        except Exception as e:
                            report["errors"].append(f"{i}: {e}")
                if len(got) == len(batch):
                    break
            except Exception as e:
                report["errors"].append(f"batch {s}: {type(e).__name__}: {str(e)[:100]}")
                import time
                time.sleep(15 * (attempt + 1))
        if got and use_ai and os.getenv("DIRECTOR_AUDIT", "1") == "1":
            audit_batch(batch, got, portrait, models, report)
        for c in batch:
            if c["i"] in got:
                plans[c["i"]] = got[c["i"]]
                report["ai"] += 1
            else:
                plans[c["i"]] = D.validate_scene(rule_scene(c, c["i"], portrait))
                report["rule_based"] += 1
        prev = "; ".join(f'{plans[c["i"]]["backdrop"].get("kind")}/' + ",".join(sorted({e["type"] for e in plans[c["i"]]["elements"]})) for c in batch[-3:])
    out = []
    for c in cs:
        sc = plans[c["i"]]
        sc["narration"] = c["text"]
        out.append(sc)
    print(f"DIRECTOR: {report['ai']} of {report['scenes']} scenes drawn by the AI director ({report.get('redrawn', 0)} redrawn after the relevance check), {report['rule_based']} by the rule-based director"
          + (f" | problems: {report['errors'][:3]}" if report["errors"] else ""))
    return out, cs, report


# ---------------- drawing ----------------
def frames(words, levels, total, W, H, fps, title="", context="", trend_note="", long=False, models=None):
    """Plan every scene, then return a generator of PIL frames. Planning happens now so a failure can be handled by the caller."""
    if os.getenv("DIRECTOR_MODE") == "stock" and H > W:
        return _stock_frames(words, levels, total, W, H, fps, title, context, models)
    plans, cs, report = plan_scenes(words, total, long, title, context, trend_note or TREND_NOTE, models, portrait=H > W)
    LAST_REPORT.update(report)
    for n, sc in enumerate(plans):  # last line of defence: a scene that cannot be drawn is replaced by one drawn from its own words
        try:
            D.draw_scene(sc, 270, 480, set(range(len(sc["elements"]))))
        except Exception as e:
            print("scene", n, "could not be drawn, using the rule-based drawing:", type(e).__name__, str(e)[:80])
            nsc = D.validate_scene(rule_scene(cs[n], n, H > W))
            nsc["narration"] = cs[n]["text"]
            plans[n] = nsc
            report["rule_based"] += 1
    if report["scenes"] and report["rule_based"] > 0.4 * report["scenes"] and os.getenv("DIRECTOR", "ai") != "rules":
        raise RuntimeError(f"the AI director failed on {report['rule_based']} of {report['scenes']} scenes: {report['errors'][:3]}")
    _used = [e.get("name") for sc in plans for e in sc.get("elements", []) if e.get("type") in ("prop", "pile") and e.get("name")]
    _rooms = [sc.get("backdrop", {}).get("kind") if isinstance(sc.get("backdrop"), dict) else sc.get("backdrop") for sc in plans]
    print(f"TOOLBOX USE: {len(set(_used))} different props in {len(_used)} placements, {len(set(_rooms))} different rooms in {len(_rooms)} scenes")
    if not PHOTOS_ON():
        for sc in plans:
            sc["elements"] = [x for x in sc.get("elements", []) if x.get("type") != "photo"] or sc.get("elements", [])
    if PHOTOS_ON():
        _attach_photos(plans, cs, title, context, models)
    rends = [D.SceneRenderer(sc, W, H) for sc in plans]
    for r, c in zip(rends, cs):  # build the first picture of each scene now: a drawing bug shows up before ffmpeg starts
        r.stage(0.0)
    return _gen(rends, cs, words, levels, total, W, H, fps), report


def _attach_photos(plans, cs, title, context, models):
    """Pin a real photo into every drawn scene, chosen by what the narration says (Pexels/Pixabay). The director may place its own; every other scene gets one
    on the side away from the host, drawn BEHIND the other elements. A failed search leaves the drawn scene as it was."""
    import stockscenes as K
    K.CACHE.mkdir(parents=True, exist_ok=True)
    models = models or DEFAULT_MODELS
    qs = {}
    for _try in range(1):  # Gemini is often overloaded: retry before settling for weak word-picking queries
        qs = K.queries([{"i": i, "text": c["text"]} for i, c in enumerate(cs)], title, context, _gemini, models)
        if qs.get("_ok"):
            break
    used, n_ok = set(), 0
    for i, sc in enumerate(plans):
        els = sc["elements"]
        mine = [e for e in els if e.get("type") == "photo"]
        if not mine:
            host = next((e for e in els if e.get("type") == "person" and e.get("speaker")), None)
            hx = float(host.get("x", 0.5)) if host else 0.5
            mine = [{"type": "photo", "x": 0.70 if hx < 0.5 else 0.30, "y": 0.33, "w": 250, "h": 330, "tilt": (-3, 3)[i % 2], "at": 0.0}]
            els.insert(0, mine[0])
        if not any(x.get("type") == "person" and x.get("speaker") for x in els):  # the host is in every scene, on the side away from the photo
            px = float(mine[0].get("x", 0.7))
            els.append({"type": "person", "who": "host", "x": 0.27 if px > 0.5 else 0.74, "y": 0.99, "scale": 0.93, "speaker": True, "pose": "explain", "face": "smile", "at": 0.0})
        e = mine[0]
        for q in [str(e.get("q", ""))[:50]] + qs.get(i, []):
            if q.strip():
                p = K.fetch(q, used, K.CACHE / f"d{i}.jpg")
                if p:
                    e["path"], e["found"] = p, q
                    n_ok += 1
                    print("  photo", i, cs[i]["text"][:36], "->", q)
                    break
        sc["elements"] = [x for x in els if x.get("type") != "photo" or x.get("path")] or els
    print(f"PHOTOS: {n_ok} of {len(plans)} scenes got a photo")


def _stock_frames(words, levels, total, W, H, fps, title, context, models):
    import stockscenes as K
    models = models or DEFAULT_MODELS
    gs = K.group(chunks(words, total, False))
    qs = K.queries(gs, title, context, _gemini, models)
    got = K.photos(gs, qs)
    rends, report = [], {"scenes": len(gs), "photo": 0, "fallback": 0, "queries": []}
    for g in gs:
        if g["i"] in got:
            rends.append(K.PhotoRenderer(got[g["i"]][0], W, H, g["i"]))
            report["photo"] += 1
            report["queries"].append(f'{g["text"][:40]} -> {got[g["i"]][1]}')
        else:
            sc = D.validate_scene(rule_scene(g, g["i"], True))
            sc["narration"] = g["text"]
            rends.append(D.SceneRenderer(sc, W, H))
            report["fallback"] += 1
    LAST_REPORT.update(report)
    print(f"STOCK: {report['photo']} of {report['scenes']} scenes use a real photo, {report['fallback']} fell back to drawings")
    for q in report["queries"]:
        print("  ", q)
    return _gen(rends, gs, words, levels, total, W, H, fps), report


def _gen(rends, cs, words, levels, total, W, H, fps):
    from scenes import hand_font  # noqa: F401  (font availability check happens in the renderer)
    si, last = 0, None
    fade = 0.2
    for n in range(int(total * fps)):
        t = n / fps
        while si + 1 < len(cs) and t >= cs[si + 1]["start"]:
            si += 1
        c = cs[si]
        ws = [w for _, w in words[c["a"]:c["b"] + 1]]
        widx = max(0, sum(1 for st, _ in words[c["a"]:c["b"] + 1] if st <= t) - 1)
        talk = float(levels[min(n, len(levels) - 1)]) if len(levels) else 0.0
        img = rends[si].frame(t - c["start"], max(c["end"] - c["start"], 0.5), talk, "", ws, widx, bubble=False).convert("RGB")
        since = t - c["start"]
        if si and since < fade and last is not None:
            a = D.ease(since / fade)
            z = 1 + 0.05 * a  # the old picture pushes in slightly while it dissolves: reads as one camera move, not a cut
            bw, bh = last.size
            out = last.resize((bw, bh), Image.BILINEAR, box=(bw * (1 - 1 / z) / 2, bh * (1 - 1 / z) / 2, bw * (1 + 1 / z) / 2, bh * (1 + 1 / z) / 2))
            img = Image.blend(out, img, a)
        else:
            last = img
        img = img.copy()
        ImageDraw.Draw(img).rectangle((0, 0, int(W * t / total), 12 if H > W else 8), fill=(255, 214, 10))
        yield img
