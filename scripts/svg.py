"""Small SVG helpers shared by the rig and the scenes. Everything is plain SVG strings (rasterized by cairosvg)."""
import math

INK = '#1e1b1d'   # the outline colour of every drawing (thick dark outlines are the look)


def f(v):
    return f'{v:.1f}'


def shade(hex_color, k):
    """k < 0 darkens, k > 0 lightens (k in -1..1)."""
    h = hex_color.lstrip('#')
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    if k < 0:
        r, g, b = [int(c * (1 + k)) for c in (r, g, b)]
    else:
        r, g, b = [int(c + (255 - c) * k) for c in (r, g, b)]
    return '#%02x%02x%02x' % (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))


def mix(a, b, t):
    a, b = a.lstrip('#'), b.lstrip('#')
    ca = [int(a[i:i + 2], 16) for i in (0, 2, 4)]
    cb = [int(b[i:i + 2], 16) for i in (0, 2, 4)]
    return '#%02x%02x%02x' % tuple(int(x + (y - x) * t) for x, y in zip(ca, cb))


def capsule_d(p, q, r):
    """Path data for a capsule (stadium) from p to q with radius r."""
    (x1, y1), (x2, y2) = p, q
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy) or 1e-6
    nx, ny = -dy / L * r, dx / L * r
    return (f'M{f(x1 + nx)},{f(y1 + ny)} L{f(x2 + nx)},{f(y2 + ny)} '
            f'A{f(r)},{f(r)} 0 0 0 {f(x2 - nx)},{f(y2 - ny)} '
            f'L{f(x1 - nx)},{f(y1 - ny)} A{f(r)},{f(r)} 0 0 0 {f(x1 + nx)},{f(y1 + ny)} Z')


def capsule(p, q, r, fill, ow=5, ink=INK, extra=''):
    return f'<path d="{capsule_d(p, q, r)}" fill="{fill}" stroke="{ink}" stroke-width="{f(ow)}" stroke-linejoin="round" {extra}/>'


def tapered_d(p, q, r1, r2):
    """A limb that is r1 wide at p and r2 at q, rounded at both ends."""
    (x1, y1), (x2, y2) = p, q
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy) or 1e-6
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    return (f'M{f(x1 + nx * r1)},{f(y1 + ny * r1)} L{f(x2 + nx * r2)},{f(y2 + ny * r2)} '
            f'A{f(r2)},{f(r2)} 0 0 0 {f(x2 - nx * r2)},{f(y2 - ny * r2)} '
            f'L{f(x1 - nx * r1)},{f(y1 - ny * r1)} A{f(r1)},{f(r1)} 0 0 0 {f(x1 + nx * r1)},{f(y1 + ny * r1)} Z')


def rrect(x, y, w, h, r, fill, ow=5, ink=INK, extra=''):
    st = f'stroke="{ink}" stroke-width="{f(ow)}"' if ow else ''
    return f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{f(r)}" fill="{fill}" {st} {extra}/>'


def circle(x, y, r, fill, ow=5, ink=INK, extra=''):
    st = f'stroke="{ink}" stroke-width="{f(ow)}"' if ow else ''
    return f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{fill}" {st} {extra}/>'


def ellipse(x, y, rx, ry, fill, ow=5, ink=INK, extra=''):
    st = f'stroke="{ink}" stroke-width="{f(ow)}"' if ow else ''
    return f'<ellipse cx="{f(x)}" cy="{f(y)}" rx="{f(rx)}" ry="{f(ry)}" fill="{fill}" {st} {extra}/>'


def line(p, q, w, color=INK, cap='round', extra=''):
    return (f'<line x1="{f(p[0])}" y1="{f(p[1])}" x2="{f(q[0])}" y2="{f(q[1])}" stroke="{color}" '
            f'stroke-width="{f(w)}" stroke-linecap="{cap}" {extra}/>')


def path(d, fill='none', ow=0, ink=INK, extra=''):
    st = f'stroke="{ink}" stroke-width="{f(ow)}" stroke-linejoin="round" stroke-linecap="round"' if ow else ''
    return f'<path d="{d}" fill="{fill}" {st} {extra}/>'


def poly(pts, fill, ow=5, ink=INK, extra=''):
    d = 'M' + ' L'.join(f'{f(x)},{f(y)}' for x, y in pts) + ' Z'
    return path(d, fill, ow, ink, extra)


def group(body, tx=0, ty=0, rot=0, cx=0, cy=0, sc=1, extra=''):
    t = []
    if tx or ty:
        t.append(f'translate({f(tx)},{f(ty)})')
    if rot:
        t.append(f'rotate({f(rot)},{f(cx)},{f(cy)})')
    if sc != 1:
        t.append(f'scale({sc:.4f})')
    tr = f' transform="{" ".join(t)}"' if t else ''
    return f'<g{tr} {extra}>{body}</g>'


def lin_grad(gid, stops, x1=0, y1=0, x2=0, y2=1):
    s = ''.join(f'<stop offset="{o}" stop-color="{c}"' + (f' stop-opacity="{a}"' if a is not None else '') + '/>'
                for o, c, a in [(st + (None,))[:3] for st in stops])
    return f'<linearGradient id="{gid}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{s}</linearGradient>'


def rad_grad(gid, stops, cx=0.5, cy=0.5, r=0.5):
    s = ''.join(f'<stop offset="{o}" stop-color="{c}"' + (f' stop-opacity="{a}"' if a is not None else '') + '/>'
                for o, c, a in [(st + (None,))[:3] for st in stops])
    return f'<radialGradient id="{gid}" cx="{cx}" cy="{cy}" r="{r}">{s}</radialGradient>'


def wave_d(x0, x1, y, amp, wl, phase, bottom):
    """Closed path: a wavy water surface at height y from x0 to x1, filled down to `bottom`."""
    pts = []
    n = max(8, int((x1 - x0) / 18))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        yy = y + amp * math.sin(x / wl * 2 * math.pi + phase) + amp * 0.45 * math.sin(x / (wl * 0.53) * 2 * math.pi - phase * 1.7)
        pts.append((x, yy))
    d = f'M{f(x0)},{f(bottom)} ' + ' '.join(f'L{f(x)},{f(yy)}' for x, yy in pts) + f' L{f(x1)},{f(bottom)} Z'
    return d


def wave_line_d(x0, x1, y, amp, wl, phase):
    n = max(8, int((x1 - x0) / 18))
    pts = []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        yy = y + amp * math.sin(x / wl * 2 * math.pi + phase) + amp * 0.45 * math.sin(x / (wl * 0.53) * 2 * math.pi - phase * 1.7)
        pts.append((x, yy))
    return 'M' + ' L'.join(f'{f(x)},{f(yy)}' for x, yy in pts)


def rnd(seed):
    """Tiny deterministic random (same numbers every frame)."""
    x = math.sin(seed * 12.9898 + 78.233) * 43758.5453
    return x - math.floor(x)
