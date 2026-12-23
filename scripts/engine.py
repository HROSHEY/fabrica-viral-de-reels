"""Timeline + frame renderer. plan.json + words.json (from tts.py) -> a timeline -> any frame as an RGB image.

The plan is a list of beats. Each beat is one line of narration ("say") and what is on screen while it is said:
the shot (scene), its parameters, who sits in which slot in which pose/expression, the camera move and the overlays.
Beat times come from the voice: a beat starts when its first word starts.
"""
import io, json, math, os, re
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import rig
import scenes
from overlay import Overlay

W, H = 1080, 1920
TOKEN = re.compile(r'\S+')


def ease(k, kind='inout'):
    k = max(0.0, min(1.0, k))
    if kind == 'out':
        return 1 - (1 - k) ** 3
    if kind == 'in':
        return k ** 3
    if kind == 'linear':
        return k
    return k * k * (3 - 2 * k)


def norm_word(w):
    return re.sub(r'[^a-z0-9\']', '', w.lower())


# ------------------------------------------------------------------------------------------------ timeline
def build_timeline(plan, words, audio_dur):
    beats = plan['beats']
    # map words onto beats (tts.py speaks ' '.join(says), so token i of that text = words[i])
    k = 0
    for b in beats:
        toks = TOKEN.findall(b.get('say', ''))
        b['_w'] = list(range(k, k + len(toks)))
        k += len(toks)
    if k != len(words):
        raise SystemExit(f'words.json has {len(words)} words but the plan says {k}: re-run tts (the text changed)')
    tail = plan.get('end', {}).get('gap', 0.45)
    end_dur = plan.get('end', {}).get('dur', 2.6) if plan.get('end') else 0
    for b in beats:
        if not b['_w']:
            raise SystemExit(f'every beat needs words to say (use "pause" for a silent moment): {b}')
    # "pause": seconds of silence inserted in the voice before a beat (a beat to breathe on a big visual)
    shift, shifts = 0.0, []
    for i, b in enumerate(beats):
        p = float(b.get('pause', 0) or 0)
        if p and i:
            w0 = words[b['_w'][0]]
            prev_end = words[beats[i - 1]['_w'][-1]]['end']
            cut = (prev_end + w0['start']) / 2  # in the original voice timeline
            shifts.append((cut, p))
            shift += p
        for wi in b['_w']:
            words[wi]['start'] += shift
            words[wi]['end'] += shift
        b['_s'] = words[b['_w'][0]]['start'] if i else 0.0
        if p and i:
            b['_s'] = words[b['_w'][0]]['start'] - p * 0.85
    voice_end = words[-1]['end'] if words else 0
    t_end_card = voice_end + tail
    total = t_end_card + end_dur
    for i, b in enumerate(beats):
        b['_e'] = beats[i + 1]['_s'] if i + 1 < len(beats) else t_end_card
    # persistent state per shot: params, cast, camera
    shot_state, shot_cast, shot_cam = {}, {}, {}
    runs = {}
    prev_shot = None
    hud = card = panel = None
    timer_keys = []
    for i, b in enumerate(beats):
        shot = b.get('shot', prev_shot or 'black')
        b['shot'] = shot
        if shot != prev_shot:
            runs[i] = b['_s']
            b['_run'] = b['_s']
        else:
            b['_run'] = beats[i - 1]['_run']
        st = dict(shot_state.get(shot, {}))
        b['_pfrom'] = dict(st)
        st.update(b.get('set', {}))
        b['_pto'] = dict(st)
        shot_state[shot] = st
        cast = dict(shot_cast.get(shot, {}))
        b['_cfrom'] = {k_: v for k_, v in cast.items()}
        for slot, v in (b.get('cast') or {}).items():
            if v is None:
                cast.pop(slot, None)
            else:
                cast[slot] = v
        b['_cast'] = cast
        shot_cast[shot] = cast
        # camera
        cam = b.get('cam')
        default = shot_cam.get(shot, [540, 960, 1.0]) if shot == prev_shot else plan.get('cams', {}).get(shot, [540, 960, 1.0])
        if cam is None:
            b['_cam'] = {'from': default, 'to': default}
        elif isinstance(cam, list):
            b['_cam'] = {'from': cam, 'to': cam}
        else:
            b['_cam'] = {'from': cam.get('from', default), 'to': cam.get('to', cam.get('from', default)),
                         'dur': cam.get('dur'), 'ease': cam.get('ease', 'inout')}
        shot_cam[shot] = b['_cam']['to']
        # persistent overlays
        if 'hud' in b:
            hud = b['hud']
        b['_hud'] = hud
        if 'timer' in b:
            timer_keys.append((b['_s'], float(b['timer'])))
        if 'card' in b:
            card = dict(b['card'], _t=b['_s']) if b['card'] else None
        b['_card'] = card
        if 'panel' in b:
            panel = dict(b['panel'], _t=b['_s']) if b['panel'] else None
        b['_panel'] = panel
        prev_shot = shot
    # word anchors -> times (pills, sfx, marks, pose keys)
    for b in beats:
        b['_anchor'] = {}
        for wi in b['_w']:
            nw = norm_word(words[wi]['w'])
            b['_anchor'].setdefault(nw, words[wi]['start'])
    # captions: chunks of words
    caps = build_captions(plan, beats, words)
    tl = dict(plan=plan, beats=beats, words=words, caps=caps, total=total, t_end_card=t_end_card,
              voice_end=voice_end, timer_keys=timer_keys, shifts=shifts, fps=plan.get('fps', 30))
    tl['sfx'] = sfx_events(tl)
    return tl


