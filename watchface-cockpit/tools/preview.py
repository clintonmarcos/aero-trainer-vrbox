"""Approximate offline renderer of watchface.xml (only the subset this face uses). Not the watch engine."""
import math, os, re, sys
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw, ImageFont, ImageSequence

RES = os.path.join(os.path.dirname(__file__), '..', 'app', 'res')
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

def evaluate(expr, data):
    s = re.sub(r'\[([A-Z_0-9.a-z]+)\]', lambda m: repr(data[m.group(1)]), expr)
    s = s.replace('&&', ' and ').replace('||', ' or ')
    t = re.match(r'^(.*)\?(.*):(.*)$', s)
    if t:
        s = f'({t[2]}) if ({t[1]}) else ({t[3]})'
    return eval(s, {'clamp': lambda v, a, b: max(a, min(b, v)), 'abs': abs, 'sin': math.sin, 'round': round})

def rgb(c, data):
    c = data[c[1:-1]] if c.startswith('[') else c
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) + (255,)

def attrs(el, data, ambient):
    a = dict(el.attrib)
    for t in el.findall('Transform'):
        a[t.get('target')] = evaluate(t.get('value'), data)
    if ambient:
        for v in el.findall('Variant'):
            a[v.get('target')] = v.get('value')
    return a

def place(canvas, layer, a, data):
    w, h = layer.size
    x, y = float(a.get('x', 0)), float(a.get('y', 0))
    px, py = float(a.get('pivotX', .5)) * w, float(a.get('pivotY', .5)) * h
    if 'tintColor' in a:
        k = rgb(a['tintColor'], data)
        layer = Image.merge('RGBA', [c.point(lambda v, k=k[i]: v * k // 255) for i, c in enumerate(layer.split()[:3])]
                            + [layer.getchannel('A')])
    alpha = float(a.get('alpha', 255)) / 255
    if alpha < 1:
        layer.putalpha(layer.getchannel('A').point(lambda v: int(v * alpha)))
    sx, sy = float(a.get('scaleX', 1)), float(a.get('scaleY', 1))
    ang = math.radians(float(a.get('angle', 0)))
    cos, sin = math.cos(ang), math.sin(ang)
    ox, oy = x + px, y + py
    # inverse affine: screen -> layer
    m = (cos / sx, sin / sx, px - (cos * ox + sin * oy) / sx, -sin / sy, cos / sy, py - (-sin * ox + cos * oy) / sy)
    canvas.alpha_composite(layer.transform(canvas.size, Image.AFFINE, m, Image.BICUBIC))

def load(name):
    for ext in ('.png', '.webp'):
        p = os.path.join(RES, 'drawable-nodpi', name + ext)
        if os.path.exists(p):
            return Image.open(p)

def render(el, canvas, data, ambient, boot):
    tag = el.tag
    if tag in ('Scene',):
        for c in el:
            render(c, canvas, data, ambient, boot)
        return
    if tag in ('Variant', 'Transform'):
        return
    if tag == 'Condition':
        name = el.find('Compare').get('expression')
        e = next(x for x in el.find('Expressions') if x.get('name') == name).text
        branch = el.find('Compare') if evaluate(e, data) else el.find('Default')
        for c in (branch if branch is not None else []):
            render(c, canvas, data, ambient, boot)
        return
    a = attrs(el, data, ambient)
    if float(a.get('alpha', 255)) <= 0:
        return
    w, h = int(float(a.get('width', 480))), int(float(a.get('height', 480)))
    if tag in ('Group', 'AnalogClock'):
        layer = Image.new('RGBA', (w, h))
        for c in el:
            render(c, layer, data, ambient, boot)
        place(canvas, layer, a, data)
    elif tag == 'PartImage':
        place(canvas, load(el.find('Image').get('resource')).convert('RGBA').resize((w, h)), a, data)
    elif tag == 'PartAnimatedImage':
        if boot is None or ambient:
            return
        im = load(el.find('AnimatedImage').get('resource'))
        im.seek(boot)
        place(canvas, im.convert('RGBA'), a, data)
    elif tag == 'PartText':
        t = el.find('Text'); f = t.find('Font'); tp = f.find('Template')
        if tp is None:
            s = f.text.strip()
        else:
            s = tp.text.strip() % tuple(evaluate(p.get('expression'), data) for p in tp.findall('Parameter'))
        layer = Image.new('RGBA', (w, h))
        ImageDraw.Draw(layer).text((w / 2, h / 2), s, font=ImageFont.truetype(FONT, int(f.get('size'))),
                                   fill=rgb(f.get('color'), data), anchor='mm')
        place(canvas, layer, a, data)
    elif tag == 'PartDraw':
        K = 3
        layer = Image.new('RGBA', (w * K, h * K)); d = ImageDraw.Draw(layer)
        for s in el:
            if s.tag == 'Arc':
                sa = attrs(s, data, ambient); st = s.find('Stroke')
                cx, cy = float(sa['centerX']), float(sa['centerY']); th = float(st.get('thickness'))
                r = float(sa['width']) / 2 + th / 2
                d.arc([(cx - r) * K, (cy - r) * K, (cx + r) * K, (cy + r) * K], float(sa['startAngle']) - 90,
                      float(sa['endAngle']) - 90, fill=rgb(st.get('color'), data), width=int(th * K))
            elif s.tag == 'Ellipse':
                d.ellipse([0, 0, w * K - 1, h * K - 1], fill=rgb(s.find('Fill').get('color'), data))
        place(canvas, layer.resize((w, h), Image.LANCZOS), a, data)
    elif tag in ('HourHand', 'MinuteHand', 'SecondHand'):
        sec = data['SECOND_MILLISECOND']
        mins = data['MINUTE'] + sec / 60
        a['angle'] = {'HourHand': (data['HOUR'] % 12 + mins / 60) * 30, 'MinuteHand': mins * 6, 'SecondHand': sec * 6}[tag]
        place(canvas, load(a['resource']).convert('RGBA'), a, data)
    else:
        raise ValueError(tag)

def frame(second=36.0, ambient=False, boot=None, battery=76, bpm=78, steps=6432, tilt=(12, 6), accent=None):
    root = ET.parse(os.path.join(RES, 'raw', 'watchface.xml')).getroot()
    data = {'SECOND_MILLISECOND': second % 60, 'SECOND': int(second) % 60, 'MILLISECOND': int(second * 1000) % 1000,
            'MINUTE': 9, 'HOUR': 10, 'BATTERY_PERCENT': battery, 'HEART_RATE': bpm, 'STEP_COUNT': steps,
            'STEP_PERCENT': min(100, steps // 100), 'ACCELEROMETER_ANGLE_X': tilt[0], 'ACCELEROMETER_ANGLE_Y': tilt[1],
            'DAY': 31, 'DAY_OF_WEEK_S': 'QUI', 'MONTH_S': 'DEZ',
            'CONFIGURATION.accent.0': accent or root.find('.//ColorOption').get('colors')}
    canvas = Image.new('RGBA', (480, 480), (0, 0, 0, 255))
    render(root.find('Scene'), canvas, data, ambient, boot)
    mask = Image.new('L', (1440, 1440)); ImageDraw.Draw(mask).ellipse([0, 0, 1439, 1439], fill=255)
    out = Image.new('RGBA', (480, 480)); out.paste(canvas, (0, 0), mask.resize((480, 480), Image.LANCZOS))
    return out

if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    frame(tilt=(0, 0)).save(os.path.join(RES, 'drawable-nodpi', 'preview.png'))
    sheet = Image.new('RGB', (1500, 520), (38, 40, 46))
    for i, f in enumerate((frame(), frame(ambient=True), frame(boot=10, battery=14, steps=10450, accent='#2FD6FF'))):
        sheet.paste(f, (15 + i * 495, 20), f)
    sheet.save(os.path.join(out, 'cockpit-preview.png'))
    # animation: wake-up sweep followed by live motion, 15 fps
    frames = []
    for n in range(90):
        t = n / 15
        boot = int(t / .045) if t < 1.6 else None
        f = frame(second=30 + t, boot=boot, tilt=(18 * math.sin(t * 1.6), 14 * math.sin(t * 1.1)))
        bg = Image.new('RGB', (480, 480), (38, 40, 46)); bg.paste(f, (0, 0), f); frames.append(bg)
    frames[0].save(os.path.join(out, 'cockpit-animacao.gif'), save_all=True, append_images=frames[1:], duration=67, loop=0)
