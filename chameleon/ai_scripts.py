"""AI-track-only script prompts, 14-day event deduplication, conceptual bank & quality gates.

Strictly scoped to Ur Daily AI (TRACK == "ai", CHAMELEON_STYLE == "1").
Other channels in this repository do not import or depend on this module.
"""
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

BANK_PATH = Path(__file__).resolve().parent.parent / "state" / "evergreen_bank_ai.json"

STOP_WORDS = set(
    "the and for with from that this are was were will has have its new says say how why what who "
    "can after over into about more than out you your just now here there when while where does "
    "did not but one two three first last using use used make makes made get gets got".split()
)

BANNED_CLICHES = re.compile(
    r"\b(bombshell|game[- ]changer|insane|mind[- ]blowing|shocking truth|you won'?t believe|"
    r"nobody mentions|nobody talks about|like and subscribe|hit subscribe|drop a comment|"
    r"tell me in the comments|follow for more|stay tuned)\b",
    re.I,
)

NUM_RE = re.compile(r"\d+(?:\.\d+)?")
ENTITIES = (
    "openai", "chatgpt", "google", "gemini", "anthropic", "claude", "meta", "llama",
    "nvidia", "microsoft", "copilot", "apple", "siri", "amazon", "tesla", "xai", "grok",
    "deepseek", "mistral", "perplexity", "whatsapp", "youtube", "android", "iphone", "faa", "ftc",
)


def _tokens(text):
    return {w for w in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(w) > 2 and w not in STOP_WORDS}


def _numbers(text):
    return set(NUM_RE.findall((text or "").replace(",", "")))


def _entities(text):
    low = (text or "").lower()
    return {e for e in ENTITIES if re.search(r"\b" + re.escape(e) + r"\b", low)}


def make_story_signature(title, summary="", when_iso=None):
    return {
        "date": when_iso or datetime.now(timezone.utc).date().isoformat(),
        "title": (title or "")[:120],
        "keys": sorted(_tokens(f"{title} {summary[:260]}"))[:24],
        "entities": sorted(_entities(f"{title} {summary[:260]}")),
    }


def prune_signatures(sigs, days=14, limit=80):
    cutoff = (datetime.now(timezone.utc).date() - timedelta(days=days)).isoformat()
    kept = [s for s in (sigs or []) if isinstance(s, dict) and s.get("date", "") >= cutoff]
    return kept[-limit:]


def is_duplicate_event(item, history, days=14):
    """True if item covers the SAME real-world event as a recent video (even from another outlet!)."""
    cand_title = item.get("title", "")
    cand_text = f"{cand_title} {item.get('summary', '')[:260]}"
    cand_keys = _tokens(cand_text)
    cand_tkeys = _tokens(cand_title)
    cand_ents = _entities(cand_text)

    sigs = list(prune_signatures(history.get("story_signatures"), days=days))
    # Also inspect recent video titles even before signatures existed
    for v in history.get("videos", [])[-25:]:
        if v.get("track", "ai") == "ai" and v.get("title"):
            sigs.append({"title": v["title"], "keys": list(_tokens(v["title"])), "entities": list(_entities(v["title"]))})

    for s in sigs:
        sk = set(s.get("keys") or [])
        st = _tokens(s.get("title", ""))
        se = set(s.get("entities") or [])
        if not cand_tkeys or not st:
            continue
        title_overlap = len(cand_tkeys & st)
        title_union = len(cand_tkeys | st) or 1
        # Same story from two different outlets (e.g., Gemini teen lawsuit on Ars & Verge)
        if title_overlap / title_union >= 0.42:
            return True
        if title_overlap >= 3 and (cand_ents & se):
            return True
        if len(cand_keys & sk) >= 6 and (cand_ents & se):
            return True
    return False


def pick_evergreen_topic(kind, history):
    """Pick the next pure conceptual topic from state/evergreen_bank_ai.json without repeating."""
    bank = json.loads(BANK_PATH.read_text(encoding="utf-8"))
    key = "long" if kind == "long" else "shorts"
    hist_key = "evergreen_long_used" if kind == "long" else "evergreen_short_used"
    pool = bank.get(key) or []
    used = set(history.get(hist_key) or [])
    fresh = [x for x in pool if x["topic"] not in used]
    if not fresh:
        history[hist_key] = []
        fresh = pool
    # Deterministic gentle rotation by count
    return fresh[0]


