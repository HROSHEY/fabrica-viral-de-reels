#!/usr/bin/env python3
"""The one command: plan.json in, finished 1080x1920 30 fps video out.

  python3 make.py runs/x/plan.json --stills 1.5,12,30,60   # the voice (cached) + 4 frames -> runs/x/stills.jpg. LOOK.
  python3 make.py runs/x/plan.json                         # video.mp4, cover.jpg, sheet.jpg (1 frame / 3 s)
  python3 make.py runs/x/plan.json --beats                 # print every beat with its start time (to pick still times)

Options: --workers N (default: CPU count - 1), --crf 18, --until 20 (render only the first 20 s, for a quick check)
"""
import argparse, json, math, os, subprocess, sys, tempfile, time
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, HERE)


def load(plan_path):
    import engine
    plan = json.load(open(plan_path))
    run = os.path.dirname(os.path.abspath(plan_path))
    wj = json.load(open(os.path.join(run, 'words.json')))
    words = [dict(w) for w in wj['words']]
    tl = engine.build_timeline(plan, words, words[-1]['end'])
    return tl


def worker(args):
    plan_path, i0, i1, fps, seg, crf = args
    import engine
    tl = load(plan_path)
    R = engine.Renderer(tl, SKILL)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(fps),
                          '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', str(crf), '-pix_fmt', 'yuv420p', seg],
                         stdin=subprocess.PIPE)
    for i in range(i0, i1):
        p.stdin.write(R.frame(i / fps).tobytes())
    p.stdin.close()
    p.wait()
    return seg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('plan')
    ap.add_argument('--stills', default=None)
    ap.add_argument('--beats', action='store_true')
    ap.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 4) - 1))
    ap.add_argument('--crf', type=int, default=18)
    ap.add_argument('--until', type=float, default=None)
    ap.add_argument('--remux', action='store_true', help='only rebuild the sound and put it on the existing video.mp4')
    a = ap.parse_args()
    run = os.path.dirname(os.path.abspath(a.plan))
    subprocess.run([sys.executable, os.path.join(HERE, 'tts.py'), a.plan], check=True)
    import engine
    from PIL import Image
    tl = load(a.plan)
    fps = tl['fps']
    if a.beats:
        for i, b in enumerate(tl['beats']):
            print(f"{i:2d} {b['_s']:6.2f}-{b['_e']:6.2f} {b['shot']:13s} {b['say']}")
        print(f"end card {tl['t_end_card']:.2f}, total {tl['total']:.2f}")
        return
    if a.stills:
        R = engine.Renderer(tl, SKILL)
        ts = [float(x) for x in a.stills.split(',')]
        ims = []
        for t in ts:
            t0 = time.time()
            ims.append(Image.fromarray(R.frame(t)))
            print(f'  t={t:.2f}s  {time.time() - t0:.2f}s')
        cols = min(4, len(ims))
        rows = math.ceil(len(ims) / cols)
        sw, sh = 540, 960
        sheet = Image.new('RGB', (sw * cols, sh * rows), (0, 0, 0))
        for i, im in enumerate(ims):
            sheet.paste(im.resize((sw, sh), Image.LANCZOS), ((i % cols) * sw, (i // cols) * sh))
        out = os.path.join(run, 'stills.jpg')
        sheet.save(out, quality=88)
        print('wrote', out)
        return
    if a.remux:
        import audio
        wav = os.path.join(run, 'mix.wav')
        audio.build(tl, run, wav)
        out = os.path.join(run, 'video.mp4')
        tmpv = os.path.join(run, '_v.mp4')
        os.replace(out, tmpv)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmpv, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                        '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
        os.remove(tmpv)
        print('new sound on', out)
        return
    total = tl['total'] if a.until is None else min(tl['total'], a.until)
    n = int(math.ceil(total * fps))
    tmp = tempfile.mkdtemp(prefix='wcr_')
    k = a.workers
    step = math.ceil(n / k)
    jobs = [(a.plan, i, min(n, i + step), fps, os.path.join(tmp, f'seg{j:02d}.mp4'), a.crf) for j, i in enumerate(range(0, n, step))]
    t0 = time.time()
    print(f'rendering {n} frames ({total:.1f} s) on {len(jobs)} workers...')
    with Pool(len(jobs)) as pool:
        segs = pool.map(worker, jobs)
    print(f'  frames done in {time.time() - t0:.0f} s')
    lst = os.path.join(tmp, 'list.txt')
    open(lst, 'w').write(''.join(f"file '{s}'\n" for s in segs))
    silent = os.path.join(tmp, 'silent.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', silent], check=True)
    import audio
    wav = os.path.join(run, 'mix.wav')
    audio.build(tl, run, wav)
    out = os.path.join(run, 'video.mp4' if a.until is None else 'preview.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', silent, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
    # cover: the hook frame with its caption fully lit
    R = engine.Renderer(tl, SKILL)
    ct = (tl['plan'].get('cover') or {}).get('t', tl['plan'].get('cover_t', 1.5))
    R.ov.force_spoken = True
    Image.fromarray(R.frame(ct)).save(os.path.join(run, 'cover.jpg'), quality=92)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out, '-vf', 'fps=1/3,scale=270:480,tile=8x4', '-frames:v', '1',
                    os.path.join(run, 'sheet.jpg')], check=True)
    print(f'wrote {out} ({total:.1f} s), cover.jpg, sheet.jpg in {time.time() - t0:.0f} s')


if __name__ == '__main__':
    main()
