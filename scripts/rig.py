"""The cartoon puppet: one function draws a whole person as SVG from a look, a pose and an expression.

Style = the "worst case" cartoons: flat colours, one soft shade on clothes, thick dark outlines, big round head turned
3/4 to camera (both eyes visible) on a side-view body, white eyes with black pupils, thick brows, tiny mouth.

  person(look, pose, expr, x, y, s=1, f=1, t=0)  ->  SVG string
    x, y   the hip point (where the person sits or the pelvis when standing)
    s      scale (adult = 1; a 6-year-old = look["kid"] makes the head bigger and the body smaller)
    f      facing: +1 = body turned to the right, -1 = left
    t      seconds, drives blinks, breathing, trembling and talking

Angles are degrees. Arms are relative to the torso (0 = hanging down, 90 = straight forward, 180 = straight up,
negative = backwards); elbows bend the forearm forward/up. Legs are absolute (0 = down, 90 = thigh forward, seated).
"""
import math
from svg import INK, shade, capsule, tapered_d, circle, ellipse, line, path, rnd, f

# ----- named poses (any key can be overridden in the plan: {"pose": "sit", "sh_f": 120}) -----
BASE = dict(lean=0, head=0, sh_f=8, el_f=10, sh_b=-6, el_b=10, hip_f=0, kn_f=0, hip_b=0, kn_b=0, bob=0, dx=0, dy=0,
            hold=None)
POSES = {
    'stand':        dict(),
    'stand_arms_up': dict(sh_f=165, el_f=10, sh_b=160, el_b=15),
    'stand_point':  dict(sh_f=95, el_f=0, sh_b=-5, el_b=20),
    'stand_scared': dict(lean=-6, sh_f=120, el_f=95, sh_b=110, el_b=100, hip_f=4, kn_f=-8),
    'walk':         dict(lean=4, sh_f=-25, el_f=20, sh_b=30, el_b=20, hip_f=25, kn_f=-15, hip_b=-20, kn_b=-30),
    'run':          dict(lean=14, sh_f=-50, el_f=80, sh_b=60, el_b=80, hip_f=55, kn_f=-60, hip_b=-35, kn_b=-80),
    'crouch':       dict(lean=28, sh_f=60, el_f=30, sh_b=50, el_b=40, hip_f=95, kn_f=-140, hip_b=80, kn_b=-130, dy=70),
    'kneel':        dict(lean=6, sh_f=30, el_f=40, sh_b=20, el_b=40, hip_f=85, kn_f=-85, hip_b=5, kn_b=-90, dy=60),
    'swim':         dict(lean=72, head=-50, sh_f=170, el_f=10, sh_b=150, el_b=20, hip_f=-10, kn_f=-20, hip_b=10, kn_b=-30),
    'tread':        dict(lean=4, sh_f=70, el_f=40, sh_b=60, el_b=50, hip_f=20, kn_f=-50, hip_b=-10, kn_b=-40),
    'climb':        dict(lean=40, head=-20, sh_f=150, el_f=20, sh_b=120, el_b=40, hip_f=80, kn_f=-110, hip_b=10, kn_b=-50),
    # seated (hip on a seat): thighs forward, shins down
    'sit':          dict(lean=4, sh_f=22, el_f=60, sh_b=16, el_b=60, hip_f=90, kn_f=-88, hip_b=88, kn_b=-92),
    'sit_relaxed':  dict(lean=-4, sh_f=18, el_f=50, sh_b=12, el_b=50, hip_f=88, kn_f=-80, hip_b=86, kn_b=-86),
    'sit_drive':    dict(lean=2, sh_f=72, el_f=18, sh_b=66, el_b=22, hip_f=88, kn_f=-70, hip_b=86, kn_b=-78),
    'sit_brace':    dict(lean=-8, head=-6, sh_f=92, el_f=0, sh_b=86, el_b=4, hip_f=92, kn_f=-60, hip_b=90, kn_b=-70),
    'sit_panic':    dict(lean=-6, sh_f=128, el_f=78, sh_b=120, el_b=82, hip_f=95, kn_f=-80, hip_b=92, kn_b=-86),
    'sit_cover':    dict(lean=14, head=10, sh_f=120, el_f=120, sh_b=115, el_b=118, hip_f=92, kn_f=-92, hip_b=90, kn_b=-94),
    'sit_phone':    dict(lean=10, head=10, sh_f=48, el_f=78, sh_b=20, el_b=60, hip_f=90, kn_f=-88, hip_b=88, kn_b=-90, hold='phone'),
    'sit_buckle':   dict(lean=16, head=14, sh_f=-6, el_f=62, sh_b=-10, el_b=55, hip_f=90, kn_f=-88, hip_b=88, kn_b=-90),
    'sit_reach_up': dict(lean=-4, head=-12, sh_f=150, el_f=12, sh_b=20, el_b=50, hip_f=90, kn_f=-88, hip_b=88, kn_b=-90),
    'sit_reach_back': dict(lean=-10, head=-4, sh_f=-78, el_f=-8, sh_b=-60, el_b=20, hip_f=90, kn_f=-88, hip_b=88, kn_b=-90),
    'sit_push':     dict(lean=12, head=4, sh_f=95, el_f=-8, sh_b=88, el_b=-6, hip_f=94, kn_f=-70, hip_b=90, kn_b=-80),
    'sit_switch':   dict(lean=8, head=-4, sh_f=105, el_f=45, sh_b=14, el_b=55, hip_f=90, kn_f=-86, hip_b=88, kn_b=-90),
    'sit_hug':      dict(lean=8, sh_f=80, el_f=95, sh_b=75, el_b=100, hip_f=90, kn_f=-88, hip_b=88, kn_b=-90),
    'sit_wave':     dict(lean=0, sh_f=160, el_f=30, sh_b=20, el_b=60, hip_f=90, kn_f=-88, hip_b=88, kn_b=-90),
}

