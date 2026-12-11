import os, pathlib, requests, urllib.parse, time
out = pathlib.Path("state/samples"); out.mkdir(parents=True, exist_ok=True)
P = ("flat 2D cartoon illustration, thick clean black outlines, muted colours, simple round-headed characters with dot eyes and glasses, "
     "a tired software engineer in a blue shirt at a desk in a dim office at night, three glowing monitors with code, coffee mug, no text, wide 16:9")
for name, url in {
  "pollinations_flux": "https://image.pollinations.ai/prompt/" + urllib.parse.quote(P) + "?width=1280&height=720&model=flux&nologo=true&seed=7",
  "pollinations_default": "https://image.pollinations.ai/prompt/" + urllib.parse.quote(P) + "?width=1280&height=720&nologo=true&seed=7",
}.items():
    for attempt in range(2):
        try:
            t = time.time(); r = requests.get(url, timeout=120)
            print(name, r.status_code, r.headers.get("content-type"), len(r.content), f"{time.time()-t:.1f}s", r.text[:150] if r.status_code != 200 else "")
            if r.status_code == 200 and r.headers.get("content-type", "").startswith("image"):
                (out / f"{name}.jpg").write_bytes(r.content); break
        except Exception as e:
            print(name, "error", str(e)[:150])
