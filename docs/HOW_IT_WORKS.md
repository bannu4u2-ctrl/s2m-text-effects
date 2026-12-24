# How it works

```
your words ──> s2m.py make ──> styles/NAME/engine/build.py ──> pictures with transparency ──> clip.mov, clip.webm, preview.mp4
                                                                                                      │
your film  ──────────────────────────────────> s2m.py place <───────────────────────────────────────┘ ──> new film
```

## The folders

| Folder | What is in it |
|---|---|
| `s2m.py` | the one command: reads the options, starts a style, checks the result, writes the clips |
| `core/` | what all styles share |
| `styles/NAME/style.json` | name, description, default text and colours, settings with their limits, time needed |
| `styles/NAME/engine/` | the style itself; it starts with `build.py` |
| `styles/_lithocube/` | the engine used by both `contrast-glow` and `white-litho` |
| `skills/`, `.claude-plugin/` | the skill for Claude Code |
| `fonts/` | one free font, the default |
| `tests/` | quick checks |

## `core/`

| File | Task |
|---|---|
| `tools.py` | finds Blender, ffmpeg and the browser |
| `engine.py` | the class `Job`: reads `title.json`, runs Blender until every picture exists, mixes the sound, finishes pictures in parallel |
| `in_blender.py` | runs inside Blender: chooses the graphics card, makes the background empty |
| `alpha.py` | reads and writes pictures with transparency, adds glow and flashes to them |
| `letters.py` | text to letter shapes; Telugu, Hindi and others are shaped by the browser, offline |
| `kit.py` | small modelling kit for Blender: soft shapes, hair, materials |
| `clip.py` | pictures to clips, and the check of the result |
| `place.py` | lays a clip into a film |

## What passes between the parts

`s2m.py` writes one file, `request.json`:

```json
{
  "style": "fur", "size": [1920, 1080], "seconds": 8, "speed": 1,
  "font": null,
  "lines": [{"text": "SOFT WORDS", "lights": ["#ff5a2e", "#1d86e2"]}],
  "settings": {"hair": 1.2},
  "sound": {"mode": "effects"}
}
```

`lights` holds one colour for every word. `"studio": true` asks for the style's own room. The style answers with `done/f_0000.png`, `done/f_0001.png` and so on (30 a second, with transparency) and `audio.wav`. That is the whole agreement, so a style can be made with any program.

Pictures that already exist are kept. That is why a stopped render goes on by itself, and why `--test` pictures are not lost. If the text or a setting changes, `s2m.py` clears the work folder it made and starts afresh.

## Empty background with light in it

An object covers what is behind it; light does not. A glow must brighten the film behind it, but video formats know only colour and cover. `alpha.light()` turns light into the nearest pair of both: exact for the colour, average for the cover. The sum is checked in `tests/test_tools.py`.

In Blender the film is transparent, and the room (walls, sky, lamps) is hidden from the camera only: the metal still mirrors it. Cycles cleans noise from the colours but not from the cover, so `in_blender.no_background()` cleans that as well. Without it, soft and fast edges are grainy.

Just outside every edge the colour goes on although it cannot be seen (`alpha.bleed`). Video formats store colour coarsely, and black there would give dark rims.

## What makes each style

- **Wave Fabric** runs in a hidden browser with WebGL. Thousands of small curved sequins follow layered waves; a picture is the mean of several moments, which gives real motion blur.
- **Contrast Glow, White Litho** (Blender, EEVEE). Letters become cubes; every cube has its own lamp and its own time. `glow_plan.py` works out body and light colours so that the light can be seen.
- **Cube Glow 2D** is calculated with NumPy only: light through a bulging cube, thicker at the rim.
- **Metal Spin, Metal Reveal** (Blender, Cycles). The blocks are copies made by geometry nodes. Which way a block turns is planned beforehand so that no two touch. Flashes appear only where a face really mirrors the lamp.
- **Fur** (Blender, Cycles). Every lock is a chain of points with weight, stiffness and air drag, worked out six times per picture; the other hairs follow their lock. `calm.py` quiets the sparkle of hairs thinner than a pixel.
- **Christmas Greeting** (Blender, Cycles). All figures are modelled by code, the gifts fall with real physics.