# ----- expressions -----
EXPRS = {
    'neutral':    dict(eyes='open', pupil=1.0, brows='neutral', mouth='flat'),
    'calm':       dict(eyes='open', pupil=1.0, brows='neutral', mouth='smile'),
    'happy':      dict(eyes='open', pupil=1.0, brows='raised', mouth='grin'),
    'worried':    dict(eyes='open', pupil=0.9, brows='worried', mouth='frown'),
    'scared':     dict(eyes='wide', pupil=0.6, brows='worried', mouth='o', tremble=0.6),
    'panic':      dict(eyes='wide', pupil=0.5, brows='worried', mouth='scream', tremble=1.0, sweat=True),
    'shocked':    dict(eyes='wide', pupil=0.55, brows='raised', mouth='open'),
    'determined': dict(eyes='open', pupil=1.0, brows='angry', mouth='flat'),
    'effort':     dict(eyes='squint', pupil=1.0, brows='angry', mouth='grit', tremble=0.5, sweat=True),
    'angry':      dict(eyes='open', pupil=0.9, brows='angry', mouth='open'),
    'yell':       dict(eyes='open', pupil=0.8, brows='angry', mouth='scream'),
    'sad':        dict(eyes='open', pupil=1.0, brows='worried', mouth='frown'),
    'relieved':   dict(eyes='closed', pupil=1.0, brows='raised', mouth='smile'),
    'sleep':      dict(eyes='closed', pupil=1.0, brows='neutral', mouth='flat', blink=False),
    'talk':       dict(eyes='open', pupil=1.0, brows='neutral', mouth='talk'),
    'talk_scared': dict(eyes='wide', pupil=0.65, brows='worried', mouth='talk', tremble=0.4),
}

DEFAULT_LOOK = dict(skin='#e2ad86', hair='#3b2418', hair_style='short', shirt='#3f7d5a', pants='#2f3b5c',
                    shoes='#2a2626', kid=False, glasses=False, beard=False)


def resolve_pose(p):
    """p = name or dict with optional 'pose' base name. Returns a full pose dict."""
    if isinstance(p, str):
        p = {'pose': p}
    out = dict(BASE)
    out.update(POSES.get(p.get('pose', 'stand'), {}))
    out.update({k: v for k, v in p.items() if k != 'pose'})
    return out


def resolve_expr(e):
    if isinstance(e, str):
        e = {'expr': e}
    out = dict(EXPRS['neutral'])
    out.update(EXPRS.get(e.get('expr', 'neutral'), {}))
    out.update({k: v for k, v in e.items() if k != 'expr'})
    return out


