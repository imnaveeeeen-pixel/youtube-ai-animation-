"""Drawing plan for the sample script, written scene by scene for THIS story (acting as the director). In production an AI model writes this JSON from the script."""
import json

HOST = lambda x, pose, face, s=0.95: {"type": "person", "who": "host", "x": x, "y": 0.99, "scale": s, "pose": pose, "face": face, "speaker": True}
WHITE = (250, 250, 250)
scenes = [
 {"narration": "You think AI labs only race to go faster?", "backdrop": {"kind": "outdoor"}, "camera": {"move": "push"}, "elements": [
   {"type": "robot", "x": 0.2, "y": 0.5, "scale": 0.62, "glow": None}, {"type": "robot", "x": 0.46, "y": 0.5, "scale": 0.62, "color": [255, 160, 60], "at": 0.2},
   {"type": "icon", "name": "flag", "x": 0.84, "y": 0.34, "r": 58, "at": 0.35}, {"type": "icon", "name": "bolt", "x": 0.09, "y": 0.3, "r": 30, "at": 0.2},
   {"type": "arrow", "x": 0.1, "y": 0.18, "tx": 0.74, "ty": 0.18, "at": 0.5}, {"type": "label", "x": 0.42, "y": 0.12, "text": "FASTER! FASTER!", "size": 40, "color": [200, 40, 40], "at": 0.55},
   HOST(0.74, "point", "smile")]},
 {"narration": "Think again.", "backdrop": {"kind": "black"}, "camera": {"move": "push"}, "elements": [
   {"type": "icon", "name": "pause", "x": 0.5, "y": 0.2, "r": 80}, {"type": "text_card", "x": 0.5, "y": 0.42, "text": "THINK AGAIN.", "size": 70, "w": 460, "at": 0.15}, HOST(0.27, "cheeks", "shock")]},
 {"narration": "This week, OpenAI admitted it paused training.", "backdrop": {"kind": "room", "wall": [226, 232, 244], "floor": [150, 150, 164], "window": False}, "camera": {"move": "pan_right"}, "elements": [
   {"type": "person", "who": "exec", "x": 0.2, "y": 0.5, "scale": 0.72, "pose": "hips", "face": "worry"}, {"type": "sign", "x": 0.46, "y": 0.5, "w": 176, "size": 36, "text": "OpenAI", "at": 0.1},
   {"type": "screen", "kind": "text", "x": 0.76, "y": 0.42, "w": 220, "h": 140, "text": "TRAINING PAUSED", "at": 0.4}, {"type": "icon", "name": "pause", "x": 0.76, "y": 0.14, "r": 44, "at": 0.6},
   HOST(0.74, "explain", "flat")]},
 {"narration": "Its most capable models, back in September.", "backdrop": {"kind": "tech"}, "camera": {"move": "push"}, "elements": [
   {"type": "robot", "x": 0.5, "y": 0.52, "scale": 0.95, "color": [255, 200, 70]}, {"type": "label", "x": 0.5, "y": 0.09, "text": "MOST CAPABLE MODEL", "size": 38, "color": WHITE, "w": 420, "at": 0.25},
   {"type": "icon", "name": "star", "x": 0.2, "y": 0.2, "r": 32, "at": 0.3}, {"type": "icon", "name": "calendar", "x": 0.83, "y": 0.34, "r": 56, "text": "SEP", "at": 0.55}, HOST(0.27, "explain", "flat")]},
 {"narration": "The reason? Safety and security work.", "backdrop": {"kind": "plain", "wall": [238, 242, 252]}, "camera": {"move": "still"}, "elements": [
   {"type": "icon", "name": "shield", "x": 0.28, "y": 0.3, "r": 84}, {"type": "label", "x": 0.28, "y": 0.47, "text": "SAFETY", "size": 40, "at": 0.15},
   {"type": "icon", "name": "lock", "x": 0.72, "y": 0.3, "r": 72, "at": 0.45}, {"type": "label", "x": 0.72, "y": 0.47, "text": "SECURITY", "size": 40, "at": 0.5}, HOST(0.5, "point", "flat")]},
 {"narration": "Then Anthropic said it is delaying its next model", "backdrop": {"kind": "room", "wall": [214, 226, 238], "window": False}, "camera": {"move": "push"}, "elements": [
   {"type": "screen", "kind": "browser", "x": 0.5, "y": 0.46, "w": 420, "h": 280, "text": "ANTHROPIC DELAYS NEXT MODEL"}, {"type": "icon", "name": "hourglass", "x": 0.86, "y": 0.14, "r": 42, "at": 0.55},
   {"type": "icon", "name": "bell", "x": 0.14, "y": 0.14, "r": 36, "at": 0.3}, HOST(0.73, "explain", "worry")]},
 {"narration": "by at least six weeks.", "backdrop": {"kind": "plain", "wall": [250, 244, 226]}, "camera": {"move": "push"}, "elements": [
   {"type": "screen", "kind": "number", "x": 0.5, "y": 0.5, "w": 380, "h": 260, "text": "6+", "text2": "WEEKS LATER"}, {"type": "icon", "name": "calendar", "x": 0.16, "y": 0.13, "r": 46, "text": "WK", "at": 0.3},
   {"type": "icon", "name": "clock", "x": 0.85, "y": 0.13, "r": 42, "at": 0.45}, HOST(0.27, "cheeks", "worry")]},
 {"narration": "Its CEO, Dario Amodei, even proposed a waiting period", "backdrop": {"kind": "stage", "wall": [60, 70, 110], "floor": [90, 80, 100]}, "camera": {"move": "pan_left"}, "elements": [
   {"type": "person", "who": "boss", "x": 0.3, "y": 0.5, "scale": 0.82, "pose": "explain", "face": "flat"}, {"type": "label", "x": 0.3, "y": 0.545, "text": "Dario Amodei", "size": 30, "color": WHITE, "w": 260, "at": 0.15},
   {"type": "sign", "x": 0.74, "y": 0.5, "w": 200, "size": 24, "text": "ANTHROPIC CEO", "at": 0.2}, {"type": "icon", "name": "hourglass", "x": 0.74, "y": 0.16, "r": 54, "at": 0.55}, HOST(0.5, "point", "flat", 0.9)]},
 {"narration": "before a new model can help build its successor.", "backdrop": {"kind": "tech"}, "camera": {"move": "push"}, "elements": [
   {"type": "robot", "x": 0.2, "y": 0.5, "scale": 0.52}, {"type": "icon", "name": "hourglass", "x": 0.5, "y": 0.2, "r": 46, "at": 0.3}, {"type": "label", "x": 0.5, "y": 0.3, "text": "WAIT", "size": 40, "color": WHITE, "at": 0.35},
   {"type": "arrow", "x": 0.34, "y": 0.42, "tx": 0.62, "ty": 0.42, "at": 0.45, "color": [250, 200, 60]}, {"type": "robot", "x": 0.82, "y": 0.52, "scale": 0.78, "color": [255, 160, 60], "at": 0.6},
   {"type": "icon", "name": "question", "x": 0.82, "y": 0.1, "r": 36, "at": 0.7}, HOST(0.5, "explain", "flat")]},
 {"narration": "So are the labs finally slowing down, or just buying time?", "backdrop": {"kind": "stage", "wall": [236, 226, 244], "floor": [170, 150, 190]}, "camera": {"move": "push"}, "elements": [
   {"type": "icon", "name": "question", "x": 0.5, "y": 0.14, "r": 60}, {"type": "sign", "x": 0.26, "y": 0.5, "w": 210, "size": 34, "text": "SLOWING DOWN", "at": 0.35}, {"type": "icon", "name": "pause", "x": 0.26, "y": 0.28, "r": 42, "at": 0.35},
   {"type": "sign", "x": 0.74, "y": 0.5, "w": 210, "size": 34, "text": "BUYING TIME", "at": 0.7}, {"type": "icon", "name": "clock", "x": 0.74, "y": 0.28, "r": 42, "at": 0.7}, HOST(0.5, "chin", "flat", 0.9)]},
 {"narration": "Tell me in the comments.", "backdrop": {"kind": "room", "wall": [252, 236, 214], "floor": [190, 150, 110]}, "camera": {"move": "push"}, "elements": [
   {"type": "icon", "name": "comment", "x": 0.5, "y": 0.3, "r": 100}, {"type": "icon", "name": "heart", "x": 0.2, "y": 0.14, "r": 36, "at": 0.4}, {"type": "icon", "name": "bell", "x": 0.82, "y": 0.14, "r": 38, "at": 0.55}, HOST(0.5, "cheer", "laugh", 1.0)]},
]
for i, s in enumerate(scenes, 1):
    s["scene_id"] = f"scene_{i:03d}"
    for e in s["elements"]:
        if e.get("glow") is None and "glow" in e:
            del e["glow"]
json.dump({"format": "short", "director": "hand-written for this script (stands in for the AI director)", "scenes": scenes}, open("samples/plan_ai_news.json", "w"), indent=1)
print(len(scenes), "scenes")
