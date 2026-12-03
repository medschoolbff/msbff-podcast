"""Re-renders the cover art and video backgrounds (needs: pip install playwright && playwright install chromium)."""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
F = ROOT / "assets" / "fonts"
FACES = "".join(f"@font-face{{font-family:'Fredoka';font-weight:{w};src:url('file://{F}/Fredoka-{w}.ttf')}}" for w in (500, 600))


def bubble(t, me, s):
    bg, fg = ("#24466b", "#fffdf8") if me else ("#fffdf8", "#24466b")
    r = f"{s}px {s}px {s//5}px {s}px" if me else f"{s}px {s}px {s}px {s//5}px"
    al = "flex-end" if me else "flex-start"
    return (f'<div style="align-self:{al};background:{bg};color:{fg};border-radius:{r};padding:{s*0.45:.0f}px {s*0.7:.0f}px;'
            f'font-size:{s}px;font-weight:500;box-shadow:0 {s//6}px {s//2}px rgba(36,70,107,.12)">{t}</div>')


def page(w, h, inner, bg="#dcebf7"):
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{FACES}body{{margin:0}}</style></head><body>'
            f'<div style="width:{w}px;height:{h}px;box-sizing:border-box;background:{bg};font-family:Fredoka,sans-serif;'
            f'color:#24466b;position:relative;overflow:hidden">{inner}</div></body></html>')


def spark(x, y, s, c="#fffdf8"):
    return (f'<svg style="position:absolute;left:{x}px;top:{y}px" width="{s}" height="{s}" viewBox="0 0 24 24">'
            f'<path d="M12 0C13 8 16 11 24 12C16 13 13 16 12 24C11 16 8 13 0 12C8 11 11 8 12 0Z" fill="{c}"/></svg>')


COVER = page(3000, 3000, f'''{spark(2500,260,170)}{spark(300,2500,120)}{spark(2620,2350,90,'#fadce3')}
<div style="position:absolute;inset:0;padding:260px;display:flex;flex-direction:column;justify-content:space-between">
<div style="display:flex;flex-direction:column;gap:60px">{bubble('potassium is 2.8 😳 now what??',True,120)}{bubble('ok come here, let me explain 🩺',False,120)}</div>
<div><div style="font-size:330px;font-weight:600;line-height:.92;letter-spacing:-8px">med school<br>bff daily</div>
<div style="margin-top:60px;font-size:124px;font-weight:500;color:#a8475f">medicine, explained like a group chat</div>
<div style="margin-top:80px;display:flex;gap:40px;align-items:center;font-size:100px;font-weight:600"><span style="background:#fadce3;color:#7d3044;border-radius:999px;padding:24px 70px">Jess RN</span><span>+</span><span style="background:#fdf1c7;color:#6b4a0e;border-radius:999px;padding:24px 70px">Dr. Kim</span></div></div>
<div style="font-size:100px;font-weight:600;opacity:.8">@medschoolbff</div></div>''')

VIDEO = page(1920, 1080, f'''{spark(1760,70,70)}{spark(90,760,46)}
<div style="position:absolute;left:110px;top:90px;right:110px;display:flex;justify-content:space-between;align-items:flex-start">
<div><div style="font-size:96px;font-weight:600;line-height:.95;letter-spacing:-2px">med school bff daily</div>
<div style="font-size:42px;font-weight:500;color:#a8475f;margin-top:16px">medicine, explained like a group chat</div></div>
<div style="font-size:38px;font-weight:600;opacity:.8;margin-top:24px">@medschoolbff</div></div>
<div style="position:absolute;left:110px;right:110px;top:380px;display:flex;flex-direction:column;gap:28px;opacity:.55">
{bubble('🎧 also on Spotify + Apple Podcasts',True,46)}{bubble('fictional cases · education only · not medical advice',False,46)}</div>''')

CLIP = page(1080, 1920, f'''{spark(930,330,60)}{spark(70,1250,44)}
<div style="position:absolute;left:80px;right:80px;top:560px;display:flex;flex-direction:column;gap:30px;opacity:.5">
{bubble('wait what 😳',True,54)}{bubble('ok let me explain 🩺',False,54)}</div>
<div style="position:absolute;left:0;right:0;bottom:150px;text-align:center"><div style="font-size:58px;font-weight:600">med school bff daily</div>
<div style="font-size:36px;font-weight:500;color:#a8475f;margin-top:8px">full episode on Spotify + Apple · @medschoolbff</div></div>''')


async def main():
    tmp = ROOT / "build" / "art"
    tmp.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name, html, w, h in [("cover", COVER, 3000, 3000), ("video_bg", VIDEO, 1920, 1080), ("clip_bg", CLIP, 1080, 1920)]:
            f = tmp / f"{name}.html"; f.write_text(html)
            pg = await b.new_page(viewport={"width": w, "height": h})
            await pg.goto(f.as_uri()); await pg.evaluate("document.fonts.ready"); await pg.wait_for_timeout(300)
            await pg.screenshot(path=str(ROOT / "assets" / f"{name}.png"))
        await b.close()
    print("art rendered")

if __name__ == "__main__":
    asyncio.run(main())
