"""The scene library. Each scene is a function draw(ctx) -> SVG string for a 1080x1920 frame (world coordinates;
the engine applies the camera around it).

ctx gives a scene what it needs:
  ctx.t            seconds since this shot started (keeps running across beats that stay on the same shot)
  ctx.p(k, d)      a scene parameter from the plan ("set": {...}), tweened between beats, d = default
  ctx.cast(slot, x, y, s=1, fc=1)   draws whoever the beat put in that slot (or '' if nobody)
  ctx.head(who, x, y, s=1, fc=1)    draws only that person's head (small faces in car windows)
  ctx.label(x, y, text, size=40, color='#7fd6e6', font='mono'|'bold', anchor='mm')   text drawn later in code
  ctx.defs(str)    add a <defs> entry once (gradients)

Add a scene: write def my_scene(ctx): ... and register it in SCENES. Keep the look: flat fills, one soft shade,
INK outlines 4-6 px, warm cream interiors, navy night, teal water, no gradients on characters.
"""
import math
from svg import (INK, f, shade, mix, capsule, tapered_d, rrect, circle, ellipse, line, path, poly, lin_grad, rad_grad,
                 wave_d, wave_line_d, rnd)

W, H = 1080, 1920


# --------------------------------------------------------------------------------------------- shared pieces
def rain(ctx, x0=-100, x1=1180, y0=-50, y1=1900, n=70, alpha=0.35, seed=1):
    t = ctx.t
    o = []
    for i in range(n):
        x = x0 + rnd(seed + i) * (x1 - x0)
        sp = 1600 + rnd(seed + i * 3) * 900
        y = y0 + ((rnd(seed + i * 7) * (y1 - y0) + t * sp) % (y1 - y0))
        L = 38 + rnd(i + 9) * 30
        o.append(line((x, y), (x - L * 0.18, y + L), 3, '#cfe3ff', extra=f'opacity="{alpha * (0.5 + rnd(i) * 0.5):.2f}"'))
    return ''.join(o)


def night_sky(ctx, top=0, bottom=1100, moon=(820, 300)):
    ctx.defs(lin_grad('sky', [(0, '#0a1330'), (0.65, '#1b2c56'), (1, '#2c3f6e')]))
    ctx.defs(rad_grad('moonglow', [(0, '#fff6d8', 0.55), (1, '#fff6d8', 0)]))
    o = [f'<rect x="-300" y="{top}" width="{W + 600}" height="{bottom - top}" fill="url(#sky)"/>']
    for i in range(40):
        sx, sy = rnd(i * 5 + 2) * W, top + rnd(i * 11 + 3) * (bottom - top) * 0.6
        o.append(circle(sx, sy, 1.5 + rnd(i) * 1.5, '#dfe8ff', 0, extra=f'opacity="{0.3 + rnd(i * 2) * 0.5:.2f}"'))
    if moon:
        o.append(circle(moon[0], moon[1], 160, 'url(#moonglow)', 0))
        o.append(circle(moon[0], moon[1], 52, '#f4ecd0', 0))
    # soft clouds
    for i, (cx, cy, s) in enumerate([(160, 380, 1.0), (620, 250, 1.3), (980, 470, 0.9)]):
        c = '#26375f'
        o.append(f'<g opacity="0.85">' + ellipse(cx, cy, 170 * s, 46 * s, c, 0) + ellipse(cx - 70 * s, cy - 28 * s, 90 * s, 50 * s, c, 0)
                 + ellipse(cx + 60 * s, cy - 36 * s, 100 * s, 58 * s, c, 0) + '</g>')
    return ''.join(o)


def underwater(ctx, wl, bottom=2200, x0=-300, x1=1380, tint=0.0):
    """Water from the surface wl down: surface band, depth gradient, soft light rays, bubbles."""
    ctx.defs(lin_grad('deep', [(0, '#1f5c70'), (0.35, '#123d4f'), (1, '#06161f')]))
    t = ctx.t
    o = [f'<path d="{wave_d(x0, x1, wl, 7, 260, t * 2.2, bottom)}" fill="url(#deep)"/>']
    for i in range(5):
        x = 80 + i * 230 + math.sin(t * 0.5 + i) * 30
        o.append(poly([(x - 20, wl + 5), (x + 40, wl + 5), (x + 160, wl + 900), (x + 40, wl + 900)], '#7fd6e6', 0,
                      extra='opacity="0.05"'))
    for i in range(26):
        bx = x0 + 300 + rnd(i * 13 + 1) * (W)
        sp = 60 + rnd(i * 3) * 90
        depth = 900
        by = wl + depth - ((t * sp + rnd(i * 5) * depth) % depth)
        r = 3 + rnd(i * 7) * 7
        o.append(circle(bx + math.sin(t * 3 + i) * 6, by, r, 'none', 2, '#a9e6f2', extra='opacity="0.55"'))
    o.append(f'<path d="{wave_line_d(x0, x1, wl, 7, 260, t * 2.2)}" fill="none" stroke="#bfeef5" stroke-width="5" opacity="0.8"/>')
    return ''.join(o)


