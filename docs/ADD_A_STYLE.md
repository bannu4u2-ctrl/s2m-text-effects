# Add your own style

A style is a folder. No other file has to be changed.

```
styles/my-style/
    style.json
    engine/build.py
```

## 1. `style.json`

```json
{
  "name": "My Style",
  "what": "One or two sentences: what one sees.",
  "good_for": "when to use it",
  "engine": "engine/build.py",
  "needs": ["blender", "gpu"],
  "languages": "any",
  "text": "HELLO", "colors": "gold",
  "seconds": 8, "seconds_range": [5, 20],
  "time": {"start": 20, "picture": 4},
  "settings": [
    {"key": "height", "what": "how high the letters jump", "default": 1, "min": 0, "max": 3},
    {"key": "ground", "what": "what they land on", "default": "none", "options": ["none", "water"]}
  ]
}
```

`needs` may hold `blender`, `gpu` and `browser`. `time` is in seconds: the start, and one Full HD picture; it is used for the estimate.

## 2. `engine/build.py`

```python
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "core"))
import engine

job = engine.Job(__file__, seconds=(5, 20), default=8)
# job.T["lines"], job.W, job.H, job.font, job.set (settings), job.studio, job.frames

if not job.test:
    job.python("sound.py", job.title, os.path.join(job.out, "raw.wav"))
    job.sound(os.path.join(job.out, "raw.wav"))          # or job.sound(None) for a silent style

job.pictures(lambda missing: job.blender("scene.py", job.title, job.raw, ",".join(map(str, missing))))
job.finish(lambda n: my_finish(job.pic(n), job.pic(n, job.done)))
```

`scene.py` runs inside Blender. At its start and end:

```python
import os, sys
sys.path.insert(0, os.environ["S2M_CORE"])
import in_blender
...
in_blender.use_gpu(scene)
if not studio: in_blender.no_background(scene)
...
# write to a temporary name first, so that a half-written picture never counts as finished
scene.render.filepath = os.path.join(out, "new.png")
bpy.ops.render.render(write_still=True)
os.replace(scene.render.filepath, os.path.join(out, "f_%04d.png" % n))
print("frame", n, flush=True)
```

Things that belong to a room of its own (walls, floor, sky) get `visible_camera = studio`.
Glow or flashes after rendering: `alpha.read`, `alpha.light`, `alpha.write`.

## 3. Try it

```
python s2m.py styles my-style
python tests/test_styles.py my-style
python s2m.py make --style my-style --text "HELLO" --draft --out out/try
python docs/make_styles.py
```

A style is ready when

- one word, three long words and a Telugu word all fit and can be read, in a wide and a tall picture (or `limits` says what does not work),
- the edges are clean over a dark and over a bright ground,
- nothing flickers and the ending is calm,
- the time in `style.json` is measured, not guessed,
- it holds no personal data and nothing without a free licence.