AI_NEWS_SHORT_PROMPT = """You write ONE sharp ~25-second YouTube Short for "Ur Daily AI" (host: KAI, a sharp, curious, plain-English tech analyst).
Visual style routed for this story: {story_type} | Hook archetype: {hook_archetype}

CRITICAL GOAL: Maximize full-watch retention and seamless looping.
- NO intro fluff ("Today in AI...", "Breaking news...").
- NO spoken CTA ("like, comment, subscribe", "tell me in the comments", "follow").
- NEVER repeat canned phrases like "But here is the part nobody mentions" or hype words (bombshell, shocking, game-changer, insane).
- Pick the highest-stakes story from SOURCES (prefer real human conflict, lawsuits, resignations, safety incidents, or changes affecting a viewer's money, phone, job, or privacy).
- Use ONLY facts and numbers present in the chosen source. Say who claims it when it is a claim.

EXACT 6-BEAT STRUCTURE (Total: 60-74 spoken words, ~24-27 seconds):
1. `hook` (7-10 words): Instant tension, contradiction, or personal stake. Withhold the answer!
2. `setup` (10-14 words): Minimum facts needed to care. No filler.
3. `rehook_1` (7-10 words): Fresh twist or buried detail that restarts curiosity (fires at ~7s — unique to this story!).
4. `proof` (14-20 words): Concrete evidence from the source, plain words, vivid short sentences.
5. `rehook_2` (7-10 words): Escalates stakes or reveals the second catch right before the end (~16s).
6. `final_answer` (9-13 words): The crisp earned payoff/answer right at the end, phrased to echo the opening words so the Short loops seamlessly back to `hook`!

Return JSON ONLY:
{{"title":"45-68 chars, concrete who+what+stake","thumb_main":"1-3 words","thumb_sub":"2-4 words","source_id":0,"hook":"","setup":"","rehook_1":"","proof":"","rehook_2":"","final_answer":"","mood":"shocked|worried|thinking|excited|serious"}}

RECENT TITLES (do not repeat pattern): {past}
SOURCES:
{sources}"""


AI_EVERGREEN_SHORT_PROMPT = """You write ONE sharp ~25-second PURE CONCEPTUAL YouTube Short for "Ur Daily AI" (host: KAI, a sharp, curious, plain-English tech analyst).
TOPIC: {topic}
CORE INSIGHT: {hook_hint}
Hook archetype: {hook_archetype}

CRITICAL GOAL: Maximize full-watch retention and seamless looping.
- NO intro fluff, NO textbook definition opening, NO news date references.
- NO spoken CTA ("like, comment, subscribe", "tell me below", "follow").
- NEVER use hype clichés ("bombshell", "game-changer", "insane", "nobody mentions").
- Do NOT invent fake statistics or brand-specific rumors. Stick to real, durable AI mechanics and practical everyday insight.

EXACT 6-BEAT STRUCTURE (Total: 60-74 spoken words, ~24-27 seconds):
1. `hook` (7-10 words): Concrete relatable surprise or mistake about "{topic}". Withhold the real reason!
2. `setup` (10-14 words): Show the quick everyday example so the viewer nods "yes, that happens to me."
3. `rehook_1` (7-10 words): Shatter the obvious explanation (~7s mark — fresh wording tied to THIS concept).
4. `proof` (14-20 words): Plain-English mechanism or crisp analogy explaining what is REALLY happening under the hood.
5. `rehook_2` (7-10 words): Why that hidden quirk quietly flips the outcome for the viewer (~16s mark).
6. `final_answer` (9-13 words): Crisp actionable takeaway/answer echoing the `hook` words so it loops seamlessly back to frame 1!

Return JSON ONLY:
{{"title":"45-68 chars, curiosity-driven honest title","thumb_main":"1-3 words","thumb_sub":"2-4 words","hook":"","setup":"","rehook_1":"","proof":"","rehook_2":"","final_answer":"","mood":"thinking|excited|curious|serious"}}

RECENT TITLES (do not repeat pattern): {past}"""