def anchor_time(b, at, default=None):
    """'at' can be a word of the beat ("splash"), a fraction of the beat (0.5) or seconds after its start ("+0.4")."""
    if at is None:
        return b['_s'] if default is None else default
    if isinstance(at, (int, float)):
        return b['_s'] + (b['_e'] - b['_s']) * at
    if isinstance(at, str) and at.startswith('+'):
        return b['_s'] + float(at[1:])
    nw = norm_word(at)
    if nw in b['_anchor']:
        return b['_anchor'][nw]
    raise SystemExit(f'anchor "{at}" is not a word of the beat: {b.get("say")}')


WEAK = {'the', 'a', 'an', 'to', 'of', 'into', 'and', 'her', 'his', 'in', 'on', 'for', 'with', 'from', 'your', 'is',
        'at', 'by', 'off', 'onto', 'just', 'my', 'their', 'our', 'that', 'it\'s', 'its', 'he', 'she', 'they', 'you'}


def build_captions(plan, beats, words):
    """Phrase chunks (1-2 lines) per beat: break at punctuation or length, never leave a 1-word orphan at the end
    of a beat, and never end a chunk on a weak word (the, a, to, of...)."""
    maxc = plan.get('captions', {}).get('max_chars', 22)
    caps = []
    for b in beats:
        hl = {norm_word(k): v for k, v in (b.get('hl') or {}).items()}
        ws = b['_w']
        chunks, cur = [], []
        for j, wi in enumerate(ws):
            cur.append(wi)
            text = ' '.join(words[x]['w'] for x in cur)
            last = j == len(ws) - 1
            if last:
                chunks.append(cur)
                break
            nxt = words[ws[j + 1]]['w']
            rest = ws[j + 1:]
            rest_len = len(' '.join(words[x]['w'] for x in rest))
            punct = words[wi]['w'][-1] in ',.!?:;'
            if punct and len(text) >= 8 and not (len(rest) == 1 and len(text) + rest_len < maxc + 6):
                chunks.append(cur)
                cur = []
            elif len(text + ' ' + nxt) > maxc:
                if len(rest) == 1 and len(text) + rest_len < maxc + 8:
                    continue  # pull the last word in rather than leave it alone
                if nxt[-1] in ',.!?:;' and len(text + ' ' + nxt) <= maxc + 6:
                    continue  # finish the phrase on its punctuation
                lw = norm_word(words[cur[-1]]['w'])
                if len(cur) > 1 and (lw in WEAK or lw.isdigit()):
                    chunks.append(cur[:-1])
                    cur = cur[-1:]
                else:
                    chunks.append(cur)
                    cur = []
        for ch in chunks:
            if not ch:
                continue
            caps.append(dict(words=[dict(w=words[x]['w'], s=words[x]['start'], e=words[x]['end'],
                                         c=hl.get(norm_word(words[x]['w']))) for x in ch], s=words[ch[0]]['start']))
    for i, c in enumerate(caps):
        c['e'] = caps[i + 1]['s'] if i + 1 < len(caps) else c['words'][-1]['e'] + 0.4
        c['e'] = min(c['e'], c['words'][-1]['e'] + 0.9)
    return caps


def sfx_events(tl):
    ev = []
    for b in tl['beats']:
        for s in b.get('sfx', []):
            if isinstance(s, str):
                s = {'name': s}
            ev.append(dict(name=s['name'], t=anchor_time(b, s.get('at')) + s.get('offset', 0), gain=s.get('gain', 1.0),
                           dur=s.get('dur')))
        if b.get('card') and b.get('card_sfx', True):
            ev.append(dict(name='card', t=b['_s'], gain=0.9))
        if b.get('pill'):
            for p in (b['pill'] if isinstance(b['pill'], list) else [b['pill']]):
                ev.append(dict(name='pop', t=anchor_time(b, p.get('at')), gain=0.6))
        if b.get('flash'):
            ev.append(dict(name='whoosh', t=b['_s'] - 0.15, gain=0.7))
    ev.append(dict(name='end', t=tl['t_end_card'], gain=1.0))
    return sorted(ev, key=lambda e: e['t'])


