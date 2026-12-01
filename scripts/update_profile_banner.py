from datetime import datetime, timedelta, timezone
import json
import math
import re
from pathlib import Path
from urllib.request import Request, urlopen

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "pexels-quang-nguyen-vinh-222549-2131949.jpg"
OUTPUT = ROOT / "profile-banner.png"
WIDTH, HEIGHT = 1600, 480
TIMEZONE = timezone(timedelta(hours=7))
LATITUDE, LONGITUDE = 16.0544, 108.2022


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def get_weather() -> tuple[float, int, bool]:
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={LATITUDE}&longitude={LONGITUDE}"
        "&current=temperature_2m,weather_code,is_day&timezone=Asia%2FBangkok"
    )
    request = Request(url, headers={"User-Agent": "trieuunv-profile-banner/1.0"})
    with urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))
    current = data["current"]
    return (
        float(current["temperature_2m"]),
        int(current["weather_code"]),
        bool(current["is_day"]),
    )


def draw_sun(draw: ImageDraw.ImageDraw, cx: int, cy: int, radius: int, color: tuple, width: int = 5) -> None:
    inner, outer = radius + 7, radius + 15
    for degree in range(0, 360, 45):
        angle = math.radians(degree)
        start = (round(cx + math.cos(angle) * inner), round(cy + math.sin(angle) * inner))
        end = (round(cx + math.cos(angle) * outer), round(cy + math.sin(angle) * outer))
        draw.line((start, end), fill=color, width=width)
    draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=color)


def draw_moon(draw: ImageDraw.ImageDraw, cx: int, cy: int, radius: int, color: tuple, cutout: tuple) -> None:
    draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=color)
    offset = round(radius * 0.5)
    draw.ellipse((cx - radius + offset, cy - radius - 2, cx + radius + offset, cy + radius - 2), fill=cutout)


def draw_cloud(draw: ImageDraw.ImageDraw, x: int, y: int, color: tuple) -> None:
    draw.ellipse((x + 8, y + 20, x + 32, y + 44), fill=color)
    draw.ellipse((x + 22, y + 8, x + 52, y + 44), fill=color)
    draw.ellipse((x + 42, y + 20, x + 66, y + 44), fill=color)
    draw.rounded_rectangle((x + 8, y + 26, x + 66, y + 46), radius=10, fill=color)


def draw_weather_icon(draw: ImageDraw.ImageDraw, x: int, y: int, code: int) -> None:
    pale = (235, 245, 255, 255)
    sun = (255, 207, 76, 255)
    rain_codes = {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82}
    snow_codes = {71, 73, 75, 77, 85, 86}
    storm_codes = {95, 96, 99}

    if code in {0, 1}:
        draw_sun(draw, x + 36, y + 29, 14, sun, width=4)
    elif code == 2:
        draw_sun(draw, x + 27, y + 21, 12, sun, width=4)
        draw_cloud(draw, x, y + 10, pale)
    elif code in rain_codes or code in snow_codes or code in storm_codes:
        draw_cloud(draw, x, y, pale)
        if code in storm_codes:
            draw.polygon([(x + 39, y + 42), (x + 28, y + 61), (x + 39, y + 59), (x + 33, y + 73), (x + 51, y + 51), (x + 40, y + 53)], fill=sun)
        elif code in snow_codes:
            for sx in (x + 23, x + 40, x + 56):
                draw.ellipse((sx - 3, y + 52, sx + 3, y + 58), fill=(190, 225, 255, 255))
        else:
            for sx in (x + 22, x + 39, x + 56):
                draw.line((sx, y + 51, sx - 5, y + 62), fill=(107, 190, 255, 255), width=4)
    elif code in {45, 48}:
        for yy in (y + 20, y + 34, y + 48):
            draw.line((x + 8, yy, x + 64, yy), fill=pale, width=4)
    else:
        draw_cloud(draw, x, y, pale)


def make_banner() -> None:
    temperature, code, is_day = get_weather()
    with Image.open(SOURCE) as source:
        source = source.convert("RGB")
        target_ratio = WIDTH / HEIGHT
        crop_height = round(source.width / target_ratio)
        # Shift upward from the bottom crop to keep sunset above the skyline and bridge.
        top = max(0, source.height - crop_height - 700)
        source = source.crop((0, top, source.width, top + crop_height))
        image = source.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS).convert("RGBA")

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

    # Only the city name appears on the left.
    draw.text((92, 96), "Da Nang", font=load_font(64, bold=True), fill=white, stroke_width=1, stroke_fill=(0, 0, 0, 70))

    # Sun or moon in the top-right corner, with no clock or day-part text.
    day_night_box = (WIDTH - 132, 44, WIDTH - 32, 144)
    draw.rounded_rectangle(day_night_box, radius=30, fill=(8, 18, 34, 170), outline=(255, 255, 255, 105), width=1)
    center_x, center_y = WIDTH - 82, 94
    if is_day:
        draw_sun(draw, center_x, center_y, 19, (255, 211, 92, 255), width=5)
    else:
        draw_moon(draw, center_x, center_y, 25, (236, 241, 255, 255), (8, 18, 34, 255))

    # Weather area contains only its icon and the current temperature.
    temp_text = f"{temperature:.0f}\u00b0C"
    font = load_font(32, bold=True)
    text_box = draw.textbbox((0, 0), temp_text, font=font)
    text_width = text_box[2] - text_box[0]
    pill_width, pill_height = text_width + 142, 82
    pill_x, pill_y = WIDTH - pill_width - 56, HEIGHT - pill_height - 35
    draw.rounded_rectangle(
        (pill_x, pill_y, pill_x + pill_width, pill_y + pill_height),
        radius=26,
        fill=(8, 18, 34, 205),
        outline=(255, 255, 255, 105),
        width=1,
    )
    draw_weather_icon(draw, pill_x + 17, pill_y + 4, code)
    draw.text((pill_x + 88, pill_y + 20), temp_text, font=font, fill=white)

    mask = Image.new("L", image.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, WIDTH - 1, HEIGHT - 1), radius=34, fill=255)
    image.putalpha(mask)
    image.save(OUTPUT, optimize=True)

    # Version the image URL so GitHub refreshes its cached copy after each hourly update.
    readme_path = ROOT / "README.md"
    readme = readme_path.read_text(encoding="utf-8")
    version = datetime.now(TIMEZONE).strftime("%Y%m%d%H")
    readme = re.sub(
        r'<img src="profile-banner.png(?:\?v=[^"]*)?"',
        f'<img src="profile-banner.png?v={version}"',
        readme,
        count=1,
    )
    readme_path.write_text(readme, encoding="utf-8", newline="\n")
    print(f"Updated {OUTPUT.name} and its cache key.")


if __name__ == "__main__":
    make_banner()