AI_EVERGREEN_LONG_PROMPT = """You write ONE ~4-minute evergreen YouTube explainer for "Ur Daily AI" (host: KAI, a calm, sharp, friendly tech analyst). US audience, mostly adults, many students.
SEARCH PHRASE (the exact words people type into YouTube): {search}
TOPIC: {topic}
CORE ANGLE: {angle}

WHAT THIS VIDEO MUST DO: answer the search phrase clearly and keep people watching to the end. Viewers leave in the first 30 seconds and at every boring stretch, so the video is built from one hook and two re-hooks.

RULES:
- Evergreen only: zero daily news, zero rumors, zero invented statistics, fake studies, prices, version numbers or benchmark scores. Use clear reasoning, how-it-works mechanics and everyday analogies. If you name products (ChatGPT, Gemini, Claude), describe lasting differences and say "it depends on the task" where it truly does.
- Plain, warm, conversational American English: "you", contractions, short sentences, one idea per sentence.
- Every part must give the viewer something concrete they can try or check today (one example per part).
- Never say any of: bombshell, game-changer, insane, mind-blowing, nobody mentions, nobody talks about, like and subscribe, drop a comment, tell me in the comments, stay tuned.

STRUCTURE (total 560-640 spoken words, about 4 minutes):
1. `intro` = THE HOOK (50-70 words). Sentence 1 (12 words or fewer) states the viewer's exact question or the surprising problem in the SEARCH PHRASE's words. Then the stake ("this decides whether..."), then promise the answer arrives at the end and name the 3 parts coming. Do NOT give the verdict yet.
2. `layer_1` (120-150 words, headline 6 words or fewer): the common belief or simple model, with one example. The LAST sentence is a cliffhanger that opens a loop ("...but that rule breaks the moment you try X.").
3. `layer_2` (140-170 words, headline 6 words or fewer): FIRST sentence is RE-HOOK 1: it breaks what part 1 taught and promises the real reason. Then the real mechanism with one everyday analogy and one example the viewer can try.
4. `layer_3` (130-160 words, headline 6 words or fewer): FIRST sentence is RE-HOOK 2: a new twist, trade-off or mistake that most people make. Then what goes wrong and how to spot or avoid it.
5. `answer` (95-125 words, headline 6 words or fewer): the clear verdict or simple decision rule that answers the SEARCH PHRASE in 2-3 sentences, a 3-step "do this today", then a closing line that echoes the first words of the hook so the video loops. End with ONE short side-picking question for viewers (not a request to subscribe).

TITLE: 40-62 characters. It STARTS with the SEARCH PHRASE (or its most natural wording), then a short curiosity or benefit tail after a colon. No year, no ALL CAPS, no clickbait lies.
THUMBNAIL TEXT: `thumb_main` = 2-3 huge words, 18 characters or fewer in total, a question or a claim (like "WHICH AI?" or "AI LIES?"). `thumb_sub` = 3 words or fewer, 22 characters or fewer.

Also return `faq`: exactly 3 short question-and-answer pairs that repeat facts from the narration, written for the search description.

Return JSON ONLY:
{{"title":"","thumb_main":"","thumb_sub":"","intro":"","chapters":[{{"role":"layer_1","headline":"","is_rehook":false,"narration":""}},{{"role":"layer_2","headline":"","is_rehook":true,"narration":""}},{{"role":"layer_3","headline":"","is_rehook":true,"narration":""}},{{"role":"answer","headline":"","is_rehook":false,"narration":""}}],"faq":[{{"q":"","a":""}}]}}

RECENT TITLES (do not repeat their pattern): {past}"""