# ------------------------------------------------------------------------------------------------ frame context
class Ctx:
    def __init__(self, tl, b, t, people):
        self.tl, self.b, self.T = tl, b, t
        self.t = t - b['_run']
        self.bt = t - b['_s']
        self._defs = {}
        self.labels = []
        self.people = people

    def p(self, k, d=None):
        b = self.b
        if k not in b['_pto']:
            return d
        to = b['_pto'][k]
        fr = b['_pfrom'].get(k, d if d is not None else to)
        if not isinstance(to, (int, float)) or isinstance(to, bool) or not isinstance(fr, (int, float)):
            return to
        if k not in b.get('set', {}):
            return to
        over = max(0.01, b.get('ease', 0.6))
        if b.get('set_over') == 'beat':
            over = max(0.05, b['_e'] - b['_s'])
        start = b['_s'] + (b.get('set_delay', 0) or 0)
        if isinstance(b.get('set_at'), str):
            start = anchor_time(b, b['set_at'])
        kk = ease((self.T - start) / over, b.get('ease_kind', 'inout'))
        return fr + (to - fr) * kk

    def defs(self, s):
        key = s[:80]
        self._defs[key] = s

    def _resolve(self, slot):
        v = self.b['_cast'].get(slot)
        if v is None:
            return None
        if isinstance(v, list):
            v = dict(zip(['who', 'pose', 'expr'], v))
        return v

    def _pose_now(self, slot, v):
        """Pose keys inside a beat: "pose": [["sit", 0], ["sit_buckle", "button"]] + tween from the last beat."""
        b = self.b
        pose = v.get('pose', 'sit')
        keys = pose if isinstance(pose, list) and pose and isinstance(pose[0], list) else [[pose, None]]
        cur = rig.resolve_pose(keys[0][0])
        prev = b['_cfrom'].get(slot)
        if prev is not None:
            pv = prev if isinstance(prev, dict) else dict(zip(['who', 'pose', 'expr'], prev))
            pp = pv.get('pose', 'sit')
            if isinstance(pp, list) and pp and isinstance(pp[0], list):
                pp = pp[-1][0]
            if (pv.get('who') == v.get('who')):
                k = ease(self.bt / 0.32)
                cur = rig.lerp_pose(rig.resolve_pose(pp), cur, k)
        for (pname, at) in keys[1:]:
            ta = anchor_time(b, at)
            k = ease((self.T - ta) / 0.3)
            if k > 0:
                cur = rig.lerp_pose(cur, rig.resolve_pose(pname), k)
        return cur

    def _expr_now(self, v):
        e = v.get('expr', 'neutral')
        if isinstance(e, list) and e and isinstance(e[0], list):
            cur = e[0][0]
            for name, at in e[1:]:
                if self.T >= anchor_time(self.b, at):
                    cur = name
            return cur
        return e

    def cast(self, slot, x, y, s=1.0, fc=1):
        v = self._resolve(slot)
        if not v:
            return ''
        who = v['who']
        P = self.people.get(who, {})
        pose = self._pose_now(slot, v)
        expr = self._expr_now(v)
        fc = v.get('fc', fc)
        return rig.person(P.get('look'), pose, expr, x + v.get('x', 0), y + v.get('y', 0), s * v.get('s', 1.0), fc,
                          self.T, uid=f'{who}_{slot}', look_at=v.get('look_at'))

    def head(self, who, x, y, s=1.0, fc=1):
        if who.startswith('@'):
            v = self._resolve(who[1:])
            if not v:
                return ''
            who, expr = v['who'], self._expr_now(v)
        else:
            expr = 'scared'
        P = self.people.get(who, {})
        L = dict(rig.DEFAULT_LOOK)
        L.update(P.get('look') or {})
        R = (66 if L.get('kid') else 60) * s
        return rig._head(L, rig.resolve_expr(expr), (x, y), R, fc, self.T, sum(map(ord, who)), max(3, 5.2 * s), f'h_{who}')

    def label(self, x, y, text, size=40, color='#7fd6e6', font='mono', anchor='mm', rot=0, around=None, alpha=1.0):
        if around and rot:
            a = math.radians(rot)
            dx, dy = x - around[0], y - around[1]
            x, y = around[0] + dx * math.cos(a) - dy * math.sin(a), around[1] + dx * math.sin(a) + dy * math.cos(a)
        self.labels.append(dict(x=x, y=y, text=text, size=size, color=color, font=font, anchor=anchor, rot=rot, alpha=alpha))