def car_side(x, y, s=1.0, rot=0.0, color='#c8473a', glass='#1c2a44', lights=True, heads=None, window_open=0.0,
             ctx=None, wheel_t=0.0, uid='car', submerged=None):
    """A side-view sedan facing right. (x, y) = ground point under the middle of the car."""
    ow = 5.5 * s
    body_d = shade(color, -0.25)
    k = s
    def P(px, py):
        return (px * k, py * k)
    o = []
    # headlight beam
    if lights:
        o.append(poly([P(372, -112), P(760, -190), P(760, -10)], '#fff3b0', 0, extra='opacity="0.18"'))
    # cabin (greenhouse) + body
    cabin = [P(-300, -150), P(-196, -250), P(-170, -262), P(96, -262), P(128, -250), P(262, -152)]
    o.append(poly(cabin, color, ow))
    body = (f'M{f(-388 * k)},{f(-70 * k)} C{f(-392 * k)},{f(-130 * k)} {f(-370 * k)},{f(-150 * k)} {f(-300 * k)},{f(-156 * k)} '
            f'L{f(262 * k)},{f(-156 * k)} C{f(340 * k)},{f(-150 * k)} {f(386 * k)},{f(-132 * k)} {f(392 * k)},{f(-92 * k)} '
            f'L{f(396 * k)},{f(-60 * k)} C{f(396 * k)},{f(-44 * k)} {f(380 * k)},{f(-36 * k)} {f(360 * k)},{f(-36 * k)} '
            f'L{f(-370 * k)},{f(-36 * k)} C{f(-384 * k)},{f(-36 * k)} {f(-388 * k)},{f(-50 * k)} {f(-388 * k)},{f(-70 * k)} Z')
    o.append(path(body, color, ow))
    # lower shade
    o.append(path(f'M{f(-386 * k)},{f(-70 * k)} L{f(394 * k)},{f(-70 * k)} L{f(396 * k)},{f(-60 * k)} C{f(396 * k)},{f(-44 * k)} {f(380 * k)},{f(-36 * k)} {f(360 * k)},{f(-36 * k)} '
                  f'L{f(-370 * k)},{f(-36 * k)} C{f(-384 * k)},{f(-36 * k)} {f(-388 * k)},{f(-50 * k)} {f(-386 * k)},{f(-70 * k)} Z', body_d, 0))
    # windows
    rear_w = [P(-272, -158), P(-186, -240), P(-40, -240), P(-40, -158)]
    front_top = -240 + 82 * window_open
    front_w = [P(-14, -158), P(-14, -240), P(110, -240), P(236, -158)]
    for pts in (rear_w, front_w):
        o.append(poly(pts, '#0e1626', ow * 0.8))
    if heads and ctx:
        cid = f'win_{uid}'
        ctx.defs(f'<clipPath id="{cid}">' + poly(rear_w, '#000', 0) + poly(front_w, '#000', 0) + '</clipPath>')
        hh = ''
        for who, hx, hy, hs in heads:
            hh += ctx.head(who, hx * k, hy * k, hs * k, 1)
        o.append(f'<g clip-path="url(#{cid})">{hh}</g>')
    # glass with a highlight (front glass slides down when window_open > 0)
    o.append(poly(rear_w, glass, 0, extra='opacity="0.55"'))
    o.append(poly([P(-250, -170), P(-200, -222), P(-170, -222), P(-222, -170)], '#9fc2e8', 0, extra='opacity="0.25"'))
    gtop = -240 + 82 * window_open
    if window_open < 0.98:
        fg = [P(-14, -158), P(-14, gtop), P(110 + 126 * (window_open) * 0.0, gtop), P(236, -158)]
        # clip glass to the window frame
        cid2 = f'fw_{uid}'
        ctx and ctx.defs(f'<clipPath id="{cid2}">' + poly(front_w, '#000', 0) + '</clipPath>')
        o.append(f'<g clip-path="url(#{cid2})">' + f'<rect x="{f(-14 * k)}" y="{f(gtop * k)}" width="{f(260 * k)}" height="{f(90 * k)}" fill="{glass}" opacity="0.55"/>'
                 + line(P(-14, gtop), P(240, gtop), ow * 0.6, '#9fc2e8') + '</g>')
    for pts in (rear_w, front_w):
        o.append(poly(pts, 'none', ow * 0.8))
    # pillars, door lines, handles, mirror
    o.append(line(P(-27, -158), P(-27, -40), ow * 0.6))
    o.append(line(P(250, -150), P(250, -48), ow * 0.6))
    o.append(line(P(-290, -150), P(-290, -48), ow * 0.6))
    o.append(rrect(*P(-110, -132), 48 * k, 12 * k, 6 * k, shade(color, -0.4), ow * 0.5))
    o.append(rrect(*P(150, -132), 48 * k, 12 * k, 6 * k, shade(color, -0.4), ow * 0.5))
    o.append(path(f'M{f(236 * k)},{f(-160 * k)} L{f(270 * k)},{f(-182 * k)} L{f(290 * k)},{f(-170 * k)} L{f(262 * k)},{f(-152 * k)} Z', shade(color, -0.15), ow * 0.6))
    # lights
    o.append(ellipse(380 * k, -108 * k, 14 * k, 18 * k, '#fff1a8' if lights else '#d9d3b8', ow * 0.6))
    o.append(rrect(-394 * k, -128 * k, 16 * k, 34 * k, 6 * k, '#e2453a', ow * 0.6))
    # wheels
    for wx in (-235, 240):
        cx, cy = wx * k, -48 * k
        o.append(circle(cx, cy - 2 * k, 70 * k, '#15161a', 0))  # arch shadow
        o.append(circle(cx, cy, 56 * k, '#26272c', ow))
        o.append(circle(cx, cy, 30 * k, '#a9adb5', ow * 0.7))
        a = wheel_t * 9
        for j in range(5):
            aa = a + j * 2 * math.pi / 5
            o.append(line((cx, cy), (cx + math.cos(aa) * 26 * k, cy + math.sin(aa) * 26 * k), 5 * k, '#6d727b'))
        o.append(circle(cx, cy, 8 * k, '#4a4d55', 0))
    return f'<g transform="translate({f(x)},{f(y)}) rotate({f(rot)})">{"".join(o)}</g>'


