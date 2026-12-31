"""Generates the artwork, watchface.xml and resources of the Cockpit watch face."""
import math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.join(os.path.dirname(__file__), '..', 'app')
DRAW = os.path.join(ROOT, 'res', 'drawable-nodpi')
for d in ('drawable-nodpi', 'raw', 'xml', 'values'):
    os.makedirs(os.path.join(ROOT, 'res', d), exist_ok=True)

K = 3  # supersampling
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
WHITE, GREY = (235, 240, 245, 255), (130, 142, 155, 255)
C = (240, 240)
GAUGES = {'fuel': (118, 240), 'hr': (362, 240), 'steps': (240, 364)}

def canvas(w, h):
    img = Image.new('RGBA', (w * K, h * K), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)

def save(img, name):
    img.resize((img.width // K, img.height // K), Image.LANCZOS).save(os.path.join(DRAW, name + '.png'))

def polar(c, r, deg):  # 0 deg = up, clockwise
    a = math.radians(deg)
    return ((c[0] + r * math.sin(a)) * K, (c[1] - r * math.cos(a)) * K)

def text(d, xy, s, size, fill):
    d.text((xy[0], xy[1]), s, font=ImageFont.truetype(FONT, size * K), fill=fill, anchor='mm')

def box(c, r):
    return [(c[0] - r) * K, (c[1] - r) * K, (c[0] + r) * K, (c[1] + r) * K]

def dial(aod=False):
    img, d = canvas(480, 480)
    if not aod:
        d.ellipse(box(C, 240), fill=(10, 13, 18, 255))
        d.ellipse(box(C, 190), outline=(38, 46, 58, 255), width=2 * K)
    for i in range(60):
        big = i % 5 == 0
        if aod and not big:
            continue
        d.line([polar(C, 222 if big else 229, i * 6), polar(C, 238, i * 6)],
               fill=GREY if aod or not big else WHITE, width=(4 if big else 2) * K)
    for i in range(12):
        text(d, polar(C, 205, i * 30), '%02d' % (i * 5), 17 if aod else 19, GREY if aod else WHITE)
    if aod:
        return img
    for name, c in GAUGES.items():
        d.ellipse(box(c, 60), fill=(16, 21, 29, 255), outline=(92, 104, 118, 255), width=3 * K)
        for i in range(21):
            a = -135 + i * 13.5
            d.line([polar(c, 46 if i % 5 == 0 else 50, a), polar(c, 55, a)], fill=WHITE if i % 5 == 0 else GREY,
                   width=(3 if i % 5 == 0 else 1) * K)
    f, h = GAUGES['fuel'], GAUGES['hr']
    d.arc(box(f, 55), 135 - 90, 135 - 90 + 54, fill=(235, 60, 50, 255), width=5 * K)  # reserve 0-20 %
    d.arc(box(h, 55), 45 - 90, 135 - 90, fill=(235, 60, 50, 255), width=5 * K)
    text(d, polar(f, 31, -103), 'E', 13, (235, 90, 80, 255))
    text(d, polar(f, 31, 103), 'F', 13, WHITE)
    text(d, (f[0] * K, (f[1] - 24) * K), 'FUEL %', 11, GREY)
    text(d, (h[0] * K, (h[1] - 24) * K), 'BPM', 11, GREY)
    s = GAUGES['steps']
    text(d, (s[0] * K, (s[1] - 24) * K), 'PASSOS', 11, GREY)
    for c in GAUGES.values():  # value windows
        d.rounded_rectangle([(c[0] - 30) * K, (c[1] + 22) * K, (c[0] + 30) * K, (c[1] + 45) * K],
                            radius=5 * K, fill=(0, 0, 0, 255), outline=(70, 80, 94, 255), width=K)
    d.rounded_rectangle([160 * K, 92 * K, 320 * K, 126 * K], radius=7 * K, fill=(0, 0, 0, 255),
                        outline=(92, 104, 118, 255), width=2 * K)
    # hole for the artificial horizon
    d.ellipse(box(C, 62), fill=(0, 0, 0, 0))
    d.ellipse(box(C, 66), outline=(120, 132, 146, 255), width=4 * K)
    return img

save(dial(), 'dial')
save(dial(True), 'dial_aod')

# artificial horizon (moves with the wrist)
img, d = canvas(200, 200)
for y in range(100 * K):
    t = y / (100 * K)
    d.line([(0, y), (200 * K, y)], fill=(int(12 + 50 * t), int(70 + 100 * t), int(160 + 80 * t), 255))
    d.line([(0, y + 100 * K), (200 * K, y + 100 * K)], fill=(int(150 - 90 * t), int(92 - 58 * t), int(40 - 25 * t), 255))
d.line([(0, 100 * K), (200 * K, 100 * K)], fill=WHITE, width=3 * K)
for off, w in ((-36, 26), (-24, 16), (-12, 26), (12, 26), (24, 16), (36, 26)):
    d.line([((100 - w) * K, (100 + off) * K), ((100 + w) * K, (100 + off) * K)], fill=(255, 255, 255, 190), width=2 * K)
save(img, 'horizon')

# fixed aircraft symbol (tinted)
img, d = canvas(128, 128)
for pts in ([(20, 64), (46, 64), (55, 74)], [(108, 64), (82, 64), (73, 74)]):
    d.line([(x * K, y * K) for x, y in pts], fill=(255, 255, 255, 255), width=5 * K, joint='curve')
d.ellipse(box((64, 64), 4), fill=(255, 255, 255, 255))
d.polygon([polar((64, 64), 60, 0), polar((64, 64), 49, -6), polar((64, 64), 49, 6)], fill=(255, 255, 255, 255))
save(img, 'aircraft')

def wedge(size, span, peak):
    img, d = canvas(size, size)
    for i in range(int(span)):
        d.pieslice([0, 0, size * K - 1, size * K - 1], -90 - i - 1.5, -90 - i, fill=(255, 255, 255, int(peak * (1 - i / span) ** 2)))
    return img

img = wedge(124, 100, 150)
ImageDraw.Draw(img).line([polar((62, 62), 0, 0), polar((62, 62), 62, 0)], fill=(255, 255, 255, 220), width=2 * K)
save(img, 'radar')

# gauge needle
img, d = canvas(112, 112)
d.polygon([polar((56, 56), 48, 0), polar((56, 56), 5, -90), polar((56, 56), 14, 180), polar((56, 56), 5, 90)], fill=(255, 255, 255, 255))
d.ellipse(box((56, 56), 7), fill=(40, 46, 56, 255), outline=(255, 255, 255, 255), width=2 * K)
save(img, 'needle')

img, d = canvas(28, 26)
for cx in (8, 20):
    d.ellipse(box((cx, 8), 8), fill=(255, 64, 80, 255))
d.polygon([(0.6 * K, 11 * K), (27.4 * K, 11 * K), (14 * K, 25.5 * K)], fill=(255, 64, 80, 255))
save(img, 'heart')

# clock hands: 40 px wide, pivot at y = length
def hand(name, length, half, tail, fill, core):
    img, d = canvas(40, length + tail)
    def poly(h, top, bottom, col):
        d.polygon([(20 * K, top * K), ((20 + h) * K, (top + 2 * h) * K), ((20 + h) * K, bottom * K),
                   ((20 - h) * K, bottom * K), ((20 - h) * K, (top + 2 * h) * K)], fill=col)
    poly(half + 2, 0, length + tail, (0, 0, 0, 200))
    poly(half, 3, length + tail - 2, fill)
    poly(max(half - 4, 1), 14, length - 34, core)
    d.ellipse(box((20, length), half + 4), fill=fill)
    save(img, name)

hand('hand_hour', 122, 9, 22, WHITE, (60, 70, 84, 255))
hand('hand_minute', 188, 7, 26, WHITE, (60, 70, 84, 255))
hand('hand_hour_aod', 122, 6, 14, GREY, (0, 0, 0, 255))
hand('hand_minute_aod', 188, 5, 14, GREY, (0, 0, 0, 255))

img, d = canvas(40, 270)  # second hand, pivot at y = 220, tinted
d.line([(20 * K, 0), (20 * K, 270 * K)], fill=(255, 255, 255, 255), width=3 * K)
d.polygon([(20 * K, 2 * K), (27 * K, 26 * K), (13 * K, 26 * K)], fill=(255, 255, 255, 255))
d.ellipse(box((20, 252), 9), outline=(255, 255, 255, 255), width=4 * K)
d.ellipse(box((20, 220), 8), fill=(255, 255, 255, 255))
d.ellipse(box((20, 220), 3), fill=(0, 0, 0, 255))
save(img, 'hand_second')

# wake-up animation: radar sweep plus expanding ring, played once
frames = []
for n in range(36):
    t = n / 35
    fade = 1 if t < .7 else max(0, (1 - t) / .3)
    f = wedge(480, 130, 190).rotate(-t * 540, resample=Image.BILINEAR)
    d = ImageDraw.Draw(f)
    for delay in (0, .25):
        u = (t - delay) / .6
        if 0 < u < 1:
            d.ellipse(box(C, 30 + 205 * (1 - (1 - u) ** 2)), outline=(255, 255, 255, int(230 * (1 - u))), width=7 * K)
    f.putalpha(f.getchannel('A').point(lambda a: int(a * fade)))
    frames.append(f.resize((480, 480), Image.LANCZOS))
frames[0].save(os.path.join(DRAW, 'boot.webp'), save_all=True, append_images=frames[1:], duration=45, loop=1, quality=70)

# ---------------------------------------------------------------- watchface.xml
ACCENT = '[CONFIGURATION.accent.0]'
HIDE = '<Variant mode="AMBIENT" target="alpha" value="0"/>'

def image(res, x, y, w, h, extra='', inner=''):
    return f'<PartImage x="{x}" y="{y}" width="{w}" height="{h}" {extra}>{inner}<Image resource="{res}"/></PartImage>'

def tf(target, value):
    return f'<Transform target="{target}" value="{value}"/>'

def label(x, y, w, h, size, color, fmt, *params, inner=''):
    p = ''.join(f'<Parameter expression="{e}"/>' for e in params)
    body = f'<Template>{fmt}{p}</Template>' if params else fmt
    return (f'<PartText x="{x}" y="{y}" width="{w}" height="{h}">{inner}<Text align="CENTER">'
            f'<Font family="SYNC_TO_DEVICE" size="{size}" weight="BOLD" color="{color}">{body}</Font></Text></PartText>')

def needle(gauge, angle):
    x, y = GAUGES[gauge]
    return image('needle', x - 56, y - 56, 112, 112, f'pivotX="0.5" pivotY="0.5" tintColor="{ACCENT}"', tf('angle', angle))

def progress(gauge, percent):
    x, y = GAUGES[gauge]
    return (f'<PartDraw x="0" y="0" width="480" height="480"><Arc centerX="{x}" centerY="{y}" width="86" height="86" '
            f'startAngle="-135" endAngle="-134">{tf("endAngle", f"-134 + clamp({percent}, 0, 100) * 2.69")}'
            f'<Stroke color="{ACCENT}" thickness="5" cap="ROUND"/></Arc></PartDraw>')

def value(gauge, fmt, expr):
    x, y = GAUGES[gauge]
    return label(x - 30, y + 22, 60, 23, 17, '#FFFFFF', fmt, expr)

def when(name, expr, content):
    return (f'<Condition><Expressions><Expression name="{name}"><![CDATA[{expr}]]></Expression></Expressions>'
            f'<Compare expression="{name}">{content}</Compare></Condition>')

def group(name, content, extra=HIDE):
    return f'<Group name="{name}" x="0" y="0" width="480" height="480">{extra}{content}</Group>'

tilt = ('<Group name="tilt" x="140" y="140" width="200" height="200" pivotX="0.5" pivotY="0.5">'
        + tf('angle', '0 - clamp([ACCELEROMETER_ANGLE_X], -45, 45)')
        + image('horizon', 0, 0, 200, 200, inner=tf('y', 'clamp([ACCELEROMETER_ANGLE_Y], -40, 40) * 0.7'))
        + '</Group>')
radar = image('radar', 178, 178, 124, 124, f'pivotX="0.5" pivotY="0.5" alpha="170" tintColor="{ACCENT}"',
              tf('angle', '([SECOND_MILLISECOND] * 120) % 360'))
strobe = ''.join(
    f'<PartDraw x="{x}" y="{y}" width="14" height="14" alpha="0">{tf("alpha", expr)}'
    f'<Ellipse x="0" y="0" width="14" height="14"><Fill color="{col}"/></Ellipse></PartDraw>'
    for x, y, col, expr in (
        (148, 147, '#FF3B30', '[MILLISECOND] &lt; 180 ? 255 : 30'),
        (318, 147, '#34F06A', '[MILLISECOND] &gt; 500 &amp;&amp; [MILLISECOND] &lt; 680 ? 255 : 30')))
beat = '1 + 0.35 * abs(sin([SECOND_MILLISECOND] * 3.14159 * [HEART_RATE] / 60))'
heart = image('heart', 353, 248, 18, 17, 'pivotX="0.5" pivotY="0.5"', tf('scaleX', beat) + tf('scaleY', beat))
date = label(160, 97, 160, 25, 18, '#FFFFFF', '%s %s %s', '[DAY_OF_WEEK_S]', '[DAY]', '[MONTH_S]')
blink = tf('alpha', '[SECOND] % 2 == 0 ? 255 : 40')
warnings = (
    when('low', '[BATTERY_PERCENT] <= 20',
         group('low', label(150, 135, 180, 22, 16, '#FF3B30', 'LOW FUEL', inner=blink), ''))
    + when('goal', '[STEP_PERCENT] >= 100',
           group('goal', label(150, 153, 180, 22, 15, ACCENT, 'META OK', inner=blink), '')))

scene = (
    group('horizon', tilt + radar)
    + group('dial', image('dial', 0, 0, 480, 480))
    + group('dialAod', image('dial_aod', 0, 0, 480, 480), '<Variant mode="AMBIENT" target="alpha" value="200"/>')
      .replace('height="480">', 'height="480" alpha="0">', 1)
    + group('instruments',
            image('aircraft', 176, 176, 128, 128, f'tintColor="{ACCENT}"')
            + progress('fuel', '[BATTERY_PERCENT]') + progress('steps', '[STEP_PERCENT]')
            + needle('fuel', '-135 + [BATTERY_PERCENT] * 2.7')
            + needle('hr', '-135 + clamp([HEART_RATE] - 40, 0, 160) * 1.6875')
            + needle('steps', '-135 + clamp([STEP_PERCENT], 0, 100) * 2.7')
            + value('fuel', '%d', '[BATTERY_PERCENT]') + value('hr', '%d', 'round([HEART_RATE])')
            + value('steps', '%d', '[STEP_COUNT]') + heart + strobe + warnings)
    + label(140, 98, 200, 25, 18, '#8A96A4', '%s %s %s', '[DAY_OF_WEEK_S]', '[DAY]', '[MONTH_S]',
            inner='<Variant mode="AMBIENT" target="alpha" value="255"/>').replace('width="200" height="25">', 'width="200" height="25" alpha="0">', 1)
    + group('date', date)
)

def analog(name, hands, extra):
    return f'<AnalogClock name="{name}" x="0" y="0" width="480" height="480" {extra[0]}>{extra[1]}{hands}</AnalogClock>'

def h(tag, res, length, total, inner='', extra=''):
    return (f'<{tag} resource="{res}" x="220" y="{240 - length}" width="40" height="{total}" '
            f'pivotX="0.5" pivotY="{length / total:.4f}" {extra}>{inner}</{tag}>')

scene += analog('hands', h('HourHand', 'hand_hour', 122, 144) + h('MinuteHand', 'hand_minute', 188, 214)
                + h('SecondHand', 'hand_second', 220, 270, '<Sweep frequency="15"/>', f'tintColor="{ACCENT}"'), ('', HIDE))
scene += analog('handsAod', h('HourHand', 'hand_hour_aod', 122, 136) + h('MinuteHand', 'hand_minute_aod', 188, 202),
                ('alpha="0"', '<Variant mode="AMBIENT" target="alpha" value="255"/>'))
scene += group('boot', '<PartAnimatedImage x="0" y="0" width="480" height="480" tintColor="%s">'
               '<AnimationController play="ON_VISIBLE" beforePlaying="HIDE" afterPlaying="HIDE"/>'
               '<AnimatedImage resource="boot" format="WEBP"/></PartAnimatedImage>' % ACCENT)

colors = [('amber', '#FFB000'), ('green', '#35F08A'), ('cyan', '#2FD6FF'), ('magenta', '#FF4FD8')]
options = ''.join(f'<ColorOption id="{i}" displayName="color_{n}" colors="{c}"/>' for i, (n, c) in enumerate(colors))
xml = ('<?xml version="1.0" encoding="utf-8"?>\n<WatchFace width="480" height="480" clipShape="CIRCLE">\n'
       '<Metadata key="CLOCK_TYPE" value="ANALOG"/><Metadata key="PREVIEW_TIME" value="10:09:36"/>\n'
       f'<UserConfigurations><ColorConfiguration id="accent" displayName="color_label" defaultValue="0">{options}</ColorConfiguration></UserConfigurations>\n'
       f'<Scene backgroundColor="#000000">{scene}</Scene>\n</WatchFace>\n')
open(os.path.join(ROOT, 'res', 'raw', 'watchface.xml'), 'w').write(xml.replace('><', '>\n<'))

strings = {'app_name': 'Cockpit', 'color_label': 'Cor', 'color_amber': 'Âmbar', 'color_green': 'Verde',
           'color_cyan': 'Ciano', 'color_magenta': 'Magenta'}
open(os.path.join(ROOT, 'res', 'values', 'strings.xml'), 'w').write(
    '<resources>\n' + ''.join(f'  <string name="{k}">{v}</string>\n' for k, v in strings.items()) + '</resources>\n')
open(os.path.join(ROOT, 'res', 'xml', 'watch_face_info.xml'), 'w').write(
    '<WatchFaceInfo>\n  <Preview value="@drawable/preview"/>\n  <Editable value="true"/>\n</WatchFaceInfo>\n')
open(os.path.join(ROOT, 'AndroidManifest.xml'), 'w').write('''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="com.watchfaces.cockpit">
  <uses-feature android:name="android.hardware.type.watch"/>
  <application android:label="@string/app_name" android:icon="@drawable/preview" android:hasCode="false">
    <meta-data android:name="com.google.android.wearable.standalone" android:value="true"/>
    <property android:name="com.google.wear.watchface.format.version" android:value="2"/>
  </application>
</manifest>
''')
