"""Understand the whole script first, then give every narration segment a visual intent.

Two engines produce the same schema:
  - "llm": Gemini reads the complete script (needs GEMINI_API_KEY); output is schema-validated.
  - "heuristic": offline rules over concepts, entities, numbers and emotion. It is weaker than the LLM and says so in its output.
Nothing switches engine silently: the result records which engine ran.
"""
import json
import os
import re

CONCEPTS = {  # a vocabulary of ideas, not of scenes: each idea maps to ways of SHOWING it, chosen later by the director
    "decline": r"\b(loss|losing|fall|falls|fell|drop|dropped|decline|crash|collapse|fail|failed|bankrupt|layoffs?|cut|cuts|shrink|slump)\b",
    "growth": r"\b(grow|grew|growth|rise|rose|surge|record|boom|expand|expanded|expansion|increase|doubled|soar)\b",
    "conflict": r"\b(quit|quits|resign|resigned|fired|sue|sued|lawsuit|ban|banned|block|blocked|clash|dispute|refuse|refused|backlash|protest)\b",
    "risk": r"\b(risk|danger|warn|warns|warned|threat|unsafe|safety|harm|attack|breach|leak|leaked|hack|hacked|weapon|weapons)\b",
    "ai_model": r"\b(ai|model|models|gpt|llm|chatbot|neural|algorithm|training|trained|prediction|predictions|agent|agents|openai|anthropic|gemini|claude)\b",
    "hardware": r"\b(chip|chips|gpu|nvidia|datacenter|datacenters|server|servers|semiconductor|processor|cloud)\b",
    "health": r"\b(health|healthcare|patient|patients|doctor|doctors|disease|scan|hospital|medical|drug|diagnosis|cancer)\b",
    "money": r"\b(\$\d|billion|million|trillion|revenue|profit|price|prices|cost|costs|funding|valuation|invest|investor|investors|stock|stocks|market)\b",
    "geography": r"\b(global|worldwide|countries|country|international|europe|asia|china|india|us|america|world|region)\b",
    "people": r"\b(engineer|engineers|ceo|founder|employee|employees|workers|users|people|team|researcher|researchers)\b",
    "law": r"\b(law|laws|regulator|regulation|court|judge|government|senate|congress|policy|ruling|ban)\b",
    "question": r"\?",
    "comparison": r"\b(versus|vs|than|compared|instead|while|unlike|better|worse)\b",
    "cause": r"\b(because|so|therefore|means|leads?|caused|causing|as a result|which is why)\b",
}
EMOTION = {"alarm": r"\b(warn|danger|crash|collapse|threat|breach|leak|shock)\w*", "excitement": r"\b(record|launch|breakthrough|unveil|new|surge|soar)\w*",
           "worry": r"\b(risk|fear|concern|lose|lost|cut|fail)\w*", "curiosity": r"\?|\b(why|how|what if)\b"}
STOP = {"Tell", "Then", "Think", "Its", "Even", "Anthropic_", "The", "A", "An", "This", "That", "It", "He", "She", "They", "We", "You", "In", "On", "At", "But", "And", "So", "If", "When", "As", "For", "Is", "Now", "Here", "There", "What", "Why", "How"}
REQUIRED = ("segment_id", "narration", "meaning", "visual_intent", "visual_concept", "environment", "characters", "character_action",
            "emotional_tone", "camera_direction", "objects", "transition_reason")


class SchemaError(ValueError):
    pass


def validate_segment(seg):
    missing = [k for k in REQUIRED if k not in seg]
    if missing:
        raise SchemaError(f"segment {seg.get('segment_id')} is missing {missing}")
    if not isinstance(seg["objects"], list) or not isinstance(seg["characters"], list):
        raise SchemaError("objects and characters must be lists")
    return seg


def _split_long(sentence, target):
    """Cut a long sentence at the comma or conjunction nearest its middle so each piece is one idea."""
    words = sentence.split()
    if len(words) <= target * 1.4:
        return [sentence]
    cands = [i + 1 for i, w in enumerate(words[:-2]) if w.endswith(",") or words[i + 1].lower() in ("and", "but", "then", "while", "because", "so", "which")]
    cands = [i for i in cands if 3 <= i <= len(words) - 3]
    if not cands:
        return [sentence]
    cut = min(cands, key=lambda i: abs(i - len(words) / 2))
    return _split_long(" ".join(words[:cut]), target) + _split_long(" ".join(words[cut:]), target)


def split_segments(script, target_words=16):
    sentences = []
    for s in re.split(r"(?<=[.!?])\s+", script.strip()):
        if s.strip():
            sentences += _split_long(s.strip(), target_words)
    segs, cur = [], ""
    for s in sentences:
        if cur and len((cur + " " + s).split()) > target_words:
            segs.append(cur)
            cur = s
        else:
            cur = (cur + " " + s).strip()
    if cur:
        segs.append(cur)
    return segs


def entities(text):
    words = [m.group(0) for m in re.finditer(r"\b[A-Z][a-zA-Z0-9\-]+(?:\s+[A-Z][a-zA-Z0-9\-]+)*\b", text)
             if not (m.start() == 0 and " " not in m.group(0) and not re.search(r"[A-Z].*[A-Z]|\d", m.group(0)[1:] or ""))]
    out = []
    for w in words:
        w = " ".join(x for x in w.split() if x not in STOP)
        if w and w not in out:
            out.append(w)
    return out


WORDNUM = r"(?:one|two|three|four|five|six|seven|eight|nine|ten|twelve|twenty|thirty|forty|fifty|hundred|thousand|million|billion|trillion|double|triple)"
UNIT = r"(?:weeks?|months?|years?|days?|hours?|percent|times|dollars|million|billion|trillion|people|users|jobs)"


