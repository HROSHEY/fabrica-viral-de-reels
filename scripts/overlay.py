"""Every word on screen, drawn in code (never by an image model, so it never misspells):
karaoke captions, the HUD chip, the numbered rule card, pills, name tags, the alert box, the "does the math" panel,
scene labels and the PART 2 end card. Positions and sizes are in LAY (1080x1920), override per plan with "layout".
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
LAY = dict(
    cap_y=1250, cap_size=86, cap_line=96, cap_width=940,
    hud_y=128, hud_size=33,
    card_x=96, card_y=222, card_size=46,
    pill_y=1468, pill_size=34,
    tag_x=92, tag_y=1440,
    alert_y=1500,
    panel_y=230,
)
COLORS = {
    'yellow': (255, 210, 31), 'red': (255, 59, 48), 'green': (61, 220, 132), 'cyan': (91, 208, 230),
    'orange': (255, 150, 40), 'white': (255, 255, 255), 'teal': (127, 214, 230), 'pink': (255, 120, 170),
}
PILL = {  # fill, text
    'red': ((214, 38, 48), (255, 255, 255)), 'cyan': ((91, 208, 230), (12, 22, 30)), 'yellow': ((246, 200, 40), (20, 16, 8)),
    'green': ((61, 220, 132), (8, 26, 16)), 'orange': ((255, 150, 40), (24, 12, 2)), 'white': ((245, 245, 245), (20, 20, 20)),
    'dark': ((22, 24, 30), (240, 240, 240)),
}


def col(c, default=(255, 255, 255)):
    if c is None:
        return default
    if isinstance(c, (list, tuple)):
        return tuple(c)
    if c.startswith('#'):
        h = c.lstrip('#')
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    return COLORS.get(c, default)


def ease_out(k):
    k = max(0.0, min(1.0, k))
    return 1 - (1 - k) ** 3


def back_out(k):
    k = max(0.0, min(1.0, k))
    c = 1.9
    return 1 + (c + 1) * (k - 1) ** 3 + c * (k - 1) ** 2


class Overlay:
    def __init__(self, tl, skill_dir):
        self.tl = tl
        self.L = dict(LAY)
        self.L.update(tl['plan'].get('layout', {}))
        fd = os.path.join(skill_dir, 'assets', 'fonts')
        self.fp = dict(black=os.path.join(fd, 'Montserrat-Black.ttf'), bold=os.path.join(fd, 'Montserrat-ExtraBold.ttf'),
                       mono=os.path.join(fd, 'JetBrainsMono.ttf'))
        self._f = {}

    def font(self, kind, size, var=None):
        key = (kind, int(size), var)
        if key not in self._f:
            f = ImageFont.truetype(self.fp[kind], int(size))
            if kind == 'mono':
                try:
                    f.set_variation_by_name(var or 'Bold')
                except Exception:
                    pass
            self._f[key] = f
        return self._f[key]

    # -------------------------------------------------------------------------------------------- main
    def draw(self, arr, t, b, labels, cam):
        img = Image.fromarray(arr).convert('RGBA')
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        tl = self.tl
        end = tl['plan'].get('end')
        if end and t >= tl['t_end_card']:
            self._lay = lay
            self.end_card(d, t - tl['t_end_card'], end)
            img.alpha_composite(lay)
            return np.asarray(img.convert('RGB'))
        self.labels(lay, labels, cam)
        if b.get('_hud'):
            self.hud(d, b['_hud'], t)
        if b.get('_card') and not b.get('hide_card'):
            self.card(lay, b['_card'], t)
        if b.get('_panel'):
            self.panel(d, b['_panel'], t, b)
        if b.get('tag'):
            self.tag(d, b, t)
        if b.get('alert'):
            self.alert(d, b, t)
        if b.get('pill'):
            for p in (b['pill'] if isinstance(b['pill'], list) else [b['pill']]):
                self.pill(lay, p, b, t)
        img.alpha_composite(lay)
        self.captions(img, t)
        return np.asarray(img.convert('RGB'))

    # -------------------------------------------------------------------------------------------- captions
    def captions(self, img, t):
        cap = None
        for c in self.tl['caps']:
            if c['s'] - 0.02 <= t < c['e']:
                cap = c
        cv = self.tl['plan'].get('cover') or {}
        if getattr(self, 'force_spoken', False) and cv.get('title'):
            hl = {k.lower().strip('.,!?'): v for k, v in (cv.get('hl') or {}).items()}
            cap = dict(s=t - 1, e=t + 1, words=[dict(w=w, s=0, e=0, c=hl.get(w.lower().strip('.,!?'))) for w in cv['title'].split()])
        if not cap:
            return
        L = self.L
        f = self.font('black', L['cap_size'])
        words = [dict(w, up=w['w'].upper()) for w in cap['words']]
        space = f.getlength(' ')
        lines, cur, cw = [], [], 0
        for w in words:
            wl = f.getlength(w['up'])
            if cur and cw + space + wl > L['cap_width']:
                lines.append(cur)
                cur, cw = [], 0
            cur.append(dict(w, wl=wl))
            cw += (space if len(cur) > 1 else 0) + wl
        if cur:
            lines.append(cur)
        y0 = L['cap_y'] - (len(lines) - 1) * L['cap_line'] / 2
        box = (0, int(y0 - L['cap_line']), W, int(y0 + len(lines) * L['cap_line'] + 20))
        lay = Image.new('RGBA', (W, box[3] - box[1]), (0, 0, 0, 0))
        sh = Image.new('RGBA', lay.size, (0, 0, 0, 0))
        d, ds = ImageDraw.Draw(lay), ImageDraw.Draw(sh)
        fade = ease_out((t - cap['s'] + 0.02) / 0.1)
        for li, ln in enumerate(lines):
            tw = sum(w['wl'] for w in ln) + space * (len(ln) - 1)
            x = (W - tw) / 2
            y = y0 + li * L['cap_line'] - box[1]
            for w in ln:
                spoken = getattr(self, 'force_spoken', False) or t >= w['s'] - 0.03
                if spoken:
                    c = col(w['c']) if w['c'] else (255, 255, 255)
                    a = 255
                else:
                    c, a = (150, 150, 150), 150
                a = int(a * fade)
                ds.text((x, y + 7), w['up'], font=f, fill=(0, 0, 0, int(200 * fade)), anchor='ls')
                d.text((x, y), w['up'], font=f, fill=c + (a,), anchor='ls', stroke_width=3, stroke_fill=(20, 18, 20, int(a * 0.6)))
                x += w['wl'] + space
        sh = sh.filter(ImageFilter.GaussianBlur(7))
        img.alpha_composite(sh, (0, box[1]))
        img.alpha_composite(lay, (0, box[1]))

    # -------------------------------------------------------------------------------------------- HUD chip
    def hud(self, d, text, t):
        tl = self.tl
        if '{timer}' in text:
            v = 0.0
            ks = tl['timer_keys']
            for i, (kt, kv) in enumerate(ks):
                if t >= kt:
                    nxt = ks[i + 1] if i + 1 < len(ks) else None
                    if nxt:
                        rate = (nxt[1] - kv) / max(0.01, nxt[0] - kt)
                        v = kv + rate * (t - kt)
                        v = min(v, nxt[1])
                    else:
                        v = kv + (t - kt)
            s = int(max(0, v))
            text = text.replace('{timer}', f'{s // 60:02d}:{s % 60:02d}')
        f = self.font('mono', self.L['hud_size'], 'Medium')
        sp = 3
        tw = sum(f.getlength(ch) + sp for ch in text) - sp
        cx, cy = W / 2, self.L['hud_y']
        pw, ph = tw + 64, 66
        d.rounded_rectangle((cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2), 12, fill=(16, 20, 26, 228), outline=(52, 62, 74, 255), width=2)
        x = cx - tw / 2
        for ch in text:
            d.text((x, cy + 1), ch, font=f, fill=(127, 214, 230, 255), anchor='lm')
            x += f.getlength(ch) + sp

    # -------------------------------------------------------------------------------------------- rule card
    def card(self, lay, c, t):
        k = back_out((t - c['_t']) / 0.32)
        if k <= 0:
            return
        L = self.L
        f = self.font('bold', L['card_size'])
        n = f"{c['n']}." if c.get('n') is not None else ''
        txt = c['text'].upper()
        nw = f.getlength(n + ' ') if n else 0
        tw = nw + f.getlength(txt)
        cw, ch = int(tw + 64), 92
        im = Image.new('RGBA', (cw + 40, ch + 40), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        dd.rounded_rectangle((24, 28, 24 + cw, 28 + ch), 4, fill=(0, 0, 0, 90))
        dd.rounded_rectangle((20, 20, 20 + cw, 20 + ch), 4, fill=(241, 234, 214, 255))
        if n:
            dd.text((52, 20 + ch / 2 + 2), n, font=f, fill=(214, 38, 48, 255), anchor='lm')
        dd.text((52 + nw, 20 + ch / 2 + 2), txt, font=f, fill=(28, 26, 28, 255), anchor='lm')
        im = im.filter(ImageFilter.GaussianBlur(0.4))
        rot = c.get('rot', 2.2)
        sc = 0.6 + 0.4 * k
        im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.LANCZOS).rotate(rot * (1 + (1 - k) * 3), resample=Image.BICUBIC, expand=True)
        x = int((W - im.width) / 2) if c.get('center', True) else L['card_x']
        y = int(L['card_y'] + 10 - im.height / 2 + (1 - min(1, k)) * -40)
        a = im.split()[3].point(lambda v: int(v * min(1, k)))
        im.putalpha(a)
        lay.alpha_composite(im, (max(0, x), max(0, y)))

    # -------------------------------------------------------------------------------------------- pills
    def pill(self, lay, p, b, t):
        from engine import anchor_time
        ta = anchor_time(b, p.get('at'))
        if t < ta:
            return
        until = p.get('until')
        if until is not None and t > anchor_time(b, until):
            return
        k = back_out((t - ta) / 0.26)
        L = self.L
        f = self.font('bold', L['pill_size'])
        txt = p['text'].upper()
        style = p.get('color', 'red')
        outline = p.get('outline', False)
        fill, tc = PILL.get(style, PILL['red'])
        tw = f.getlength(txt)
        pw, ph = int(tw + 56), 66
        im = Image.new('RGBA', (pw + 8, ph + 8), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        if outline:
            dd.rounded_rectangle((4, 4, 4 + pw, 4 + ph), ph // 2, fill=(14, 16, 20, 220), outline=fill + (255,), width=4)
            tc = fill
        else:
            dd.rounded_rectangle((4, 4, 4 + pw, 4 + ph), ph // 2, fill=fill + (255,))
        dd.text((4 + pw / 2, 4 + ph / 2 + 1), txt, font=f, fill=tuple(tc) + (255,), anchor='mm')
        sc = max(0.05, 0.55 + 0.45 * k)
        im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.LANCZOS)
        y = p.get('y', L['pill_y'])
        lay.alpha_composite(im, (int(W / 2 - im.width / 2 + p.get('dx', 0)), int(y - im.height / 2)))

    # -------------------------------------------------------------------------------------------- name tag
    def tag(self, d, b, t):
        who = b['tag']
        P = self.tl['plan'].get('cast', {}).get(who, {})
        k = ease_out((t - b['_s']) / 0.3)
        L = self.L
        x = L['tag_x'] - 30 * (1 - k)
        y = L['tag_y']
        a = int(255 * k)
        bar = col(P.get('tag_color', 'teal'))
        d.rectangle((x, y - 46, x + 7, y + 46), fill=bar + (a,))
        f1, f2 = self.font('black', 58), self.font('mono', 28, 'Bold')
        d.text((x + 28, y - 8), P.get('name', who).upper(), font=f1, fill=(255, 255, 255, a), anchor='ls',
               stroke_width=2, stroke_fill=(20, 18, 20, int(a * 0.5)))
        sub = P.get('tag', '')
        xx = x + 30
        for ch in sub.upper():
            d.text((xx, y + 30), ch, font=f2, fill=bar + (a,), anchor='ls')
            xx += f2.getlength(ch) + 4

    # -------------------------------------------------------------------------------------------- alert box
    def alert(self, d, b, t):
        from engine import anchor_time
        al = b['alert']
        ta = anchor_time(b, al.get('at'))
        if t < ta:
            return
        k = ease_out((t - ta) / 0.25)
        c = col(al.get('color', 'red'))
        big = al.get('big', '')
        if 'count' in al:
            c0, c1 = al['count']
            span = max(0.1, b['_e'] - ta)
            v = c0 + (c1 - c0) * min(1, (t - ta) / span)
            v = int(round(v))
            big = big.replace('{n}', f'{v:02d}')
        fb = self.font('mono', 70, 'Bold')
        fs = self.font('mono', 22, 'Medium')
        small = al.get('small', '').upper()
        bw = max(fb.getlength(big), sum(fs.getlength(ch) + 4 for ch in small)) + 70
        bh = 150 if small else 110
        cx, cy = W / 2, self.L['alert_y']
        a = int(255 * k)
        blink = 1.0 if al.get('blink') is None or int(t * 3) % 2 == 0 else 0.6
        d.rounded_rectangle((cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2), 14, fill=(14, 16, 20, int(230 * k)),
                            outline=c + (int(a * blink),), width=4)
        d.text((cx, cy - (18 if small else 0)), big, font=fb, fill=c + (a,), anchor='mm')
        if small:
            tw = sum(fs.getlength(ch) + 4 for ch in small) - 4
            x = cx - tw / 2
            for ch in small:
                d.text((x, cy + 46), ch, font=fs, fill=c + (int(a * 0.8),), anchor='lm')
                x += fs.getlength(ch) + 4

    # -------------------------------------------------------------------------------------------- panel
    def panel(self, d, p, t, b):
        k = ease_out((t - p['_t']) / 0.3)
        rows = p.get('rows', [])
        title = p.get('title', 'THE MATH').upper()
        f1, f2 = self.font('mono', 22, 'Bold'), self.font('mono', 31, 'Bold')
        x0, x1 = 96, W - 96
        y0 = self.L['panel_y']
        rh = 58
        hgt = 80 + rh * len(rows)
        a = int(255 * k)
        d.rounded_rectangle((x0, y0, x1, y0 + hgt), 14, fill=(14, 18, 24, int(232 * k)), outline=(56, 66, 78, a), width=2)
        xx = x0 + 34
        for ch in title:
            d.text((xx, y0 + 40), ch, font=f1, fill=(127, 214, 230, a), anchor='lm')
            xx += f1.getlength(ch) + 7
        # rows appear one by one: row i shows at its own 'at' (a word of the beat that added it) or immediately
        for i, r in enumerate(rows):
            lab, val = r[0], r[1]
            c = col(r[2] if len(r) > 2 else 'teal')
            ra = a
            if len(r) > 3:
                from engine import anchor_time
                try:
                    ta = anchor_time(b, r[3])
                except SystemExit:
                    ta = -1
                ra = int(a * ease_out((t - ta) / 0.25))
            if ra <= 0:
                continue
            y = y0 + 96 + i * rh
            d.text((x0 + 34, y), lab.upper(), font=f2, fill=(235, 238, 242, ra), anchor='lm')
            d.text((x1 - 34, y), val.upper(), font=f2, fill=c + (ra,), anchor='rm')

    # -------------------------------------------------------------------------------------------- scene labels
    def labels(self, lay, labels, cam):
        if not labels:
            return
        cx, cy, z = cam
        for lb in labels:
            sx = (lb['x'] - cx) * z + W / 2
            sy = (lb['y'] - cy) * z + H / 2
            size = lb['size'] * z
            kind = {'mono': 'mono', 'bold': 'bold', 'black': 'black'}.get(lb['font'], 'mono')
            f = self.font(kind, size, 'Bold' if kind == 'mono' else None)
            c = col(lb['color'])
            a = int(255 * lb.get('alpha', 1.0))
            if a <= 0:
                continue
            if lb.get('rot'):
                tw = int(f.getlength(lb['text']) + 20)
                th = int(size * 1.6)
                im = Image.new('RGBA', (tw, th), (0, 0, 0, 0))
                ImageDraw.Draw(im).text((tw / 2, th / 2), lb['text'], font=f, fill=c + (a,), anchor='mm')
                im = im.rotate(-lb['rot'], resample=Image.BICUBIC, expand=True)
                lay.alpha_composite(im, (int(sx - im.width / 2), int(sy - im.height / 2)))
            else:
                ImageDraw.Draw(lay).text((sx, sy), lb['text'], font=f, fill=c + (a,), anchor=lb.get('anchor', 'mm'))

    # -------------------------------------------------------------------------------------------- end card
    def end_card(self, d, te, end):
        d.rectangle((0, 0, W, H), fill=(0, 0, 0, 255))
        k1 = back_out(te / 0.35)
        k2 = ease_out((te - 0.35) / 0.3)
        k3 = ease_out((te - 0.7) / 0.3)
        f1 = self.font('black', int(130 * max(0.2, k1)))
        d.text((W / 2, 880), end.get('title', 'PART 2').upper(), font=f1, fill=(255, 255, 255, int(255 * min(1, k1))), anchor='mm')
        f2 = self.font('black', 52)
        d.text((W / 2, 990), end.get('sub', '').upper(), font=f2, fill=(255, 255, 255, int(255 * k2)), anchor='mm')
        f3 = self.font('mono', 26, 'Medium')
        d.text((W / 2, 1070), end.get('small', "follow so you don't miss it"), font=f3, fill=(150, 156, 164, int(255 * k3)), anchor='mm')
        cta = end.get('cta')
        if cta:
            # optional app card: icon (png) or a coloured tile with the first letter, the app name and one line
            k4 = back_out((te - 0.9) / 0.35)
            if k4 > 0:
                a = int(255 * min(1, k4))
                acc = col(cta.get('color', 'yellow'))
                fn, fl = self.font('black', 50), self.font('mono', 26, 'Medium')
                name, ln = cta.get('app', 'Your app'), cta.get('line', 'link in bio')
                tw = max(fn.getlength(name), sum(fl.getlength(ch) + 2 for ch in ln))
                cw = int(150 + tw + 60)
                x0, y0 = int(W / 2 - cw / 2), 1250
                d.rounded_rectangle((x0, y0, x0 + cw, y0 + 150), 34, fill=(22, 24, 30, a), outline=acc + (a,), width=4)
                ic = cta.get('icon')
                if ic and os.path.exists(ic):
                    im = Image.open(ic).convert('RGBA').resize((104, 104), Image.LANCZOS)
                    m = Image.new('L', (104, 104), 0)
                    ImageDraw.Draw(m).rounded_rectangle((0, 0, 103, 103), 24, fill=a)
                    self._lay.paste(im, (x0 + 24, y0 + 23), m)
                else:
                    d.rounded_rectangle((x0 + 24, y0 + 23, x0 + 128, y0 + 127), 24, fill=acc + (a,))
                    d.text((x0 + 76, y0 + 77), name[:1].upper(), font=self.font('black', 64), fill=(20, 20, 24, a), anchor='mm')
                d.text((x0 + 152, y0 + 62), name, font=fn, fill=(255, 255, 255, a), anchor='lm')
                x = x0 + 154
                for ch in ln:
                    d.text((x, y0 + 112), ch, font=fl, fill=acc + (a,), anchor='lm')
                    x += fl.getlength(ch) + 2
