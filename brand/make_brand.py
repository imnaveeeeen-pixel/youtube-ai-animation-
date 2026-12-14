"""Channel profile picture (800x800) and banner (2560x1440, safe area 1546x423 in the centre) in the channel's own cartoon style."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import scenes as S
from scenes import Pen, hand_font

NAVY, PURPLE, YEL = (14, 18, 48), (92, 30, 120), (255, 214, 10)


def bg(pen):
    pen.gradient(NAVY, PURPLE, 0, pen.DH)
    for i in range(0, int(pen.DW), 46):  # faint grid of dots: a "tech" feel
        for j in range(0, int(pen.DH), 46):
            pen.d.ellipse((i * pen.k - 2, j * pen.k - 2, i * pen.k + 2, j * pen.k + 2), fill=(70, 80, 140))


def avatar(out):
    W = 800
    pen = Pen(W, W, W)
    bg(pen)
    pen.ellipse(400, 430, 330, 330, (36, 60, 140), w=0)
    S.person(pen, 400, 1420, "host", pose="stand", face="smile", scale=4.3)  # head and shoulders fill the circle YouTube will crop to
    img = pen.img.resize((W, W), Image.LANCZOS)
    mask = Image.new("L", (W, W), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, W - 1, W - 1), fill=255)
    out_img = Image.new("RGB", (W, W), (14, 18, 48))
    out_img.paste(img, (0, 0), mask)
    ImageDraw.Draw(out_img).ellipse((6, 6, W - 6, W - 6), outline=YEL, width=14)
    out_img.save(out)


def banner(out):
    W, H = 2560, 1440
    pen = Pen(W, H, H)
    bg(pen)
    cy = 780
    S.person(pen, 330, 1280, "host", pose="explain", face="smile", scale=2.7)
    S.robot(pen, 2250, 1250, scale=3.1, glow=(255, 200, 70), pose="give")
    img = pen.img.resize((W, H), Image.LANCZOS)
    d = ImageDraw.Draw(img)
    big, mid = hand_font(190), hand_font(66)
    title = "UrDailyAi"
    x = W / 2 - d.textlength(title, font=big) / 2
    d.text((x, 555), title, font=big, fill="white", stroke_width=10, stroke_fill=(10, 10, 30))
    sub = "AI NEWS  •  EVERY DAY"
    d.text((W / 2 - d.textlength(sub, font=mid) / 2, 790), sub, font=mid, fill=YEL, stroke_width=5, stroke_fill=(10, 10, 30))
    img.save(out)


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "brand")
    out.mkdir(exist_ok=True)
    avatar(out / "UrDailyAi_profile_800.png")
    banner(out / "UrDailyAi_banner_2560x1440.png")
