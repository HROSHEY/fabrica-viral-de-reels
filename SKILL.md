---
name: worstcase-reel
description: Make the viral "how to survive the worst case" cartoon story reel 100% with Claude for $0 (plus your own voice key, or the free Mac voice). A narrator tells a 90-110 s story in 2nd person ("If the oxygen masks drop, don't panic... almost every passenger makes 3 mistakes"), flat 2D cartoon people in a plane cabin / car / room, a dark HUD chip ("04:21 · 36,000 FT"), numbered rule cards ("1. MASK ON YOURSELF FIRST"), pills, a "does the math" panel, big word-by-word captions and a "There was just one problem." cliffhanger into PART 2. Claude writes the story and the plan, draws every character and scene as SVG code, animates poses and camera in code, draws every word in code, makes the music and sound effects in code. No AI image or video model. 1080x1920, 30 fps. Use when asked for "a worst case video", "how to survive video", "the @worstcase.stories1 format", "survival cartoon reel", "a part 1 / part 2 survival story", "the plane oxygen mask video", or "/worstcase-reel".
---

# Worst case reel

The format: @worstcase.stories1 on TikTok posted 33 of these in 44 days (Oct 27 - Dec 9 2026) for 26.2M views,
796K a video. Top: "If the oxygen masks drop" 5.6M, a nuclear flash in class 4.4M, a bear standing up 1.4M.
Every video is a 75-230 s cartoon survival story told by a calm male narrator, ending on a cliffhanger, posted as
"part 1, part 2, part 3".

This skill makes one from a scenario idea (plus an optional app CTA on the end card):
- Claude writes the story in the format's exact structure (below) and turns it into `plan.json`
- `tts.py` speaks it as one take with word timings (ElevenLabs with your key, or the free Mac voice)
- `scenes.py` + `rig.py`: every scene and character is SVG drawn in code (flat colours, thick outlines, one soft shade)
- `engine.py`: poses tween, camera pans/zooms/shake, water rises, the timeline follows the voice word by word
- `overlay.py`: captions, HUD chip, rule cards, pills, name tags, alert box, the math panel, PART 2 end card
- `audio.py`: tense underscore, 25 sound effects and rain, all synthesized; music ducks under the voice
- `make.py`: the one command

## What you need
- Python 3 with numpy, Pillow and cairosvg (`pip install numpy pillow cairosvg`; cairosvg needs cairo: `brew install cairo`)
- ffmpeg
- A voice: `ELEVENLABS_API_KEY` (env or a `.env` next to the plan; about 1,400 characters a video) or
  `"voice": {"provider": "say"}` for the free macOS voice ($0, flatter).
Nothing else. No image or video model, no credits.

## The one command
`S` = this skill's folder. One folder per video: `runs/<name>/plan.json` (copy `S/plan.example.json`).
```
python3 S/scripts/make.py runs/x/plan.json --beats                  # speaks it (cached), prints each beat's start time
python3 S/scripts/make.py runs/x/plan.json --stills 1.5,20,45,80    # 4 frames in 1 s -> runs/x/stills.jpg. LOOK at it.
python3 S/scripts/make.py runs/x/plan.json                          # video.mp4 + cover.jpg + sheet.jpg (~75 s for 97 s on an M4)
python3 S/scripts/make.py runs/x/plan.json --remux                  # only rebuild the sound
python3 S/scripts/side_by_side.py original.mp4 runs/x/video.mp4 --out runs/x/side_by_side.mp4 \
    --left "Viral original" --left-note "5.6M views" --right "Made with Claude" --right-note '$0'
python3 S/scripts/preview.py --poses sit,sit_panic,stand --exprs scared,panic --look '{"hair_style":"long"}'   # rig sheet
```
`examples/car-into-water/` is complete (plan, words.json and voice.mp3 included): it renders with no key.

## 1. Write the story (this is what gets the views)
Read the 4 reference transcripts' structure below and follow it beat for beat. 250-290 words = 95-110 s at the
narrator's ~160 words a minute. Facts must be real survival advice: look up the official guidance (Red Cross, NOAA,
FAA, NPS, published research) before writing, and never invent numbers. If a number isn't sourced, say it in words.

