import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

PAGES = sys.argv[1]   # art/pages dir
OUT = sys.argv[2]
W, H = 1080, 1920
FB = "/usr/share/fonts/truetype/nanum/NanumSquareRoundB.ttf"
FR = "/usr/share/fonts/truetype/nanum/NanumSquareRoundR.ttf"
NAVY = (12, 52, 92)
TEAL = (0, 150, 170)

slides = [
    ("page-01-v2.png", "좋은 아침, 괌!", "Good morning, Guam!"),
    ("page-06-v1.png", "우리 배, 블루 크루즈!", "All aboard the Blue Cruise!"),
    ("page-07-v2.png", "구명조끼 착용 완료!", "Life vests on - safety first!"),
    ("page-08-v1.png", "부릉부릉, 출발!", "Vroom! Off we go!"),
    ("page-09-v1.png", "물고기가… 날아요?!", "A fish... flying?!"),
    ("page-10-v1.png", "쉿… 돌고래들의 집이에요", "Shh... this is their home."),
    ("page-11-v1.png", "돌고래다! 우와아!", "Dolphins! WOW!"),
    ("page-12-v1.png", "만지지 않아요, 손만 흔들어요", "We don't touch. We watch and wave."),
]

def bg():
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        c = tuple(int(a + (b - a) * t) for a, b in zip((205, 240, 252), (120, 205, 225)))
        d.line([(0, y), (W, y)], fill=c)
    return im

def center(d, y, text, font, fill, stroke=0, sfill=None):
    w = d.textlength(text, font=font)
    d.text(((W - w) / 2, y), text, font=font, fill=fill,
           stroke_width=stroke, stroke_fill=sfill)

def fit(d, text, path, size, maxw):
    while size > 30:
        f = ImageFont.truetype(path, size)
        if d.textlength(text, font=f) <= maxw:
            return f
        size -= 4
    return ImageFont.truetype(path, size)

def card(img, size=960, r=48):
    img = img.convert("RGB").resize((size, size), Image.LANCZOS)
    img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=80, threshold=2))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size, size], r, fill=255)
    return img, mask

def header(d):
    f = ImageFont.truetype(FB, 46)
    center(d, 110, "A Day with Pro Cheon", f, NAVY)
    f2 = ImageFont.truetype(FR, 36)
    center(d, 170, "천프로와 함께하는 하루", f2, TEAL)

# Title slide
im = bg(); d = ImageDraw.Draw(im)
src, m = card(Image.open(f"{PAGES}/page-06-v1.png"), 900)
im.paste(src, ((W - 900) // 2, 640), m)
center(d, 250, "천프로와 함께하는", ImageFont.truetype(FB, 88), NAVY)
center(d, 360, "괌 돌고래 투어 🐬".replace(" 🐬", ""), ImageFont.truetype(FB, 104), TEAL)
center(d, 500, "A Day with Pro Cheon", ImageFont.truetype(FB, 64), NAVY)
center(d, 1620, "3~5세 그림책 · Picture Book", ImageFont.truetype(FR, 48), NAVY)
im.save(f"{OUT}/s00.png")

for i, (fn, ko, en) in enumerate(slides, 1):
    im = bg(); d = ImageDraw.Draw(im)
    header(d)
    src, m = card(Image.open(f"{PAGES}/{fn}"))
    im.paste(src, (60, 300), m)
    fk = fit(d, ko, FB, 84, W - 100)
    center(d, 1340, ko, fk, NAVY, 6, (255, 255, 255))
    fe = fit(d, en, FR, 54, W - 120)
    center(d, 1470, en, fe, TEAL)
    im.save(f"{OUT}/s{i:02d}.png")

# End slide
im = bg(); d = ImageDraw.Draw(im)
src, m = card(Image.open(f"{PAGES}/page-12-v1.png"), 760)
im.paste(src, ((W - 760) // 2, 300), m)
center(d, 1150, "만지지 않고, 쫓지 않고,", ImageFont.truetype(FB, 70), NAVY)
center(d, 1240, "바라보며 손 흔들기 👋".replace(" 👋", ""), ImageFont.truetype(FB, 70), NAVY)
center(d, 1360, "Watch. Wave. Respect.", ImageFont.truetype(FB, 60), TEAL)
center(d, 1520, "그림책 곧 출간! · Coming soon", ImageFont.truetype(FB, 56), NAVY)
center(d, 1600, "EN · 한국어 · 日本語", ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 46), TEAL)
im.save(f"{OUT}/s99.png")
print("ok")