# --------------------------------------------------------------------------------------------- car interior
def car_interior(ctx):
    """Inside the car, side cutaway from the passenger side: the car faces right, the driver's door is the back
    wall. Slots: 'driver' (front seat), 'rear' (back seat, on a booster). Params: water (inside, 0 floor .. 1 roof),
    outside (water level outside, 0 = below the car .. 1 = over the roof), tilt (deg, + = nose down), window (driver
    window open 0..1), pour (water pouring in through the open window 0..1), rain (0/1), dark (0..1 night tint),
    sway (floating rock, 0..1)."""
    t = ctx.t
    water = ctx.p('water', 0.0)
    outside = ctx.p('outside', 0.0)
    tilt = ctx.p('tilt', 0.0) + ctx.p('sway', 0.0) * math.sin(t * 1.4) * 2.2
    win = ctx.p('window', 0.0)
    pour = ctx.p('pour', 0.0)
    cx, cy = 540, 860
    # ----- the world outside (not rotated)
    out_y = 1330 - outside * 1150
    o = [night_sky(ctx, -400, 2300, moon=(900, 160))]
    if outside > 0.001:
        o.append(underwater(ctx, out_y, 2400))
    if outside <= 0.001:
        # still on the road: asphalt under the car, street lights sliding past the windows while driving
        drive = ctx.p('driving', 1)
        o.append('<rect x="-300" y="1360" width="1680" height="1000" fill="#2b2d33"/>')
        for i in range(6):
            x = ((i * 420 - t * 1100 * drive) % 2520) - 600
            o.append(f'<rect x="{f(x)}" y="1500" width="200" height="16" fill="#e7dfb8" opacity="0.8"/>')
        ctx.defs(rad_grad('slamp', [(0, '#ffe2a0', 0.9), (1, '#ffe2a0', 0)]))
        for i in range(3):
            x = ((i * 760 - t * 700 * drive) % 2280) - 500
            o.append(f'<rect x="{f(x)}" y="300" width="14" height="900" fill="#3a3f4a"/>')
            o.append(circle(x - 40, 320, 150, 'url(#slamp)', 0))
    if ctx.p('rain', 1) > 0.5:
        o.append(rain(ctx, n=60, alpha=0.3))
    # ----- the car (rotated by tilt)
    wall, trim, panel, seat, seat_d = '#d8d0bf', '#a99f8c', '#c9c0ad', '#37465f', '#2a3549'
    win_front = [(590, 440), (900, 440), (1010, 640), (1010, 700), (590, 700)]
    win_rear = [(150, 470), (210, 440), (540, 440), (540, 700), (150, 700)]
    shell = 'M-200,250 L1280,250 L1280,1260 L-200,1260 Z'
    holes = ''.join('M' + ' L'.join(f'{x},{y}' for x, y in w) + ' Z' for w in (win_front, win_rear))
    car = []
    # roof skin + body edge
    car.append(rrect(-220, 205, 1520, 80, 30, '#b23d33', 5))
    car.append(path(shell + ' ' + holes, wall, 5, extra='fill-rule="evenodd"'))
    # headliner
    car.append(f'<rect x="-200" y="250" width="1480" height="120" fill="#e6dfd0"/>')
    car.append(line((-200, 370), (1280, 370), 4, trim))
    car.append(rrect(470, 290, 140, 34, 14, '#f6efd8', 4))  # dome light
    # window frames
    for w in (win_front, win_rear):
        car.append(poly(w, 'none', 12, '#8f8677'))
        car.append(poly(w, 'none', 5))
    # driver window glass (slides down into the door)
    gl_top = 440 + (700 - 440) * win
    if win < 0.99:
        cid = 'wf_clip'
        ctx.defs(f'<clipPath id="{cid}">' + poly(win_front, '#000', 0) + '</clipPath>')
        car.append(f'<g clip-path="url(#{cid})"><rect x="580" y="{f(gl_top)}" width="440" height="270" fill="#9fc2e8" opacity="0.22"/>'
                   + line((580, gl_top), (1020, gl_top), 5, '#e8f4ff') + '</g>')
    # B pillar, windshield edge
    car.append(rrect(540, 430, 50, 290, 10, trim, 5))
    car.append(poly([(1010, 640), (1080, 520), (1300, 520), (1300, 760), (1010, 760)], '#b9b09d', 5))
    # door panels
    car.append(rrect(600, 730, 420, 300, 26, panel, 5))
    car.append(rrect(160, 730, 380, 300, 26, panel, 5))
    for x0 in (600, 160):
        car.append(rrect(x0 + 30, 800, 300, 40, 16, trim, 5))  # armrest
        car.append(circle(x0 + 90, 940, 38, '#9d9380', 5))      # speaker
        car.append(circle(x0 + 90, 940, 24, '#8a8070', 0))
        car.append(rrect(x0 + 250, 760, 70, 22, 10, '#8a8070', 4))  # handle
    # window switch on the driver door
    car.append(rrect(820, 790, 90, 22, 8, '#3a3a40', 4))
    car.append(rrect(838 + 10 * win, 784, 26, 14, 5, '#5c5f68', 3))
    # dashboard + wheel
    car.append(path('M1000,700 C1060,680 1140,690 1300,690 L1300,1000 L1060,1000 C1030,900 1000,820 1000,700 Z', '#3c3f47', 5))
    car.append(rrect(1020, 720, 120, 50, 12, '#2a2c32', 4))
    car.append(line((1080, 900), (968, 850), 30, INK))
    car.append(line((1080, 900), (968, 850), 18, '#4a4d55'))
    car.append(f'<ellipse cx="968" cy="850" rx="26" ry="100" fill="none" stroke="{INK}" stroke-width="30" transform="rotate(-18 968 850)"/>')
    car.append(f'<ellipse cx="968" cy="850" rx="26" ry="100" fill="none" stroke="#3b3e46" stroke-width="17" transform="rotate(-18 968 850)"/>')
    # floor
    car.append(f'<rect x="-200" y="1100" width="1480" height="160" fill="#3a3940"/>')
    car.append(line((-200, 1100), (1280, 1100), 5))
    car.append(rrect(-220, 1240, 1520, 56, 10, '#6c6f78', 5))
    for i in range(14):
        car.append(circle(-160 + i * 100, 1268, 6, '#4a4d55', 0))
    # wheels peeking under the sill
    for wx in (250, 930):
        car.append(circle(wx, 1330, 92, '#26272c', 5))
        car.append(circle(wx, 1330, 46, '#a9adb5', 4))
    # seats (facing right): back leans left
    def seat_unit(x, back_h=440, base_w=250):
        s_ = []
        s_.append(f'<path d="{tapered_d((x - 14, 1060), (x - 56, 1060 - back_h + 60), 60, 52)}" fill="{seat}" stroke="{INK}" stroke-width="5"/>')
        s_.append(f'<path d="{tapered_d((x - 40, 1040), (x - 72, 1060 - back_h + 70), 26, 22)}" fill="{seat_d}" opacity="0.55"/>')
        s_.append(rrect(x - 108, 1060 - back_h - 30, 92, 70, 26, seat, 5))  # headrest
        s_.append(rrect(x - 50, 1024, base_w, 64, 28, seat, 5))
        s_.append(rrect(x - 30, 1088, 30, 20, 4, '#2a2c32', 4))
        return ''.join(s_)
    car.append(seat_unit(700))
    car.append(seat_unit(250, 420, 330))
    car.append(rrect(270, 980, 150, 54, 16, '#d0703a', 5))  # booster seat
    # water pouring in over the open window's sill (behind the people)
    if pour > 0.01:
        top = 700
        wob = [math.sin(t * 9 + i) * 10 for i in range(4)]
        car.append(f'<g opacity="{0.9 * min(1, pour * 2):.2f}">'
                   + path(f'M630,{top} L1000,{top} C{990 + wob[0]},{top + 140} {970 + wob[1]},{top + 300} 950,1100 '
                          f'L680,1100 C{660 + wob[2]},{top + 300} {640 + wob[3]},{top + 140} 630,{top} Z', '#3f9fb8', 5, extra='opacity="0.85"')
                   + ''.join(line((660 + i * 38 + math.sin(t * 14 + i) * 5, top + 20 + (i % 3) * 30), (690 + i * 32, 1080), 5, '#d6f6fb', extra='opacity="0.55"') for i in range(8))
                   + ellipse(815, 1095, 190, 26, '#d6f6fb', 0, extra='opacity="0.6"') + '</g>')
    # people
    car.append(ctx.cast('rear', 335, 990, 1.0, 1))
    car.append(ctx.cast('driver', 760, 1035, 1.0, 1))
    # seat belts over the people
    car.append(ctx.p('belt_front', 1) > 0.5 and line((690, 820), (820, 1010), 12, '#2b2d33') or '')
    car.append(ctx.p('belt_rear', 1) > 0.5 and line((290, 880), (380, 990), 10, '#2b2d33') or '')
    body = ''.join(car)
    o.append(f'<g transform="rotate({f(tilt)},{cx},{cy})">{body}</g>')
    # ----- water inside (level stays flat while the car tilts), clipped to the cabin
    if water > 0.001:
        in_y = 1260 - water * 1000
        ctx.defs(f'<clipPath id="cabin"><rect x="-200" y="250" width="1480" height="1010" transform="rotate({f(tilt)},{cx},{cy})"/></clipPath>')
        o.append(f'<g clip-path="url(#cabin)">'
                 f'<path d="{wave_d(-300, 1400, in_y, 9, 210, t * 3.1, 1400)}" fill="#2a8098" opacity="0.62"/>'
                 f'<path d="{wave_line_d(-300, 1400, in_y, 9, 210, t * 3.1)}" fill="none" stroke="#c9f2f8" stroke-width="6" opacity="0.9"/>'
                 + ''.join(circle(80 + rnd(i * 3) * 920, in_y + 40 + ((t * 70 + rnd(i) * 300) % 300), 4 + rnd(i * 2) * 5, 'none', 2, '#c9f2f8', extra='opacity="0.6"') for i in range(14))
                 + '</g>')
    return ''.join(o)