def check_short(script, source_item=None):
    """Automated internal quality gate for 25s Chameleon Shorts."""
    req = ("title", "hook", "setup", "rehook_1", "proof", "rehook_2", "final_answer")
    for k in req:
        if not isinstance(script.get(k), str) or not script[k].strip():
            raise ValueError(f"missing {k}")
    if len(script["title"]) > 82:
        raise ValueError("title too long")
    spoken = " ".join(script[k] for k in ("hook", "setup", "rehook_1", "proof", "rehook_2", "final_answer"))
    wc = len(spoken.split())
    if not 50 <= wc <= 88:
        raise ValueError(f"short word count out of range ({wc}; target 60-74)")
    if len(script["hook"].split()) > 13:
        raise ValueError(f"hook too long ({len(script['hook'].split())} words)")
    if BANNED_CLICHES.search(spoken + " " + script["title"]):
        raise ValueError("contains banned cliche or spoken CTA")
    if source_item is not None:
        sid = script.get("source_id")
        if type(sid) is not int:
            raise ValueError("invalid source_id")
        src_nums = _numbers(f"{source_item.get('title', '')} {source_item.get('summary', '')}")
        used_nums = _numbers(spoken + " " + script["title"])
        extra = used_nums - src_nums
        if extra:
            raise ValueError(f"numbers not in source: {sorted(extra)}")
    return True


def check_long(script):
    """Quality gate for the ~4-minute evergreen explainers (one hook, two re-hooks)."""
    for k in ("title", "intro"):
        if not isinstance(script.get(k), str) or not script[k].strip():
            raise ValueError(f"missing {k}")
    if not 25 <= len(script["title"]) <= 70:
        raise ValueError(f"title length out of range ({len(script['title'])})")
    for k, limit in (("thumb_main", 22), ("thumb_sub", 26)):
        v = script.get(k)
        if v is not None and (not isinstance(v, str) or len(v) > limit):
            raise ValueError(f"{k} too long for a thumbnail (max {limit} characters)")
    chapters = script.get("chapters")
    if not isinstance(chapters, list) or len(chapters) != 4:
        raise ValueError("long video must have exactly 4 chapters (layer_1, layer_2, layer_3, answer)")
    intro_w = len(script["intro"].split())
    if not 35 <= intro_w <= 95:
        raise ValueError(f"hook (intro) length out of range ({intro_w}; target 50-70)")
    all_text = [script["title"], script["intro"]]
    total_w = intro_w
    for ch in chapters:
        if not isinstance(ch, dict) or not ch.get("headline") or not ch.get("narration"):
            raise ValueError("chapter missing headline or narration")
        wc = len(ch["narration"].split())
        if not 60 <= wc <= 230:
            raise ValueError(f"chapter {ch.get('role')} length out of range ({wc})")
        total_w += wc
        all_text.append(ch["narration"])
    if not 500 <= total_w <= 720:
        raise ValueError(f"word count out of range ({total_w}; target 560-640 for about 4 minutes)")
    if BANNED_CLICHES.search(" ".join(all_text)):
        raise ValueError("long script contains banned cliche or beg CTA")
    return True


def build_long_segments(script):
    """Convert a Chameleon documentary script into flat segment dicts for chameleon.renderer.render_long()."""
    segs = [{
        "kind": "intro",
        "role": "hook",
        "title": script["title"],
        "text": script["intro"].strip(),
        "outlet": "",
        "is_rehook": False,
        "n": 0,
    }]
    for idx, ch in enumerate(script["chapters"], 1):
        role = ch.get("role", "build")
        segs.append({
            "kind": "outro" if role == "answer" else "story",
            "role": role,
            "title": ch["headline"].strip(),
            "text": ch["narration"].strip(),
            "outlet": "",
            "is_rehook": bool(ch.get("is_rehook")),
            "n": idx,
        })
    return segs


def generate_json(prompt, models):
    import os
    import requests
    last = None
    for model in models:
        for _ in range(2):
            try:
                r = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                    headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
                    json={
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.78},
                    },
                    timeout=120,
                )
                r.raise_for_status()
                return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
            except Exception as e:
                last = e
                print(f"chameleon script model {model} failed:", type(e).__name__, str(e)[:100])
    raise RuntimeError(f"all script models failed: {last}")