def lerp_pose(a, b, k):
    out = dict(b)
    for key, vb in b.items():
        va = a.get(key)
        if isinstance(vb, (int, float)) and isinstance(va, (int, float)) and not isinstance(vb, bool):
            out[key] = va + (vb - va) * k
    return out


def _dir(theta, fc):
    """Unit vector at angle theta from straight down, rotated toward facing."""
    r = math.radians(theta)
    return (fc * math.sin(r), math.cos(r))


def _add(p, v, L):
    return (p[0] + v[0] * L, p[1] + v[1] * L)


def person(look, pose, expr, x, y, s=1.0, fc=1, t=0.0, uid='p', look_at=None):
    L = dict(DEFAULT_LOOK)
    L.update(look or {})
    P = resolve_pose(pose)
    E = resolve_expr(expr)
    kid = L.get('kid')
    seed = sum(ord(c) for c in uid)
    ow = max(3.0, 5.2 * s)

    # body sizes (adult at s = 1)
    if kid:
        TL, TW, R = 118 * s, 104 * s, 66 * s
        UA, FA, AW, HR = 66 * s, 60 * s, 31 * s, 18 * s
        TH, SH, LW = 78 * s, 74 * s, 38 * s
    else:
        TL, TW, R = 170 * s, 118 * s, 60 * s
        UA, FA, AW, HR = 96 * s, 88 * s, 35 * s, 20 * s
        TH, SH, LW = 118 * s, 112 * s, 45 * s

    # idle motion
    breath = math.sin(t * 2.1 + seed) * 2.2 * s
    trem = E.get('tremble', 0) or 0
    jit = (math.sin(t * 47 + seed) * 0.6 + math.sin(t * 31 + seed * 2) * 0.4) * trem
    x = x + P['dx'] * s + jit * 1.5 * s
    y = y + P['dy'] * s + P.get('bob', 0) * math.sin(t * 6 + seed) * 4 * s
    lean = P['lean'] + jit * 1.2
    H = (x, y)
    up = (fc * math.sin(math.radians(lean)), -math.cos(math.radians(lean)))
    S = _add(H, up, TL + breath * 0.5)

    def limb(root, a1, l1, a2, l2):
        d1 = _dir(a1, fc)
        k = _add(root, d1, l1)
        d2 = _dir(a2, fc)
        e = _add(k, d2, l2)
        return k, e

    out = []
    shirt, pants, skin = L['shirt'], L['pants'], L['skin']
    shirt_d, pants_d, skin_d = shade(shirt, -0.28), shade(pants, -0.28), shade(skin, -0.16)

    # legs (absolute angles)
    hip_back = _add(H, (-fc, 0), TW * 0.08)
    hip_front = _add(H, (fc, 0), TW * 0.06)

    def leg(root, a_hip, a_knee, col, back):
        k, e = limb(root, a_hip, TH, a_hip + a_knee, SH)
        c = shade(col, -0.18) if back else col
        o = [f'<path d="{tapered_d(root, k, LW / 2 * 1.05, LW / 2)}" fill="{c}" stroke="{INK}" stroke-width="{f(ow)}" stroke-linejoin="round"/>',
             f'<path d="{tapered_d(k, e, LW / 2, LW / 2 * 0.9)}" fill="{c}" stroke="{INK}" stroke-width="{f(ow)}" stroke-linejoin="round"/>']
        # shoe: points forward (perpendicular to the shin, toward facing)
        sd = _dir(a_hip + a_knee, fc)
        fwd = (sd[1] * fc, -sd[0] * fc)
        if fwd[0] * fc < 0:
            fwd = (-fwd[0], -fwd[1])
        heel = _add(e, sd, LW * 0.25)
        toe = _add(heel, fwd, LW * 1.25)
        sc = shade(L['shoes'], -0.15) if back else L['shoes']
        o.append(capsule(_add(heel, fwd, -LW * 0.12), toe, LW * 0.36, sc, ow))
        return ''.join(o)

    # arms (relative to the torso lean)
    sh_pt = _add(S, up, -TW * 0.34)

    def arm(a_sh, a_el, back):
        k, e = limb(sh_pt, lean + a_sh, UA, lean + a_sh + a_el, FA)
        c = shade(shirt, -0.2) if back else shirt
        hc = skin_d if back else skin
        o = [f'<path d="{tapered_d(sh_pt, k, AW / 2 * 1.05, AW / 2)}" fill="{c}" stroke="{INK}" stroke-width="{f(ow)}" stroke-linejoin="round"/>',
             f'<path d="{tapered_d(k, e, AW / 2, AW / 2 * 0.88)}" fill="{c}" stroke="{INK}" stroke-width="{f(ow)}" stroke-linejoin="round"/>']
        # cuff + hand
        dv = _dir(lean + a_sh + a_el, fc)
        hand = _add(e, dv, HR * 0.55)
        o.append(circle(hand[0], hand[1], HR, hc, ow))
        return ''.join(o), hand, dv

    back_leg = leg(hip_back, P['hip_b'], P['kn_b'], pants, True)
    front_leg = leg(hip_front, P['hip_f'], P['kn_f'], pants, False)
    back_arm, hand_b, _ = arm(P['sh_b'], P['el_b'], True)
    front_arm, hand_f, dv_f = arm(P['sh_f'], P['el_f'], False)

    # torso: a rounded bean, one soft shade on the back side
    t0 = _add(H, up, TW * 0.22)
    t1 = _add(S, up, -TW * 0.42)
    cid = f'tc_{uid}'
    torso_d = tapered_d(t0, t1, TW * 0.5, TW * 0.46)
    back_vec = (-fc * math.cos(math.radians(lean)), -math.sin(math.radians(lean)))  # toward the back of the body
    sh0 = _add(t0, back_vec, TW * 0.42)
    sh1 = _add(t1, back_vec, TW * 0.40)
    torso = (f'<clipPath id="{cid}"><path d="{torso_d}"/></clipPath>'
             f'<path d="{torso_d}" fill="{shirt}"/>'
             f'<path d="{tapered_d(sh0, sh1, TW * 0.30, TW * 0.27)}" fill="{shirt_d}" opacity="0.55" clip-path="url(#{cid})"/>'
             f'<path d="{torso_d}" fill="none" stroke="{INK}" stroke-width="{f(ow)}"/>')
    # collar / neck
    neck = capsule(_add(S, up, -TW * 0.12), _add(S, up, R * 0.35), R * 0.28, skin, ow)

    # head
    hup = (fc * math.sin(math.radians(lean * 0.6 + P['head'])), -math.cos(math.radians(lean * 0.6 + P['head'])))
    C = _add(S, hup, R * 0.92)
    head_rot = lean * 0.35 + P['head'] * fc + jit * 2.0 * fc
    head = _head(L, E, C, R, fc, t, seed, ow, uid, look_at)
    head = f'<g transform="rotate({f(head_rot)},{f(C[0])},{f(C[1])})">{head}</g>'

    hold = ''
    if P.get('hold') == 'phone':
        px, py = hand_f
        hold = (f'<g transform="rotate({f(-15 * fc)},{f(px)},{f(py)})">'
                f'<rect x="{f(px - 16 * s)}" y="{f(py - 46 * s)}" width="{f(32 * s)}" height="{f(58 * s)}" rx="{f(6 * s)}" fill="#22252b" stroke="{INK}" stroke-width="{f(ow * 0.8)}"/>'
                f'<rect x="{f(px - 11 * s)}" y="{f(py - 40 * s)}" width="{f(22 * s)}" height="{f(44 * s)}" rx="{f(3 * s)}" fill="#7fd6e6"/></g>'
                + circle(px, py, HR, skin, ow))

    out += [back_leg, back_arm, torso, neck, front_leg, head, front_arm, hold]
    return ''.join(out)


