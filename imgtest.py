"""Try every Gemini/Imagen image model on this key with one cartoon prompt; save results into state/samples."""
import base64, os, requests, pathlib
key = os.environ["GEMINI_API_KEY"]; h = {"x-goog-api-key": key}
base = "https://generativelanguage.googleapis.com/v1beta"
models = requests.get(f"{base}/models?pageSize=200", headers=h, timeout=30).json().get("models", [])
cands = [(m["name"].split("/")[-1], m.get("supportedGenerationMethods", [])) for m in models if "image" in m["name"] or "imagen" in m["name"]]
print("candidates:", cands)
PROMPT = ("Flat 2D cartoon illustration, thick clean black outlines, muted colours, simple round-headed characters with dot eyes and glasses. "
          "Scene: a tired software engineer in a blue shirt sits at a desk in a dim office at night, three monitors glowing with code, mug of coffee. 16:9, no text.")
out = pathlib.Path("state/samples"); out.mkdir(parents=True, exist_ok=True)
for name, methods in cands:
    try:
        if "predict" in methods:
            r = requests.post(f"{base}/models/{name}:predict", headers=h, json={"instances": [{"prompt": PROMPT}], "parameters": {"sampleCount": 1, "aspectRatio": "16:9"}}, timeout=120)
            print(name, r.status_code, r.text[:200] if r.status_code != 200 else "ok")
            if r.status_code == 200:
                (out / f"{name}.png").write_bytes(base64.b64decode(r.json()["predictions"][0]["bytesBase64Encoded"]))
        elif "generateContent" in methods:
            r = requests.post(f"{base}/models/{name}:generateContent", headers=h, json={"contents": [{"parts": [{"text": PROMPT}]}], "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]}}, timeout=120)
            print(name, r.status_code, r.text[:200] if r.status_code != 200 else "ok")
            if r.status_code == 200:
                for p in r.json()["candidates"][0]["content"]["parts"]:
                    if "inlineData" in p:
                        (out / f"{name}.png").write_bytes(base64.b64decode(p["inlineData"]["data"])); break
    except Exception as e:
        print(name, "error", str(e)[:150])
