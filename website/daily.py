"""The verse for each date, and the photo made from it.

Every date always gives the same verse, with nothing to run or store. Verses are
used once each in a shuffled order; then a new order begins. Adding or removing
verses in data/verses.json changes which verse falls on every date.
Text: Berean Standard Bible, dedicated to the public domain.
"""
import hashlib
import io
import json
from datetime import date
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from PIL import Image, ImageDraw, ImageFont, ImageOps

from .models import DailyVerse, PageImage, SiteSetting

FIRST_DAY = date(2026, 1, 1)
SIZES = {'square': (1080, 1080), 'story': (1080, 1920)}
STATIC = settings.BASE_DIR / 'static'
GREEN, LEAF, YELLOW, WHITE, GREY = '#004540', '#1b7a37', '#ffdf72', '#ffffff', '#4a5956'


def _digest(*parts):
    return hashlib.sha256('|'.join(map(str, parts)).encode()).hexdigest()


@lru_cache(maxsize=1)
def _halves():
    verses = json.loads((Path(__file__).parent / 'data' / 'verses.json').read_text(encoding='utf-8'))
    verses.sort(key=lambda v: _digest('half', v['ref']))
    middle = len(verses) // 2
    return verses[:middle], verses[middle:]


@lru_cache(maxsize=8)
def _round(number):
    # Each half is shuffled on its own, so a verse never returns within months.
    return [v for half in _halves() for v in sorted(half, key=lambda v: _digest(number, v['ref']))]


def verse_for(day):
    return verses_for([day])[0]


def verses_for(days):
    special = {item.date: item for item in DailyVerse.objects.filter(date__in=days)}
    return [_verse(day, special.get(day)) for day in days]


def _verse(day, chosen):
    if chosen:
        return {'ref': chosen.reference, 'text': chosen.text, 'version': ''}
    number, position = divmod((day - FIRST_DAY).days, sum(map(len, _halves())))
    return {**_round(number)[position], 'version': 'Berean Standard Bible'}


def _font(name, size):
    return ImageFont.truetype(str(STATIC / 'hpgt' / 'fonts' / f'{name}.ttf'), size)


def _wrap(text, font, width):
    lines, line = [], ''
    for word in text.split():
        trial = f'{line} {word}'.strip()
        if line and font.getlength(trial) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    return [*lines, line]


def _fit(text, width, height, largest):
    for size in range(largest, 25, -2):
        font = _font('Outfit-Bold', size)
        lines, step = _wrap(text, font, width), round(size * 1.24)
        if len(lines) * step <= height and all(font.getlength(line) <= width for line in lines):
            break
    return font, lines, step


def _background(size, template):
    width, height = size
    if template:
        photo = ImageOps.fit(ImageOps.exif_transpose(Image.open(template)).convert('RGB'), size)
        return Image.blend(photo, Image.new('RGB', size, WHITE), .7)
    canvas = Image.new('RGB', size, WHITE)
    sun = Image.open(STATIC / 'sei/assets/img/shapes/shape-17.webp').convert('RGBA')
    sun = sun.resize((560, round(560 * sun.height / sun.width)))
    sun.putalpha(sun.getchannel('A').point(lambda a: a * 45 // 100))
    canvas.paste(sun, (width - 330, -200), sun)
    canvas.paste(sun, (-300, height - 480), sun)
    return canvas


def template_for(size):
    item = PageImage.objects.filter(key=f'verse_{size}').first()
    return item.image.path if item and item.image and Path(item.image.path).is_file() else ''


def contacts():
    details = SiteSetting.objects.first()
    return tuple(filter(None, ['www.hpgt.org', details and details.email, details and details.phone]))


def _contact_bar(draw, width, height, top, line_y, items, story):
    if story:  # Apps cover the lowest part of a tall photo, so the strip floats above it.
        draw.rounded_rectangle((60, top, width - 60, 2 * line_y - top), 62, fill=GREEN)
    else:
        draw.rectangle((0, top, width, height), fill=GREEN)
        draw.rectangle((0, top, width, top + 8), fill=YELLOW)
    gap = 56
    for size in range(36 if story else 30, 15, -1):
        font = _font('DMSans-Medium', size)
        total = sum(font.getlength(item) for item in items) + gap * (len(items) - 1)
        if total <= width - (220 if story else 80):
            break
    x = (width - total) / 2
    for number, item in enumerate(items):
        if number:
            draw.ellipse((x - gap / 2 - 4, line_y - 4, x - gap / 2 + 4, line_y + 4), fill=YELLOW)
        draw.text((x, line_y), item, font=font, fill=WHITE, anchor='lm')
        x += font.getlength(item) + gap


@lru_cache(maxsize=24)
def draw_photo(day, size, ref, text, template, contact):
    width, height = SIZES[size]
    story = size == 'story'
    canvas = _background((width, height), template)
    draw = ImageDraw.Draw(canvas)
    middle = width // 2
    # Tall photos keep clear of the buttons that apps draw at the top and bottom.
    top, bar = (230, 1500) if story else (44, 978)
    _contact_bar(draw, width, height, bar, 1562 if story else 1033, contact, story)
    logo = Image.open(STATIC / 'hpgt/img/logo.png').convert('RGBA')
    logo.thumbnail((190, 190) if story else (140, 140))
    canvas.paste(logo, (middle - logo.width // 2, top), logo)
    y = top + logo.height + (60 if story else 26)
    draw.text((middle, y), 'VERSE OF THE DAY', font=_font('Outfit-Bold', 40 if story else 32), fill=LEAF, anchor='ma')
    y += 58 if story else 46
    draw.text((middle, y), f'{day:%A}, {day.day} {day:%B %Y}', font=_font('DMSans-Medium', 34 if story else 28), fill=GREY, anchor='ma')
    y += 90 if story else 62
    ref_y = bar - (130 if story else 84)
    quote = text if text.startswith(('“', '‘')) else f'“{text}”'
    font, lines, step = _fit(quote, 880, ref_y - 40 - y, 84 if story else 66)
    line_y = y + (ref_y - 40 - y - len(lines) * step) // 2
    for line in lines:
        draw.text((middle, line_y), line, font=font, fill=GREEN, anchor='ma')
        line_y += step
    draw.rounded_rectangle((middle - 45, ref_y - 22, middle + 45, ref_y - 17), 3, fill=YELLOW)
    draw.text((middle, ref_y), ref, font=_font('Outfit-Bold', 50 if story else 42), fill=LEAF, anchor='ma')
    data = io.BytesIO()
    canvas.save(data, 'JPEG', quality=92)
    return data.getvalue()
