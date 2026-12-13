"""Render a test video with the real pipeline pieces (locked voice + AI scene director). Nothing is uploaded.  python scripts/test_direct.py short|long OUTDIR"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pipeline

SHORT = ("You think AI labs only race to go faster? Think again. OpenAI just paused training of its next model for six months. "
         "Anthropic is delaying its release too. CEO Dario Amodei says safety needs more time than the market wants to give. "
         "NVIDIA chips are still sold out, and Google Gemini keeps shipping. So are they slowing down, or just buying time? Tell me in the comments.")
LONG = (SHORT + " Here is the bigger picture. Regulators in the US and the EU are asking tougher questions about large models. "
        "Investors poured more than 40 billion dollars into AI startups this quarter. Meanwhile engineers say the real bottleneck is power for data centers, not code. "
        "That is why every lab is signing deals for GPUs and electricity at the same time. If one of them stops, the others get a head start. "
        "And that is the tension behind this pause: nobody wants to be first to slow down, and nobody wants to be the one who shipped something unsafe. "
        "We will keep tracking it every single day, so subscribe and join the discussion.")

kind, out = sys.argv[1], Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
audio = out / "voice.wav"
pipeline.OUT = out
text = SHORT if kind == "short" else LONG
words = pipeline.speak(text, audio)
if kind == "short":
    import visuals
    script = {"title": "AI labs hit the brakes", "hook": text, "body": "", "closer": ""}
    pipeline.render(script, audio, words)
else:
    import longform
    longform.TITLE = "AI labs hit the brakes"
    segs = [{"kind": "intro", "title": "Pause", "text": text, "mood": "neutral"}]
    pipeline.BLONG = True
    longform.render(segs, audio, words, out)
print("done", [str(p) for p in out.glob("*.mp4")])