| beat | what is said (their words) | on screen |
|---|---|---|
| Hook (0-9 s) | "If [scenario], don't [instinct]. Without even knowing it, you can still survive, but only if you avoid the three mistakes almost every [passenger/driver/hiker] makes." | the worst moment, faces in panic; pills "DON'T PANIC", "3 MISTAKES"; red dashed circles |
| Setting (9-16 s) | "Altitude, 36,000 feet. Flight from Miami to Seattle. David is flying with his daughter, Lily. She's seven years old." | establishing shot, HUD chip appears, name tags |
| Incident | short sensory fragments: "A loud pop. White mist fills the cabin. Your ears pop. Yellow masks drop." | flash, shake, SFX on each |
| Instinct | "Your first instinct is to [obvious move]. Don't." + why, with a real number | "Don't." gets a red grade or a hard pill; a sepia "what if" shot |
| Rule 1 | "Rule number one, [rule]." then the hero does it right, step by step | rule card `1.` stays on top; close-ups |
| Rule 2 | "Rule number two, [rule]." + a second person doing it WRONG ("The neighbor rips off his mask and yells, 'It's not working.' It is working.") | card `2.`, red pill with the quote, blueprint diagram |
| Rule 3 | "Rule number three, [counter-intuitive fact]." | card `3.`, sepia hypothetical |
| The math | "[Hero] does the math. [3-4 short numbers]. On paper, they only need to [easy thing]." | the dark "THE MATH" panel, rows appear |
| Twist | "There was just one problem." + 2-3 lines of a new threat | music drops out, "PROBLEM" in red, slow push in |
| End | PART 2 end card: "PART 2 / [question]" + "follow so you don't miss it" | black |

Their titles that hit: oxygen masks drop (5.6M), a nuclear flash in class (4.4M), a bear stands up (1.4M), stuck in
an elevator with a superhero (1.1M), autopilot disconnected (1.1M), your angry stepdad (1M), the whole world went
blind (937K). Series do well: part 2 opens on part 1's cliffhanger with a new hook ("If the pilots aren't
responding and a fighter jet is flying next to your plane, don't panic...").

Characters: a named hero + someone to protect (kid, partner, student), ages said out loud ("She's seven years old.").
Use the 2nd person for the instinct ("Your first instinct is to...") and 3rd person for the hero's actions.

## 2. The plan (plan.json)
```json
{
  "title": "If your car goes into the water",
  "voice": {"provider": "elevenlabs", "voice_id": "nPczCjzI2devNBz1zQrb", "speed": 1.06, "stability": 0.42, "style": 0.22},
  "music": {"seed": 7, "bpm": 96, "key": "D", "gain": 0.16},
  "ambience": [{"name": "rain", "from": 9.0, "to": 999, "gain": 0.22}],
  "cover": {"t": 1.6, "title": "If your car goes into the water, don't call 911.", "hl": {"water,": "yellow", "911.": "red"}},
  "cams": {"car_interior": [580, 980, 1.3]},
  "cast": {"rachel": {"name": "Rachel", "tag": "mom · 34", "tag_color": "yellow",
                      "look": {"skin": "#e0ab85", "hair": "#5a2e1c", "hair_style": "long", "shirt": "#2f7f93", "pants": "#2e3d63", "lashes": true}},
           "ben": {"name": "Ben", "tag": "son · 6", "look": {"kid": true, "hair": "#d9a640", "shirt": "#e8833a"}}},
  "end": {"title": "Part 2", "sub": "What's in the water?", "small": "follow so you don't miss it", "dur": 2.6,
          "cta": {"app": "MyApp", "line": "link in bio", "color": "yellow", "icon": "icon.png"}},
  "beats": [ { "say": "...", "shot": "car_interior", ... }, ... ]
}
```
`cta` is optional (an app card on the end card). Everything else per beat:

