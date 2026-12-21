"""Which image generators work with our keys, how good, how fast? Saves samples to state/probe/. Prints status only, never keys."""
import base64, os, pathlib, time, urllib.parse
import requests
out = pathlib.Path("state/probe"); out.mkdir(parents=True, exist_ok=True)
KEY = os.environ.get("GEMINI_API_KEY", "")
STYLE = ("flat 2D cartoon explainer illustration, thick clean black outlines, bright flat colours, simple friendly characters with round heads, "
         "vertical 9:16 composition, no text, no logos, no real brands")
SCENES = {
  "mom_phone": "a worried mother in a living room staring at a smartphone showing a chat conversation, a teenager's empty bedroom door open behind her",
  "courtroom": "a courtroom with a judge at the bench, a lawyer pointing at a big screen showing a robot chatbot icon, scales of justice",
  "engineer_exit": "an engineer carrying a cardboard box with a plant and a mug out through the glass door of a modern office, colleagues watching",
}
r = requests.get("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers={"x-goog-api-key": KEY}, timeout=60)
names = [m["name"] for m in r.json().get("models", [])] if r.ok else []
print("models list status", r.status_code, "| image-ish:", [n.split("/")[-1] for n in names if "image" in n or "imagen" in n][:12])

def gemini_image(model, prompt):
    u = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    j = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]}}
    r = requests.post(u, headers={"x-goog-api-key": KEY}, json=j, timeout=180)
    if not r.ok:
        return None, f"{r.status_code} {r.text[:160]}"
    for c in r.json().get("candidates", []):
        for p in c.get("content", {}).get("parts", []):
            d = p.get("inlineData") or p.get("inline_data")
            if d:
                return base64.b64decode(d["data"]), "ok"
    return None, "no image in reply"

def imagen(model, prompt):
    u = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:predict"
    r = requests.post(u, headers={"x-goog-api-key": KEY}, json={"instances": [{"prompt": prompt}], "parameters": {"sampleCount": 1, "aspectRatio": "9:16"}}, timeout=180)
    if not r.ok:
        return None, f"{r.status_code} {r.text[:160]}"
    try:
        return base64.b64decode(r.json()["predictions"][0]["bytesBase64Encoded"]), "ok"
    except Exception as e:
        return None, f"bad reply {e}"

def pollinations(prompt):
    u = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt) + "?width=720&height=1280&model=flux&nologo=true&seed=3"
    r = requests.get(u, timeout=120)
    return (r.content, "ok") if r.ok and r.headers.get("content-type", "").startswith("image") else (None, f"{r.status_code}")

cands = [n.split("/")[-1] for n in names if "image" in n and "gemini" in n][:3] + [n.split("/")[-1] for n in names if "imagen" in n][:2]
print("trying", cands)
for sid, scene in SCENES.items():
    prompt = f"{STYLE}. Scene: {scene}"
    for m in cands:
        t = time.time()
        try:
            data, st = (imagen(m, prompt) if "imagen" in m else gemini_image(m, prompt))
        except Exception as e:
            data, st = None, f"error {str(e)[:100]}"
        print(sid, m, st, f"{time.time()-t:.1f}s", len(data or b""))
        if data:
            (out / f"{sid}__{m}.png").write_bytes(data)
    t = time.time()
    try:
        data, st = pollinations(prompt)
    except Exception as e:
        data, st = None, f"error {str(e)[:100]}"
    print(sid, "pollinations_flux", st, f"{time.time()-t:.1f}s", len(data or b""))
    if data:
        (out / f"{sid}__pollinations.jpg").write_bytes(data)