# --------------------------------------------------------------------------------------------- road at night
def road_night(ctx):
    """A road on a canal bank at night, the car drives right. Params: car_x (car position), fall (0..1: off the edge
    and into the water), truck (0..1 headlights coming at her), splash (0..1 burst), rain, swerve (0..1 wobble)."""
    t = ctx.t
    o = [night_sky(ctx, -300, 1300, moon=(860, 260))]
    # far city
    for i in range(16):
        bx = -40 + i * 75
        bh = 80 + rnd(i * 4) * 190
        o.append(f'<rect x="{bx}" y="{1000 - bh}" width="70" height="{bh}" fill="#18223f"/>')
        for j in range(int(bh / 30)):
            if rnd(i * 31 + j) > 0.55:
                o.append(f'<rect x="{bx + 12 + (j % 2) * 26}" y="{1000 - bh + 14 + j * 28}" width="14" height="10" fill="#f6d77a" opacity="0.7"/>')
    # canal water on the right / bottom
    wl = 1120
    o.append(underwater(ctx, wl, 2300))
    # embankment + road
    o.append(path('M-200,1010 L640,1010 C700,1010 740,1040 770,1090 L840,1230 L-200,1230 Z', '#24402f', 5))
    o.append(path('M770,1090 L840,1230 L880,1230 L800,1080 Z', '#1b3324', 0))
    o.append(f'<rect x="-200" y="962" width="860" height="52" fill="#4c525d" stroke="{INK}" stroke-width="5"/>')
    for i in range(8):
        o.append(f'<rect x="{-150 + i * 110 - (t * 0 % 110)}" y="984" width="56" height="8" fill="#e7dfb8" opacity="0.8"/>')
    # guardrail ends before the edge (broken when the car goes through)
    broke = ctx.p('fall', 0) > 0.05
    for i in range(7):
        px = -120 + i * 110
        o.append(rrect(px, 900, 14, 64, 3, '#8b9099', 4))
    rail_end = 560 if not broke else 470
    o.append(rrect(-160, 910, rail_end + 160, 22, 6, '#aab0b9', 4))
    if broke:
        k = min(1, ctx.p('fall', 0) * 3)
        o.append(f'<g transform="translate({480 + 160 * k},{915 + 120 * k * k}) rotate({35 * k})">' + rrect(0, 0, 120, 22, 6, '#aab0b9', 4) + '</g>')
    # the car
    fall = ctx.p('fall', 0.0)
    cx = ctx.p('car_x', 200)
    sw = ctx.p('swerve', 0) * math.sin(t * 14) * 3
    if fall <= 0.001:
        car = car_side(cx, 962 + 3, 0.62, sw, heads=None, ctx=ctx, wheel_t=t * 1.5, uid='rc')
    else:
        # arc from the edge to the water, nose down
        k = min(1, fall)
        x = 700 + 230 * k
        y = 965 + 200 * k * k
        rot = 38 * k
        car = car_side(x, y, 0.62, rot, ctx=ctx, wheel_t=t, uid='rc')
    o.append(car)
    # the truck: two headlights and glare from the right
    tr = ctx.p('truck', 0)
    if tr > 0.01:
        ctx.defs(rad_grad('glare', [(0, '#fffbe8', 0.95), (0.25, '#fff3b8', 0.55), (1, '#fff3b8', 0)]))
        gx = 1300 - 420 * tr
        o.append(circle(gx, 930, 300 + 200 * tr, 'url(#glare)', 0))
        o.append(circle(gx - 40, 935, 26, '#fffef0', 0))
    # splash
    sp = ctx.p('splash', 0)
    if sp > 0.01:
        o.append(splash(940, wl, sp, 1.3))
    if ctx.p('rain', 1) > 0.5:
        o.append(rain(ctx, n=70, alpha=0.35))
    return ''.join(o)