def _hair_cap(R, style, fc):
    """Front hair over the top of the head (head-local coords, centre 0,0)."""
    if style == 'bald':
        return ''
    if style in ('long', 'bob', 'ponytail', 'bun'):
        # side part, fringe sweeping toward the back side
        return (f'M{f(-1.02 * R)},{f(0.25 * R)} C{f(-1.12 * R)},{f(-1.30 * R)} {f(1.12 * R)},{f(-1.30 * R)} {f(1.02 * R)},{f(0.25 * R)} '
                f'L{f(0.86 * R)},{f(-0.05 * R)} C{f(0.62 * R)},{f(-0.52 * R)} {f(0.10 * R * fc)},{f(-0.66 * R)} {f(-0.30 * R * fc)},{f(-0.46 * R)} '
                f'C{f(-0.62 * R)},{f(-0.30 * R)} {f(-0.82 * R)},{f(-0.10 * R)} {f(-0.88 * R)},{f(0.10 * R)} Z')
    if style == 'curly':
        return 'CURLY'
    # short: a cap with a straight-ish fringe
    return (f'M{f(-1.00 * R)},{f(0.02 * R)} C{f(-1.10 * R)},{f(-1.32 * R)} {f(1.10 * R)},{f(-1.32 * R)} {f(1.00 * R)},{f(0.02 * R)} '
            f'L{f(0.90 * R)},{f(-0.30 * R)} C{f(0.60 * R)},{f(-0.50 * R)} {f(0.0)},{f(-0.58 * R)} {f(-0.55 * R)},{f(-0.44 * R)} '
            f'L{f(-0.88 * R)},{f(-0.25 * R)} Z')