| key | what it does |
|---|---|
| `say` | the words for this beat (one sentence or less). Beat starts when its first word is spoken. Every beat needs words |
| `shot` | scene name (see the library). Omit = same as the last beat. A new shot = hard cut |
| `set` | scene params, tweened from the last value over `ease` s (default 0.6), or the whole beat with `"set_over": "beat"`, starting at a word with `"set_at": "word"`. `"ease": 0.01` = instant. `"ease_kind": "linear"` |
| `cast` | `{"slot": [who, pose, expr]}` or `{"slot": {"who", "pose", "expr", "x", "y", "s", "fc", "look_at": [dx, dy]}}`. Persists per shot; `null` removes. Pose keys inside a beat: `"pose": [["sit", null], ["sit_phone", "grab"]]` (switches on the word "grab"). Same for expr |
| `cam` | `[cx, cy, zoom]` or `{"from": [...], "to": [...], "dur": s, "ease": "out"}`. World coords, frame = 1080x1920 at zoom 1. Default per shot in `"cams"` |
| `hl` | `{"word": "yellow"|"red"|"green"|"cyan"|"orange"}` caption colours (match the word as spoken, punctuation optional) |
| `pill` | `{"text", "color": red/cyan/yellow/green/orange/white/dark, "outline": true, "at": word, "until": word}` (or a list) |
| `card` | `{"n": 1, "text": "Seatbelt off"}` the paper rule card; stays until replaced or `"card": null` |
| `hud` | the top chip text, stays until changed. `{timer}` counts: `"timer": 0` on a beat starts it, a later `"timer": 40` makes it reach 0:40 there |
| `tag` | a cast id: name tag bottom-left (name + `tag` line from `cast`) |
| `alert` | `{"big": "00:{n}", "small": "until it sinks", "color": "red", "count": [60, 48], "at": word}` terminal box that counts |
| `panel` | `{"title": "the math", "rows": [["time in water", "0:40", "yellow"], ["the bank", "20 ft", "teal", "bank"]]}` (4th = appear on that word). `null` hides |
| `mark` | `{"x", "y", "r", "n": 1, "at": word}` red dashed circle (world coords) with an optional number badge |
| `grade` | `sepia` (the "what if" flashback), `red` (DON'T), `dark`, `cold` |
| `flash`, `shake` | white flash on the cut; camera shake 0-1 (`"shake_hold": true` keeps it) |
| `sfx` | `["impact", {"name": "splash", "at": "splash", "offset": 0.1, "gain": 0.8}]` |
| `pause` | seconds of silence inserted before this beat (a breath on a big visual) |

Sound effects: impact, whoosh, splash, splash_small, bubbles, click, tick, motor, pour, skid, crash, glass, horn,
thunder, pop, card, riser, drop (use on "There was just one problem."), end, beep, alarm, heartbeat, thud, door, wind.
Cards, pills and flashes get their sounds automatically. Ambience: `rain`, `wind`.

## 3. Scenes (scripts/scenes.py)
| scene | what | slots | params |
|---|---|---|---|
| `car_interior` | inside a car, side cutaway, faces right | `driver`, `rear` | water, outside, tilt, sway, window, pour, rain, driving, belt_front, belt_rear |
| `road_night` | road on a canal bank at night, the car drives / falls in | (car) | car_x, truck, fall, splash, swerve, rain |
| `car_water` | the car floating in a canal | `roof_a`, `roof_b`, `swim_a`, `swim_b` (+ heads in the windows) | sink, tilt, window, heads, gator, lights, rain |
| `phone_close` | a hand holding a phone, 911 keypad | | dial, calling, water |
| `buckle_close` | seat belt buckle, thumb presses, belt flies | | press, release, water |
| `diagram_door` | blueprint explainer: water pushing the door, the window = way out | | level, arrows, exit |
| `room` | plain indoor room (kitchen, classroom, office) | `a`, `b`, `c` | wall, floor, window, door, dark |
| `outdoors` | sky, hills, trees, a path | `a`, `b`, `c` | sky (day/dusk/night), ground |
| `black` | black | | |

**A new scenario needs its own scenes. Draw them**: write `def plane_cabin(ctx):` in scenes.py returning SVG, add it
to `SCENES`. Rules that keep the look:
- World is 1080x1920. Keep the subject between y 250 and 1150: captions sit at y 1250, pills at 1470.
- Flat fills, outlines `INK` (#1e1b1d) 4-6 px, one soft darker shade per big shape, no gradients on people.
- Interiors are warm cream (#d8d0bf / #e6dfd0) with darker trim; night is navy (#0a1330-#2c3f6e); water teal.
- Put people in with `ctx.cast('slot', x, y, s, facing)` at the hip point (seated hips sit on the cushion top).
- Anything that moves reads a param: `ctx.p('water', 0)`. Time is `ctx.t`. Text inside a scene: `ctx.label(...)`.
- Reuse `night_sky`, `underwater`, `rain`, `splash`, `car_side` (a side-view sedan), `wave_d` (water surfaces).
- Check it with `--stills` at 3-4 moments before the full render, next to a reference frame.
Good scenes to add for their top topics: `plane_cabin` (seat rows, oxygen masks dropping on a param, windows),
`classroom`, `elevator` (doors + floor counter), `forest_trail` (bear on its hind legs), `bunker`, `street`.

## 4. People (scripts/rig.py)
Look: `skin`, `hair`, `hair_style` (short, long, bob, ponytail, bun, curly, bald), `shirt`, `pants`, `shoes`,
`kid` (bigger head, smaller body), `glasses`, `beard`, `lashes`.
Poses: stand, stand_arms_up, stand_point, stand_scared, walk, run, crouch, kneel, swim, tread, climb, sit,
sit_relaxed, sit_drive, sit_brace, sit_panic, sit_cover, sit_phone, sit_buckle, sit_reach_up, sit_reach_back,
sit_push, sit_switch, sit_hug, sit_wave. Any angle can be overridden: `{"pose": "sit", "sh_f": 120, "el_f": 30}`
(arms relative to the torso: 0 down, 90 forward, 180 up; legs absolute; `lean`, `head`, `dx`, `dy`).
Expressions: neutral, calm, happy, worried, scared, panic, shocked, determined, effort, angry, yell, sad, relieved,
sleep, talk, talk_scared. Blinks, breathing and trembling (scared/panic) are automatic.
`python3 S/scripts/preview.py` renders a pose x expression sheet in a second.

## 5. Check, render, look
1. `--beats`: are the beats the lengths you expect? (a 4 s beat with one static shot is too long: split it)
2. `--stills` on the hook, each rule card, the math panel and the twist. Check: nobody's face under a caption, the
   subject in the top 60%, pills not on top of the subject, every word spelled right.
3. Full render, then look at `sheet.jpg` (1 frame / 3 s) and watch the first 10 s with sound.
4. Cover: `"cover": {"t", "title", "hl"}` = the hook frame with the whole hook as the caption.

## 6. Cost
$0 to render: Python, cairosvg and ffmpeg on your computer, no model calls. The voice is your own ElevenLabs key
(about 1,400 characters for a 95 s story) or the free Mac voice. On an M4 Mac a 97 s video renders in about 75 s.

## Gotchas
- `words.json has N words but the plan says M`: you changed the text; tts.py re-speaks automatically, delete
  words.json if you edited it by hand.
- A pose that tweens from the last beat looks wrong: give the beat a pose key at 0 (`[["sit", null], ...]`) or set
  `"ease": 0.01` on the beat.
- A "what if" (sepia) beat that floods the cabin: the next real beat should set the water back with `"ease": 0.01`.
- Never draw logos, real people, handles or watermarks.

## Files
| file | what it does |
|---|---|
| `scripts/make.py` | plan -> voice -> timeline -> frames on all cores -> sound -> video.mp4, cover.jpg, sheet.jpg |
| `scripts/tts.py` | the narrator as one take with word timings (ElevenLabs or Mac `say`) |
| `scripts/engine.py` | beats, timing, params, cast tweens, camera, grades, the frame renderer |
| `scripts/scenes.py` | the scene library (SVG) |
| `scripts/rig.py` | the cartoon puppet: looks, poses, expressions |
| `scripts/overlay.py` | every word on screen |
| `scripts/audio.py` | music, sound effects, mix |
| `scripts/preview.py` | pose x expression sheet |
| `scripts/side_by_side.py` | the viral original next to yours under one black header |
| `examples/car-into-water/` | the full example: plan, voice, words, cover, sheet |

Fonts: Montserrat and JetBrains Mono, SIL Open Font License (`assets/fonts`).