def splash(x, y, k, s=1.0):
    """Burst of water at (x, y); k goes 0 -> 1 over the splash."""
    o = []
    a = max(0, 1 - k)
    for i in range(22):
        ang = math.pi * (0.1 + 0.8 * rnd(i * 3 + 1))
        sp = (260 + rnd(i * 7) * 380) * s
        px = x + math.cos(ang) * sp * k * (1 if i % 2 else -1) * 0.8
        py = y - math.sin(ang) * sp * k + 900 * k * k * s
        r = (10 + rnd(i) * 16) * s * (1 - 0.5 * k)
        o.append(circle(px, py, r, '#d9f6fb', 4, extra=f'opacity="{a:.2f}"'))
    # crown: thick jets of water that shoot up and fall back
    up = math.sin(min(1, k * 1.5) * math.pi)
    if up > 0.02:
        for i in range(9):
            dx = (i - 4) * 46 * s + (rnd(i * 5) - 0.5) * 20 * s
            hj = (150 + rnd(i * 9) * 230) * s * up * (1 - abs(i - 4) / 7)
            wj = (16 + rnd(i * 2) * 14) * s
            o.append(f'<path d="{tapered_d((x + dx, y + 10), (x + dx * 1.35, y - hj), wj, wj * 0.55)}" fill="#d9f6fb" '
                     f'stroke="#1e1b1d" stroke-width="4" opacity="{max(0.0, min(1.0, 1.4 - k)):.2f}"/>')
        o.append(ellipse(x, y + 6, 230 * s * (0.6 + 0.6 * k), 26 * s, '#d9f6fb', 4, extra=f'opacity="{a:.2f}"'))
    return ''.join(o)