def _head(L, E, C, R, fc, t, seed, ow, uid, look_at=None):
    cx, cy = C
    skin, hair = L['skin'], L['hair']
    style = L.get('hair_style', 'short')
    o = []
    g = []  # head-local drawing, translated to C
    # back hair (long / bob / ponytail) behind the head
    if style == 'long':
        b = -fc  # the back side of the head gets the long fall of hair
        g.append(path(f'M{f(b * -0.55 * R)},{f(-0.9 * R)} C{f(b * 0.2 * R)},{f(-1.25 * R)} {f(b * 1.25 * R)},{f(-1.0 * R)} {f(b * 1.12 * R)},{f(0.0)} '
                      f'C{f(b * 1.2 * R)},{f(0.9 * R)} {f(b * 1.32 * R)},{f(1.45 * R)} {f(b * 1.05 * R)},{f(1.85 * R)} '
                      f'C{f(b * 0.6 * R)},{f(1.95 * R)} {f(b * 0.1 * R)},{f(1.7 * R)} {f(b * -0.2 * R)},{f(1.35 * R)} '
                      f'C{f(b * -0.75 * R)},{f(1.2 * R)} {f(b * -1.02 * R)},{f(0.95 * R)} {f(b * -1.06 * R)},{f(0.35 * R)} '
                      f'C{f(b * -1.1 * R)},{f(-0.4 * R)} {f(b * -0.95 * R)},{f(-0.75 * R)} {f(b * -0.55 * R)},{f(-0.9 * R)} Z',
                      hair, ow))
    elif style == 'bob':
        g.append(path(f'M{f(-1.08 * R)},{f(-0.3 * R)} C{f(-1.25 * R)},{f(-1.4 * R)} {f(1.25 * R)},{f(-1.4 * R)} {f(1.08 * R)},{f(-0.3 * R)} '
                      f'L{f(1.1 * R)},{f(0.75 * R)} C{f(0.5 * R)},{f(0.95 * R)} {f(-0.5 * R)},{f(0.95 * R)} {f(-1.1 * R)},{f(0.75 * R)} Z', hair, ow))
    elif style == 'ponytail':
        g.append(ellipse(-fc * 1.05 * R, -0.25 * R, 0.42 * R, 0.62 * R, hair, ow, extra=f'transform="rotate({-25 * fc} {f(-fc * 1.05 * R)} {f(-0.25 * R)})"'))
    elif style == 'bun':
        g.append(circle(0, -1.12 * R, 0.42 * R, hair, ow))
    # ear on the back side
    g.append(circle(-fc * 0.93 * R, 0.08 * R, 0.19 * R, shade(skin, -0.06), ow))
    # face
    g.append(ellipse(0, 0, 0.96 * R, R, skin, ow))
    # cheek shade on the back side
    g.append(f'<clipPath id="hc_{uid}"><ellipse cx="0" cy="0" rx="{f(0.96 * R)}" ry="{f(R)}"/></clipPath>'
             f'<ellipse cx="{f(-fc * 0.95 * R)}" cy="{f(0.15 * R)}" rx="{f(0.45 * R)}" ry="{f(1.1 * R)}" fill="{shade(skin, -0.12)}" opacity="0.6" clip-path="url(#hc_{uid})"/>')
    if L.get('beard'):
        g.append(path(f'M{f(-0.9 * R)},{f(0.15 * R)} C{f(-0.8 * R)},{f(1.15 * R)} {f(0.8 * R)},{f(1.15 * R)} {f(0.9 * R)},{f(0.15 * R)} '
                      f'C{f(0.5 * R)},{f(0.55 * R)} {f(-0.5 * R)},{f(0.55 * R)} {f(-0.9 * R)},{f(0.15 * R)} Z', hair, ow * 0.8))
    # hair cap
    cap = _hair_cap(R, style, fc)
    if cap == 'CURLY':
        for i in range(9):
            a = math.pi * (1.05 + i / 8 * 0.9)
            g.append(circle(math.cos(a) * 0.86 * R, math.sin(a) * 0.86 * R - 0.1 * R, 0.34 * R, hair, ow))
        g.append(ellipse(0, -0.62 * R, 0.8 * R, 0.4 * R, hair, 0))
    elif cap:
        g.append(path(cap, hair, ow))
    # features shift a little toward facing (3/4 turn)
    fx = fc * 0.13 * R
    eyes = E.get('eyes', 'open')
    blink_on = E.get('blink', True)
    if blink_on and eyes != 'closed':
        ph = (t + rnd(seed) * 3.0) % (2.6 + rnd(seed + 1) * 1.8)
        if ph < 0.11:
            eyes = 'closed'
    er = (0.27 if eyes == 'wide' else 0.23) * R
    pr = er * (0.46 * E.get('pupil', 1.0) if eyes != 'wide' else 0.34 * E.get('pupil', 1.0) / 0.6)
    lx, ly = (look_at if look_at else (fc * 0.35, 0.05))
    ey = -0.06 * R
    for sgn in (-1, 1):
        ex = fx + sgn * 0.34 * R
        if eyes == 'closed':
            g.append(path(f'M{f(ex - er)},{f(ey)} Q{f(ex)},{f(ey + er * 0.7)} {f(ex + er)},{f(ey)}', 'none', ow * 0.9))
        else:
            g.append(circle(ex, ey, er, '#ffffff', ow * 0.85))
            if L.get('lashes'):
                ox = ex + sgn * er * 0.78
                g.append(line((ox, ey - er * 0.62), (ox + sgn * er * 0.42, ey - er * 0.95), ow * 0.7))
            g.append(circle(ex + lx * er * 0.42, ey + ly * er * 0.42, pr, INK, 0))
            if eyes == 'squint':
                g.append(path(f'M{f(ex - er * 1.1)},{f(ey - er * 0.15)} L{f(ex + er * 1.1)},{f(ey - er * 0.15)} '
                              f'L{f(ex + er * 1.1)},{f(ey - er * 1.3)} L{f(ex - er * 1.1)},{f(ey - er * 1.3)} Z', skin, 0))
                g.append(line((ex - er * 1.0, ey - er * 0.15), (ex + er * 1.0, ey - er * 0.15), ow * 0.9))
    # brows
    bw = 0.13 * R
    by = ey - er - 0.13 * R
    brows = E.get('brows', 'neutral')
    for sgn in (-1, 1):
        ex = fx + sgn * 0.34 * R
        inner, outer = (ex - sgn * 0.17 * R, ex + sgn * 0.17 * R)
        iy = oy = by
        if brows == 'worried':
            iy, oy = by - 0.14 * R, by + 0.02 * R
        elif brows == 'angry':
            iy, oy = by + 0.1 * R, by - 0.08 * R
        elif brows == 'raised':
            iy = oy = by - 0.12 * R
        g.append(line((inner, iy), (outer, oy), bw, shade(hair, -0.3)))
    # nose (small hook toward facing)
    nx = fx + fc * 0.05 * R
    g.append(path(f'M{f(nx)},{f(0.10 * R)} Q{f(nx + fc * 0.16 * R)},{f(0.24 * R)} {f(nx - fc * 0.02 * R)},{f(0.30 * R)}', 'none', ow * 0.75))
    # mouth
    mouth = E.get('mouth', 'flat')
    if mouth == 'talk':
        mouth = ['o', 'open', 'flat', 'open'][int(t * 9) % 4]
    mx, my = fx + fc * 0.02 * R, 0.52 * R
    dark, tongue = '#4a1518', '#d0525c'
    if mouth == 'flat':
        g.append(line((mx - 0.16 * R, my), (mx + 0.16 * R, my), ow * 0.8))
    elif mouth == 'smile':
        g.append(path(f'M{f(mx - 0.2 * R)},{f(my - 0.04 * R)} Q{f(mx)},{f(my + 0.16 * R)} {f(mx + 0.2 * R)},{f(my - 0.04 * R)}', 'none', ow * 0.8))
    elif mouth == 'grin':
        g.append(path(f'M{f(mx - 0.24 * R)},{f(my - 0.06 * R)} Q{f(mx)},{f(my + 0.32 * R)} {f(mx + 0.24 * R)},{f(my - 0.06 * R)} Z', '#ffffff', ow * 0.75))
    elif mouth == 'frown':
        g.append(path(f'M{f(mx - 0.18 * R)},{f(my + 0.08 * R)} Q{f(mx)},{f(my - 0.1 * R)} {f(mx + 0.18 * R)},{f(my + 0.08 * R)}', 'none', ow * 0.8))
    elif mouth == 'o':
        g.append(ellipse(mx, my + 0.02 * R, 0.1 * R, 0.13 * R, dark, ow * 0.7))
    elif mouth == 'open':
        g.append(ellipse(mx, my + 0.04 * R, 0.17 * R, 0.19 * R, dark, ow * 0.75))
        g.append(ellipse(mx, my + 0.13 * R, 0.1 * R, 0.06 * R, tongue, 0))
    elif mouth == 'scream':
        g.append(f'<clipPath id="mc_{uid}"><ellipse cx="{f(mx)}" cy="{f(my + 0.08 * R)}" rx="{f(0.22 * R)}" ry="{f(0.27 * R)}"/></clipPath>')
        g.append(ellipse(mx, my + 0.08 * R, 0.22 * R, 0.27 * R, dark, 0))
        g.append(f'<rect x="{f(mx - 0.3 * R)}" y="{f(my - 0.22 * R)}" width="{f(0.6 * R)}" height="{f(0.12 * R)}" fill="#fff" clip-path="url(#mc_{uid})"/>')
        g.append(f'<ellipse cx="{f(mx)}" cy="{f(my + 0.3 * R)}" rx="{f(0.14 * R)}" ry="{f(0.09 * R)}" fill="{tongue}" clip-path="url(#mc_{uid})"/>')
        g.append(ellipse(mx, my + 0.08 * R, 0.22 * R, 0.27 * R, 'none', ow * 0.75))
    elif mouth == 'grit':
        g.append(f'<rect x="{f(mx - 0.2 * R)}" y="{f(my - 0.07 * R)}" width="{f(0.4 * R)}" height="{f(0.15 * R)}" rx="{f(0.05 * R)}" fill="#fff" stroke="{INK}" stroke-width="{f(ow * 0.7)}"/>')
        g.append(line((mx - 0.2 * R, my + 0.005 * R), (mx + 0.2 * R, my + 0.005 * R), ow * 0.5))
    if L.get('glasses'):
        for sgn in (-1, 1):
            ex = fx + sgn * 0.34 * R
            g.append(circle(ex, ey, er * 1.25, 'none', ow * 0.7))
        g.append(line((fx - 0.34 * R + er * 1.25, ey), (fx + 0.34 * R - er * 1.25, ey), ow * 0.7))
    if E.get('sweat'):
        sx, sy = -fc * 0.55 * R, -0.55 * R + (t * 60 % 40) * R / 100
        g.append(path(f'M{f(sx)},{f(sy - 0.14 * R)} Q{f(sx + 0.1 * R)},{f(sy + 0.02 * R)} {f(sx)},{f(sy + 0.06 * R)} '
                      f'Q{f(sx - 0.1 * R)},{f(sy + 0.02 * R)} {f(sx)},{f(sy - 0.14 * R)} Z', '#9fe3f5', ow * 0.5))
    o.append(f'<g transform="translate({f(cx)},{f(cy)})">{"".join(g)}</g>')
    return ''.join(o)
