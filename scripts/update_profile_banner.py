from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from urllib.request import Request, urlopen

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "pexels-quang-nguyen-vinh-222549-2131949.jpg"
OUTPUT = ROOT / "profile-banner.png"
WIDTH, HEIGHT = 1600, 480
TIMEZONE = timezone(timedelta(hours=7))
LATITUDE, LONGITUDE = 16.0544, 108.2022

WEATHER_LABELS = {
    0: "Trời quang", 1: "Ít mây", 2: "Có mây", 3: "Nhiều mây",
    45: "Sương mù", 48: "Sương muối", 51: "Mưa phùn", 53: "Mưa phùn",
    55: "Mưa phùn", 56: "Mưa phùn", 57: "Mưa phùn", 61: "Mưa nhẹ",
    63: "Mưa", 65: "Mưa lớn", 66: "Mưa lạnh", 67: "Mưa lạnh",
    71: "Tuyết nhẹ", 73: "Tuyết", 75: "Tuyết lớn", 77: "Mưa tuyết",
    80: "Mưa rào", 81: "Mưa rào", 82: "Mưa rào lớn", 85: "Mưa tuyết",
    86: "Mưa tuyết lớn", 95: "Dông", 96: "Dông mưa đá", 99: "Dông mưa đá",
}


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = (
        [
            "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for candidate in candidates:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def get_weather() -> tuple[float, int]:
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={LATITUDE}&longitude={LONGITUDE}"
        "&current=temperature_2m,weather_code&timezone=Asia%2FBangkok"
    )
    request = Request(url, headers={"User-Agent": "trieuunv-profile-banner/1.0"})
    with urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))
    current = data["current"]
    return float(current["temperature_2m"]), int(current["weather_code"])


def make_banner() -> None:
    now = datetime.now(TIMEZONE)
    temperature, code = get_weather()
    if now.hour < 5 or now.hour >= 22:
        time_of_day = "BAN \u0110\u00caM"
    elif now.hour < 12:
        time_of_day = "BU\u1ed4I S\u00c1NG"
    elif now.hour < 18:
        time_of_day = "BU\u1ed4I CHI\u1ec0U"
    else:
        time_of_day = "BU\u1ed4I T\u1ed0I"
    time_text = f"{time_of_day} \u00b7 {now:%H:%M}"
    weather_text = f"{temperature:.0f}°C  ·  {WEATHER_LABELS.get(code, 'Thời tiết hiện tại')}"

    with Image.open(SOURCE) as source:
        source = source.convert("RGB")
        target_ratio = WIDTH / HEIGHT
        crop_height = round(source.width / target_ratio)
        top = max(0, source.height - crop_height - 700)  # Keep the sunset above the skyline and bridge.
        source = source.crop((0, top, source.width, top + crop_height))
        image = source.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS).convert("RGBA")

    # Darken gently so the white overlay text remains readable on the photograph.
    shade = Image.new("RGBA", image.size, (0, 0, 0, 38))
    image = Image.alpha_composite(image, shade)
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    pixels = overlay.load()
    for x in range(WIDTH):
        left_alpha = round(118 * max(0, 1 - x / 1150))
        for y in range(HEIGHT):
            bottom_alpha = round(92 * max(0, (y - 250) / (HEIGHT - 250)))
            pixels[x, y] = (5, 13, 27, min(165, max(left_alpha, bottom_alpha)))
    image = Image.alpha_composite(image, overlay)

    draw = ImageDraw.Draw(image)
    white = (255, 255, 255, 255)
    location_font = load_font(30, bold=True)
    time_font = load_font(64, bold=True)
    weather_font = load_font(27, bold=True)

    draw.text((92, 96), "ĐÀ NẴNG, VIỆT NAM", font=location_font, fill=white, stroke_width=1, stroke_fill=(0, 0, 0, 70))
    draw.text((88, 146), time_text, font=time_font, fill=white, stroke_width=1, stroke_fill=(0, 0, 0, 70))

    weather_box = draw.textbbox((0, 0), weather_text, font=weather_font)
    weather_width = weather_box[2] - weather_box[0]
    pill = (WIDTH - weather_width - 108, HEIGHT - 87, WIDTH - 56, HEIGHT - 35)
    draw.rounded_rectangle(pill, radius=24, fill=(8, 18, 34, 205), outline=(255, 255, 255, 105), width=1)
    draw.text((pill[0] + 25, pill[1] + 10), weather_text, font=weather_font, fill=white)

    # Keep the earlier soft rounded banner corners.
    mask = Image.new("L", image.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, WIDTH - 1, HEIGHT - 1), radius=34, fill=255)
    image.putalpha(mask)
    image.save(OUTPUT, optimize=True)
    print(f"Updated {OUTPUT.name}.")


if __name__ == "__main__":
    make_banner()