# --------------------------------------------------------------------------------------------- car floating outside
def car_water(ctx):
    """The car floating in the canal, seen from the side. Params: sink (0 floating high .. 1 roof at the surface),
    tilt (deg nose down), window (driver window open 0..1), heads (who is still inside: list), gator (0..1 approach),
    rain. Slots: 'roof_a', 'roof_b' (people on the roof), 'swim_a', 'swim_b' (in the water)."""
    t = ctx.t
    sink = ctx.p('sink', 0.2)
    tilt = ctx.p('tilt', 6) + math.sin(t * 1.3) * 1.5
    wl = 860
    o = [night_sky(ctx, -400, 1200, moon=(180, 200))]
    # far bank + reeds + a street lamp on the right
    o.append(path('M640,870 C760,760 900,720 1300,700 L1300,960 L640,960 Z', '#1f3a2a', 5))
    o.append(rrect(1000, 420, 16, 330, 4, '#5a606b', 4))
    o.append(path('M1008,426 C1008,380 960,365 925,380', 'none', 8, '#5a606b'))
    ctx.defs(rad_grad('lamp', [(0, '#ffe9a8', 0.75), (1, '#ffe9a8', 0)]))
    o.append(circle(920, 400, 180, 'url(#lamp)', 0))
    o.append(rrect(900, 378, 46, 22, 8, '#ffe9a8', 4))
    for i in range(18):
        rx = 680 + i * 24 + rnd(i) * 10
        h = 60 + rnd(i * 5) * 70
        o.append(line((rx, wl), (rx + 8 * math.sin(t + i), wl - h), 5, '#2c4a33'))
    # car (behind the water layer)
    cy = wl + 40 + sink * 230
    heads = []
    inside = ctx.p('heads', ['driver', 'rear'])
    if 'driver' in inside:
        heads.append(('@driver', 80, -200, 0.95))
    if 'rear' in inside:
        heads.append(('@rear', -140, -196, 0.85))
    o.append(car_side(470, cy, 0.9, tilt, heads=heads, window_open=ctx.p('window', 0), ctx=ctx, wheel_t=0, uid='fc',
                      lights=ctx.p('lights', 1) > 0.5))
    # people on the roof (move with the car)
    roof_y = cy - 262 * 0.9
    ang = math.radians(tilt)
    def on_roof(dx):
        return (470 + dx * math.cos(ang) - (-262 * 0.9) * math.sin(ang), cy + dx * math.sin(ang) + (-262 * 0.9) * math.cos(ang))
    for slot, dx in (('roof_a', 70), ('roof_b', -150)):
        px, py = on_roof(dx)
        o.append(ctx.cast(slot, px, py, 0.62, 1))
    # water in front: translucent body + surface
    o.append(f'<path d="{wave_d(-300, 1380, wl, 8, 240, t * 2.0, 2300)}" fill="#174b5e" opacity="0.72"/>')
    ctx.defs(lin_grad('deepf', [(0, '#000000', 0), (1, '#03090d', 0.85)]))
    o.append(f'<rect x="-300" y="{wl}" width="1680" height="1300" fill="url(#deepf)"/>')
    for i in range(20):
        bx = 300 + rnd(i * 13 + 1) * 400
        sp = 80 + rnd(i * 3) * 120
        by = wl + 500 - ((t * sp + rnd(i * 5) * 500) % 500)
        o.append(circle(bx + math.sin(t * 3 + i) * 8, by, 4 + rnd(i * 7) * 8, 'none', 2.5, '#a9e6f2', extra='opacity="0.6"'))
    o.append(f'<path d="{wave_line_d(-300, 1380, wl, 8, 240, t * 2.0)}" fill="none" stroke="#bfeef5" stroke-width="5" opacity="0.85"/>')
    # swimmers
    o.append(ctx.cast('swim_a', 760, wl + 70, 0.62, 1))
    o.append(ctx.cast('swim_b', 640, wl + 80, 0.62, 1))
    # the gator: eyes, nostrils and the ridge of its back gliding in from the bank, with a V wake
    g = ctx.p('gator', 0)
    if g > 0.001:
        gx = 1010 - 460 * g
        gy = wl - 2
        k = 1.35
        o.append(path(f'M{f(gx - 40)},{f(gy + 8)} L{f(gx + 420)},{f(gy - 40)} M{f(gx - 40)},{f(gy + 8)} L{f(gx + 420)},{f(gy + 60)}', 'none', 4, '#bfeef5', extra='opacity="0.55"'))
        for j in range(6):  # back ridge
            bx = gx + 200 * k + j * 36 * k
            o.append(poly([(bx - 14 * k, gy + 2), (bx, gy - 18 * k), (bx + 14 * k, gy + 2)], '#3c4a2c', 4))
        o.append(path(f'M{f(gx - 70 * k)},{f(gy + 4)} C{f(gx - 50 * k)},{f(gy - 20 * k)} {f(gx + 120 * k)},{f(gy - 26 * k)} {f(gx + 210 * k)},{f(gy + 2)} Z', '#3c4a2c', 5))
        for ex in (gx + 70 * k, gx + 122 * k):
            o.append(ellipse(ex, gy - 18 * k, 22 * k, 17 * k, '#3c4a2c', 5))
            o.append(ellipse(ex, gy - 21 * k, 12 * k, 9 * k, '#e8c33a', 0))
            o.append(ellipse(ex, gy - 21 * k, 2.8 * k, 8 * k, INK, 0))
        o.append(circle(gx - 50 * k, gy - 8 * k, 5 * k, INK, 0))
        o.append(circle(gx - 36 * k, gy - 9 * k, 5 * k, INK, 0))
    if ctx.p('rain', 1) > 0.5:
        o.append(rain(ctx, n=60, alpha=0.3))
    return ''.join(o)