def numbers(text):
    digits = re.findall(r"\$?\d[\d,.]*\s?(?:billion|million|trillion|percent|%|k)?", text)
    spoken = re.findall(rf"\b{WORDNUM}\s+{UNIT}\b", text, re.I)  # 'six weeks', 'two billion dollars'
    return digits + spoken


def concepts(text):
    low = text.lower()
    return [c for c, rx in CONCEPTS.items() if re.search(rx, low if c != "question" else text)]


def tone(text):
    low = text.lower()
    for name, rx in EMOTION.items():
        if re.search(rx, low):
            return {"alarm": "serious", "excitement": "excited", "worry": "worried", "curiosity": "curious"}[name]
    return "neutral"


CONCEPT_ENV = {"decline": "corporate_office", "growth": "city_skyline", "conflict": "corporate_office", "risk": "server_room", "ai_model": "data_space",
               "hardware": "server_room", "health": "research_lab", "money": "trading_floor", "geography": "world_stage", "people": "open_office",
               "law": "courtroom_hall", "question": "data_space", "comparison": "split_stage", "cause": "data_space"}
CONCEPT_OBJECTS = {"decline": ["declining_chart", "financial_report"], "growth": ["rising_chart"], "conflict": ["resignation_letter", "door"], "risk": ["warning_sign", "shield"],
                   "ai_model": ["model_display", "neural_nodes"], "hardware": ["server_rack", "chip"], "health": ["scan_display", "clipboard"], "money": ["coin_stack", "price_ticker"],
                   "geography": ["globe", "route_markers"], "people": ["desk_group"], "law": ["gavel", "document"], "question": ["question_mark"], "comparison": ["two_panels"], "cause": ["arrow_chain"]}


def heuristic_segment(i, text, prev_env=None, n=1):
    cs = concepts(text)
    ents = entities(text)
    nums = numbers(text)
    main = cs[0] if cs else "ai_model"
    env = CONCEPT_ENV[main]
    objs = []
    for c in cs[:3]:
        objs += CONCEPT_OBJECTS[c]
    objs = list(dict.fromkeys(objs))[:4] or ["info_panel"]
    if nums:
        objs.append("number_card")
    for e in ents[:2]:
        objs.append(f"label:{e}")  # the story's own names become on-screen objects, so two stories never look alike
    role = "hook" if i == 0 else "ending" if i == n - 1 else "body"
    subject = ents[0] if ents else "the story"
    action = {"decline": "points_at_decline", "growth": "gestures_upward", "conflict": "reacts_with_concern", "risk": "warns_viewer", "question": "asks_viewer"}.get(main, "explains")
    return {
        "segment_id": f"seg_{i + 1:03d}", "narration": text, "role": role,
        "meaning": f"{subject}: {main.replace('_', ' ')}" + (f" involving {', '.join(nums[:2])}" if nums else ""),
        "visual_intent": f"Show {main.replace('_', ' ')} concerning {subject}" + (" and make the number memorable" if nums else ""),
        "visual_concept": f"{env.replace('_', ' ')} with {', '.join(o.replace('label:', 'a sign reading ') for o in objs[:3])}",
        "environment": env, "characters": ["main_character"], "character_action": action, "emotional_tone": tone(text),
        "camera_direction": "slow_push_in" if tone(text) in ("serious", "worried") else "static" if role == "body" else "dolly_in",
        "objects": objs, "concepts": cs, "entities": ents, "numbers": nums,
        "transition_reason": "Open on the hook." if i == 0 else "Close and invite the viewer." if i == n - 1 else f"Move on to {main.replace('_', ' ')}.",
    }


def _llm(script, key):
    import requests
    prompt = ("You are a story editor for an animated explainer. Read the full script, then split it into segments of 10-20 words. Return ONLY a JSON object "
              '{"main_topic":str,"central_argument":str,"opening_hook":str,"climax":str,"ending":str,"segments":[{' + ",".join(f'"{k}"' for k in REQUIRED) +
              '}]}. For each segment describe a concrete visual concept specific to THIS story; objects are short snake_case names or "label:<name>"; characters is ["main_character"] or []. '
              "Script:\n" + script)
    r = requests.post("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent", params={"key": key}, timeout=90,
                      json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json"}})
    r.raise_for_status()
    return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])


def understand(script, engine="auto", llm_call=None, target_words=16):
    """Return the full narrative understanding. engine: auto (LLM when a key exists, else heuristic), llm, heuristic."""
    key = os.getenv("GEMINI_API_KEY")
    use_llm = engine == "llm" or (engine == "auto" and (key or llm_call))
    if use_llm:
        data = (llm_call or (lambda s: _llm(s, key)))(script)
        for s in data["segments"]:
            validate_segment(s)
        data["engine"] = "llm"
        return data
    parts = split_segments(script, target_words)
    segs = [heuristic_segment(i, t, n=len(parts)) for i, t in enumerate(parts)]
    allc = [c for s in segs for c in s["concepts"]]
    top = max(set(allc), key=allc.count) if allc else "general"
    peak = max(segs, key=lambda s: len(s["concepts"]) + len(s["numbers"]))
    return {"engine": "heuristic", "main_topic": top.replace("_", " "), "central_argument": segs[0]["meaning"], "entities": list(dict.fromkeys(e for s in segs for e in s["entities"])),
            "opening_hook": segs[0]["narration"], "climax": peak["narration"], "ending": segs[-1]["narration"], "segments": segs,
            "note": "heuristic engine: weaker than the LLM engine, set GEMINI_API_KEY for semantic reading"}
