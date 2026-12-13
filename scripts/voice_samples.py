"""Make the same paragraph in several free US male voices so they can be compared by ear. Needs internet (Microsoft edge-tts)."""
import asyncio
import sys
from pathlib import Path

import edge_tts

TEXT = ("You think AI labs only race to go faster? Think again. This week, OpenAI admitted it paused training its most capable models back in September. "
        "Then Anthropic said it is delaying its next model by at least six weeks. Its CEO, Dario Amodei, proposed a waiting period. "
        "Nvidia chips, Gemini, Claude and GPT five point five cost billions of dollars. So are the labs finally slowing down, or just buying time? Tell me in the comments.")
VOICES = ["en-US-AndrewMultilingualNeural", "en-US-BrianMultilingualNeural", "en-US-GuyNeural", "en-US-ChristopherNeural", "en-US-EricNeural", "en-US-RogerNeural", "en-US-SteffanNeural", "en-US-AndrewNeural", "en-US-BrianNeural"]


async def one(v, out):
    await edge_tts.Communicate(TEXT, v, rate="-3%").save(str(out / f"{v}.mp3"))


def main():
    out = Path("out/voice_samples")
    out.mkdir(parents=True, exist_ok=True)
    print("edge-tts", getattr(edge_tts, "__version__", "?"))
    ok = 0
    for v in VOICES:
        try:
            asyncio.run(one(v, out))
            print("OK  ", v, (out / f"{v}.mp3").stat().st_size)
            ok += 1
        except Exception as e:
            print("FAIL", v, type(e).__name__, str(e)[:120])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