# --------------------------------------------------------------------------------------------- close-ups
def phone_close(ctx):
    """A hand holding a phone, the 911 keypad. Params: dial (0..1 digits typed), calling (0/1), water (0..1)."""
    t = ctx.t
    o = [f'<rect x="-200" y="-200" width="1480" height="2400" fill="#cfc6b3"/>',
         rrect(-100, 300, 600, 700, 40, '#bdb39e', 0), rrect(620, 260, 600, 520, 40, '#a99f8c', 0, extra='opacity="0.6"')]
    # phone, held up high so the captions never cover the screen
    px, py, pw, ph = 330, 300, 440, 840
    rot = -6 + math.sin(t * 9) * 0.8
    skin = '#e0ab85'
    C = (px + pw / 2, py + ph / 2)
    hand_back = (f'<path d="{tapered_d((px + pw * 0.42, 2200), (px + pw * 0.36, py + ph - 60), 150, 140)}" fill="{skin}" stroke="{INK}" stroke-width="7"/>'
                 + ellipse(px + pw * 0.36, py + ph - 110, 190, 200, skin, 7))
    ph_o = [rrect(px, py, pw, ph, 60, '#1d1f24', 7), rrect(px + 22, py + 28, pw - 44, ph - 56, 42, '#0f1720', 0),
            rrect(px + pw / 2 - 55, py + 42, 110, 24, 12, '#05070a', 0)]
    dial = ctx.p('dial', 0)
    keys = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '*', '0', '#']
    for i, k in enumerate(keys):
        kx = px + 100 + (i % 3) * 120
        ky = py + 370 + (i // 3) * 100
        lit = (k == '9' and 0.05 < dial < 0.4) or (k == '1' and 0.4 < dial < 0.95)
        ph_o.append(circle(kx, ky, 42, '#3c4a5c' if lit else '#26303d', 0))
        ctx.label(kx, ky, k, 40, '#e9f1f7', 'bold', rot=rot, around=C)
    ph_o.append(circle(px + pw / 2, py + ph - 100, 46, '#2fc26b', 0))
    ph_o.append(path(f'M{px + pw / 2 - 18},{py + ph - 112} C{px + pw / 2 - 8},{py + ph - 82} {px + pw / 2 + 10},{py + ph - 82} {px + pw / 2 + 20},{py + ph - 92}', 'none', 8, '#fff'))
    typed = '911'[:int(min(3, dial * 3.2))]
    ctx.label(px + pw / 2, py + 200, typed, 110, '#ffffff', 'bold', rot=rot, around=C)
    if ctx.p('calling', 0) > 0.5:
        ctx.label(px + pw / 2, py + 290, 'calling...', 34, '#9fb2c4', 'mono', rot=rot, around=C)
    fingers = ''.join(capsule((px - 70, py + ph - 330 + i * 92), (px + 34, py + ph - 344 + i * 92), 36, skin, 7) for i in range(3))
    th = 0.5 + 0.5 * math.sin(t * 7) if dial < 1 else 0
    thumb = capsule((px + pw * 0.78, py + ph + 40), (px + pw * 0.62 - th * 20, py + ph * 0.66 - th * 40), 46, skin, 7)
    o.append(f'<g transform="rotate({f(rot)},{f(C[0])},{f(C[1])})">{hand_back}{"".join(ph_o)}{fingers}{thumb}</g>')
    w = ctx.p('water', 0)
    if w > 0.01:
        y = 1920 - w * 1400
        o.append(f'<path d="{wave_d(-300, 1400, y, 10, 220, t * 3, 2300)}" fill="#2a8098" opacity="0.62"/>')
        o.append(f'<path d="{wave_line_d(-300, 1400, y, 10, 220, t * 3)}" fill="none" stroke="#c9f2f8" stroke-width="7" opacity="0.9"/>')
    return ''.join(o)


def buckle_close(ctx):
    """Close-up of a seat belt buckle: a thumb presses the red button and the belt flies off.
    Params: press (0..1), release (0..1), water (0..1)."""
    t = ctx.t
    press, rel = ctx.p('press', 0), ctx.p('release', 0)
    o = [f'<rect x="-300" y="-300" width="1680" height="2500" fill="#37465f"/>']
    for i in range(-4, 14):
        o.append(line((-300, 200 + i * 150), (1400, 120 + i * 150), 3, '#2c3950', extra='stroke-dasharray="14 12"'))
    # pants / leg bump
    o.append(path('M-300,1150 C200,1060 700,1080 1400,1180 L1400,2300 L-300,2300 Z', '#2e3d63', 7))
    o.append(path('M-300,820 C100,760 400,800 620,980 L520,1120 C380,980 100,930 -300,960 Z', '#2f7f93', 7))
    # strap from top-left to the tongue; on release the tongue slides up-left
    k = rel
    tx, ty = 610 - 380 * k, 980 - 520 * k
    o.append(f'<path d="{tapered_d((-200, 140 - 300 * k), (tx, ty), 62, 62)}" fill="#2b2d33" stroke="{INK}" stroke-width="7"/>')
    o.append(line((-180, 140 - 300 * k), (tx - 20, ty - 4), 3, '#4a4d55', extra='stroke-dasharray="16 10"'))
    # metal tongue
    ang = math.degrees(math.atan2(ty - (140 - 300 * k), tx + 200))
    o.append(f'<g transform="translate({f(tx)},{f(ty)}) rotate({f(ang)})">' + rrect(-10, -46, 150, 92, 18, '#c9cdd4', 7)
             + rrect(40, -18, 70, 36, 12, '#8d929b', 5) + '</g>')
    # receiver (black housing) with the red button
    o.append(f'<g transform="rotate(30,760,1080)">' + rrect(700, 960, 300, 220, 50, '#1c1d21', 8)
             + rrect(750 + 8 * press, 1000, 120, 140, 30, '#d23a32', 7) + rrect(1000, 1020, 260, 100, 30, '#1c1d21', 8) + '</g>')
    ctx.label(820, 1090, 'PRESS', 30, '#ffffff', 'bold', rot=30)
    # the thumb
    skin = '#e0ab85'
    th_x = 1180 - 120 * press
    th_y = 1210 - 90 * press
    o.append(path(f'M1500,1700 C1300,1600 1200,1450 {th_x + 40},{th_y + 30} L{th_x + 260},{th_y - 140} C1500,1200 1600,1400 1600,1700 Z', skin, 7))
    o.append(capsule((th_x + 200, th_y - 20), (th_x - 10, th_y - 40), 62, skin, 7))
    o.append(path(f'M{th_x - 40},{th_y - 70} C{th_x - 10},{th_y - 92} {th_x + 30},{th_y - 92} {th_x + 40},{th_y - 70}', 'none', 5, shade(skin, -0.3)))
    w = ctx.p('water', 0)
    if w > 0.01:
        y = 1920 - w * 1400
        o.append(f'<path d="{wave_d(-300, 1400, y, 10, 220, t * 3, 2300)}" fill="#2a8098" opacity="0.6"/>')
        o.append(f'<path d="{wave_line_d(-300, 1400, y, 10, 220, t * 3)}" fill="none" stroke="#c9f2f8" stroke-width="7" opacity="0.9"/>')
    return ''.join(o)


# --------------------------------------------------------------------------------------------- explainer diagram
def diagram_door(ctx):
    """Blueprint explainer: a cut through the car from the front. Water outside pushes the door shut, the window
    above the water is the way out. Params: level (0..1 water height on the door), arrows (0..1), exit (0..1).
    Everything sits between y 300 and 1100 so the captions never cover it."""
    t = ctx.t
    cyan, grid = '#7fd6e6', '#163049'
    o = [f'<rect x="-300" y="-300" width="1680" height="2500" fill="#0d1c2e"/>']
    for i in range(-4, 32):
        o.append(line((i * 80, -300), (i * 80, 2300), 2, grid))
        o.append(line((-300, i * 80), (1400, i * 80), 2, grid))
    # car body cut: roof, the door (left wall: window on top, door below), floor, seat + person
    o.append(path('M420,470 C420,380 490,340 610,340 L800,340 C910,340 960,380 960,470 L960,1080 L400,1080 L400,700', 'none', 8, cyan))
    o.append(line((420, 470), (404, 690), 16, '#3ddc84' if ctx.p('exit', 0) > 0.5 else cyan))
    o.append(rrect(384, 700, 34, 380, 10, 'none', 6, cyan))
    o.append(rrect(600, 860, 220, 64, 20, 'none', 6, cyan))
    o.append(rrect(770, 560, 56, 320, 20, 'none', 6, cyan))
    o.append(circle(650, 560, 66, 'none', 6, cyan))
    o.append(rrect(590, 640, 120, 220, 40, 'none', 6, cyan))
    # water outside on the left, up the door
    lv = 1080 - ctx.p('level', 0.55) * 640
    o.append(f'<rect x="-300" y="{f(lv)}" width="684" height="1400" fill="{cyan}" opacity="0.10"/>')
    o.append(line((-300, lv), (384, lv), 6, cyan, extra='stroke-dasharray="2 18"'))
    a = ctx.p('arrows', 0)
    ctx.label(190, lv - 36, 'WATER PUSHING IN' if a > 0.5 else 'WATER OUTSIDE', 30, '#ff6b6b' if a > 0.5 else cyan, 'mono')
    if a > 0.01:
        ys = [lv + 60 + i * 80 for i in range(6) if lv + 60 + i * 80 < 1060]
        for i, yy in enumerate(ys):
            push = 14 * math.sin(t * 6 + i)
            x1 = 360 + push
            o.append(f'<g opacity="{a:.2f}">' + line((x1 - 230 * a, yy), (x1 - 22, yy), 13, '#ff4b4b')
                     + poly([(x1, yy), (x1 - 36, yy - 24), (x1 - 36, yy + 24)], '#ff4b4b', 0) + '</g>')
    e = ctx.p('exit', 0)
    if e > 0.01:
        o.append(f'<g opacity="{e:.2f}">' + path('M640,480 C560,430 470,450 410,560 C380,610 300,600 220,560', 'none', 12, '#3ddc84', extra='stroke-dasharray="20 16"')
                 + poly([(186, 540), (236, 520), (224, 584)], '#3ddc84', 0) + '</g>')
        ctx.label(230, 470, 'WAY OUT', 38, '#3ddc84', 'mono', alpha=e)
    return ''.join(o)


def black(ctx):
    return '<rect x="-300" y="-300" width="1680" height="2500" fill="#000"/>'


# --------------------------------------------------------------------------------------------- generic indoor room
def room(ctx):
    """A plain room for indoor stories (kitchen, classroom, office, hallway). Params: wall (hex), floor (hex),
    window (0/1), door (0/1), dark (0..1 lights off). Slots: 'a' (left), 'b' (middle), 'c' (right), standing."""
    t = ctx.t
    wall = ctx.p('wall', '#dcd3c2')
    floor = ctx.p('floor', '#8c6f55')
    fy = 1160
    o = [f'<rect x="-300" y="-300" width="1680" height="{fy + 300}" fill="{wall}"/>',
         f'<rect x="-300" y="230" width="1680" height="40" fill="{shade(wall, -0.12)}"/>',
         f'<rect x="-300" y="{fy}" width="1680" height="1200" fill="{floor}"/>',
         line((-300, fy), (1380, fy), 6), f'<rect x="-300" y="{fy - 40}" width="1680" height="40" fill="{shade(wall, -0.25)}"/>']
    for i in range(9):
        o.append(line((-300 + i * 230, fy), (-560 + i * 320, 2300), 3, shade(floor, -0.2)))
    if ctx.p('window', 1) > 0.5:
        o.append(rrect(100, 400, 360, 420, 16, '#9cc6e8', 8))
        o.append(line((280, 400), (280, 820), 8))
        o.append(line((100, 610), (460, 610), 8))
    if ctx.p('door', 1) > 0.5:
        o.append(rrect(700, 480, 280, 680, 10, '#9b7653', 8))
        o.append(circle(940, 830, 16, '#e6c35c', 5))
    for slot, x in (('a', 250), ('b', 540), ('c', 830)):
        o.append(ctx.cast(slot, x, fy - 262, 1.0, 1 if x < 540 else -1))
    d = ctx.p('dark', 0)
    if d > 0.01:
        o.append(f'<rect x="-300" y="-300" width="1680" height="2600" fill="#0a1226" opacity="{0.6 * d:.2f}"/>')
    return ''.join(o)


# --------------------------------------------------------------------------------------------- generic outdoors
def outdoors(ctx):
    """Daylight outside: sky, hills, trees, path. Params: sky (day|dusk|night), ground (hex).
    Slots: 'a', 'b', 'c' standing on the path."""
    t = ctx.t
    mode = ctx.p('sky', 'day')
    if mode == 'night':
        o = [night_sky(ctx, -300, 1300)]
    else:
        top, bot = ('#7ec3ec', '#d9f0fb') if mode == 'day' else ('#f39b6d', '#ffd8a8')
        ctx.defs(lin_grad('daysky', [(0, top), (1, bot)]))
        o = ['<rect x="-300" y="-300" width="1680" height="1600" fill="url(#daysky)"/>', circle(860, 300, 70, '#fff3c4', 0)]
        for cx, cy in ((200, 360), (700, 220)):
            o.append(ellipse(cx, cy, 120, 36, '#ffffff', 0) + ellipse(cx - 40, cy - 24, 60, 34, '#ffffff', 0))
    ground = ctx.p('ground', '#6aa354')
    o.append(path('M-300,1000 C100,880 400,930 700,900 C900,880 1100,920 1380,900 L1380,2300 L-300,2300 Z', shade(ground, -0.15), 5))
    o.append(path('M-300,1120 C200,1060 700,1100 1380,1060 L1380,2300 L-300,2300 Z', ground, 5))
    for i, (tx, s) in enumerate(((90, 1.1), (980, 1.3), (760, 0.8))):
        o.append(rrect(tx - 18 * s, 1080 - 240 * s, 36 * s, 240 * s, 8, '#6b4a33', 5))
        o.append(circle(tx, 1080 - 280 * s, 130 * s, '#3f7d45', 5))
    o.append(path('M300,2300 C420,1600 500,1300 540,1080 C580,1300 660,1600 780,2300 Z', '#c9b48a', 5))
    for slot, x in (('a', 300), ('b', 540), ('c', 780)):
        o.append(ctx.cast(slot, x, 900, 1.0, 1 if x < 540 else -1))
    return ''.join(o)


SCENES = {
    'car_interior': car_interior,
    'road_night': road_night,
    'car_water': car_water,
    'phone_close': phone_close,
    'buckle_close': buckle_close,
    'diagram_door': diagram_door,
    'room': room,
    'outdoors': outdoors,
    'black': black,
}
