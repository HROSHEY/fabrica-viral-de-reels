#!/usr/bin/env python3
"""Check the puppet in one second: a sheet of poses x expressions (no plan needed).

  python3 preview.py --poses sit,sit_drive,sit_panic,stand --exprs neutral,scared,panic --out /tmp/rig.jpg
  python3 preview.py --look '{"hair_style":"long","shirt":"#2f7f93"}' --facing -1
"""
import argparse, io, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cairosvg
from PIL import Image, ImageDraw
from rig import person, POSES, EXPRS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--poses', default='stand,sit,sit_drive,sit_panic,sit_phone,sit_buckle')
    ap.add_argument('--exprs', default='neutral,scared,panic,determined')
    ap.add_argument('--look', default='{}')
    ap.add_argument('--kid', action='store_true')
    ap.add_argument('--facing', type=int, default=1)
    ap.add_argument('--t', type=float, default=0.5)
    ap.add_argument('--out', default='/tmp/rig_preview.jpg')
    a = ap.parse_args()
    look = json.loads(a.look)
    if a.kid:
        look['kid'] = True
    poses, exprs = a.poses.split(','), a.exprs.split(',')
    cw, ch = 420, 560
    W, H = cw * len(poses), ch * len(exprs)
    body = [f'<rect width="{W}" height="{H}" fill="#e9e2d3"/>']
    for j, e in enumerate(exprs):
        for i, p in enumerate(poses):
            x, y = i * cw + cw / 2, j * ch + ch * 0.62
            if p.startswith('sit'):
                body.append(f'<rect x="{x - 90}" y="{y + 8}" width="180" height="26" rx="10" fill="#3a5a8c" stroke="#1e1b1d" stroke-width="5"/>')
            body.append(person(look, p, e, x - 20 * a.facing, y, 1.0, a.facing, a.t, uid=f'u{i}_{j}'))
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">{"".join(body)}</svg>'
    im = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert('RGB')
    d = ImageDraw.Draw(im)
    for j, e in enumerate(exprs):
        for i, p in enumerate(poses):
            d.text((i * cw + 8, j * ch + 6), f'{p} / {e}', fill=(40, 40, 40))
    im.save(a.out, quality=90)
    print('wrote', a.out, im.size)


if __name__ == '__main__':
    main()