# ------------------------------------------------------------------------------------------------ renderer
class Renderer:
    def __init__(self, tl, skill_dir):
        self.tl = tl
        self.ov = Overlay(tl, skill_dir)
        self.people = tl['plan'].get('cast', {})
        self._starts = [b['_s'] for b in tl['beats']]

    def beat_at(self, t):
        i = 0
        for j, s in enumerate(self._starts):
            if s <= t + 1e-6:
                i = j
        return i, self.tl['beats'][i]

    def camera(self, b, t):
        c = b['_cam']
        dur = c.get('dur') or max(0.05, b['_e'] - b['_s'])
        k = ease((t - b['_s']) / dur, c.get('ease', 'inout'))
        fr, to = c['from'], c['to']
        cx, cy, z = [fr[i] + (to[i] - fr[i]) * k for i in range(3)]
        # shake
        sh = b.get('shake', 0)
        if sh:
            hold = b.get('shake_hold', False)
            amp = sh * (1.0 if hold else max(0, 1 - (t - b['_s']) / 0.5)) * 22
            cx += math.sin(t * 61) * amp + math.sin(t * 37) * amp * 0.5
            cy += math.cos(t * 53) * amp
        return cx, cy, z

    def svg_frame(self, t):
        i, b = self.beat_at(t)
        if t >= self.tl['t_end_card'] and self.tl['plan'].get('end'):
            b = dict(b, shot='black')
        ctx = Ctx(self.tl, b, t, self.people)
        draw = scenes.SCENES[b['shot']]
        body = draw(ctx)
        cx, cy, z = self.camera(b, t)
        marks = ''
        m = b.get('mark')
        if m:
            k = ease((t - anchor_time(b, m.get('at'))) / 0.35, 'out')
            if k > 0:
                r = m.get('r', 110) * (0.7 + 0.3 * k)
                col = m.get('color', '#ff3b30')
                marks = (f'<g opacity="{k:.2f}"><circle cx="{m["x"]}" cy="{m["y"]}" r="{r:.1f}" fill="none" stroke="{col}" '
                         f'stroke-width="7" stroke-dasharray="22 14" transform="rotate({t * 40:.1f},{m["x"]},{m["y"]})"/>')
                if m.get('n'):
                    bx, by = m['x'] + r * 0.72, m['y'] - r * 0.72
                    marks += f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="30" fill="{col}" stroke="#1e1b1d" stroke-width="4"/>'
                    ctx.label(bx, by + 1, str(m['n']), 34, '#ffffff', 'bold')
                marks += '</g>'
        defs = ''.join(ctx._defs.values())
        tr = f'translate({W / 2:.1f},{H / 2:.1f}) scale({z:.4f}) translate({-cx:.1f},{-cy:.1f})'
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
               f'<defs>{defs}</defs><rect width="{W}" height="{H}" fill="#000"/><g transform="{tr}">{body}{marks}</g></svg>')
        return svg, ctx, b, (cx, cy, z)

    def frame(self, t):
        svg, ctx, b, cam = self.svg_frame(t)
        img = raster(svg)
        img = self.grade(img, b, t)
        img = self.ov.draw(img, t, b, ctx.labels, cam)
        return img

    def grade(self, arr, b, t):
        g = b.get('grade')
        a = arr.astype(np.float32)
        if g == 'sepia':
            gray = a @ np.array([0.30, 0.59, 0.11], np.float32)
            a = np.stack([gray * 1.0 + 18, gray * 0.95 + 12, gray * 0.66], -1)
        elif g == 'red':
            a = a * np.array([1.0, 0.55, 0.55], np.float32) + np.array([40, 0, 0], np.float32)
        elif g == 'dark':
            a = a * 0.55
        elif g == 'cold':
            a = a * np.array([0.8, 0.92, 1.08], np.float32)
        if b.get('flash'):
            k = 1 - (t - b['_s']) / 0.28
            if k > 0:
                a = a + (255 - a) * k * 0.85
        a *= VIG
        return np.clip(a, 0, 255).astype(np.uint8)


def _vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
    v = 1 - np.clip(d - 0.55, 0, 1) * 0.42
    return v[..., None]


VIG = _vignette()


def raster(svg):
    from cairosvg.parser import Tree
    from cairosvg.surface import PNGSurface
    tree = Tree(bytestring=svg.encode())
    s = PNGSurface(tree, io.BytesIO(), 96)
    s.cairo.flush()
    st = s.cairo.get_stride()
    a = np.frombuffer(s.cairo.get_data(), np.uint8).reshape(H, st // 4, 4)[:, :W, :3]
    return a[..., ::-1].copy()
