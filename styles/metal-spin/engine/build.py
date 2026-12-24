"""Metal Spin, colour blocks. title.json: size, seconds 5-30, speed 0.5-2, font, lines [{text, lights [one colour per word]}].
The first line comes letter by letter, a last line of digits is a phone number that stands at the side."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "core")); sys.dont_write_bytecode = True
import alpha, engine, plan, stars

job = engine.Job(__file__, default=12)
spec = plan.plan(job.T, job.font)
spec["studio"] = job.studio
specf, starf = job.save("spec.json", spec), os.path.join(job.out, "stars.json")
if not job.test:
    raw = os.path.join(job.out, "raw.wav")
    job.python("sound.py", specf, raw)
    job.sound(raw, "volume=2dB,alimiter=limit=0.84:level=false")
job.pictures(lambda left: job.blender("scene.py", specf, job.raw, starf, env=dict(FRAMES=",".join(map(str, left)), SPP=job.set.get("samples", 12)), show=("frame ", "device ", "end =")))
flashes = {}
for f in os.listdir(job.out):                                       # every run of the scene leaves the flashes of its own pictures
    if f.startswith("stars") and f.endswith(".json"): flashes.update(json.load(open(os.path.join(job.out, f))))


def one(n):
    s = flashes.get(str(n), [])
    if job.studio:
        alpha.save(job.pic(n, job.done), stars.shine(alpha.load(job.pic(n)), s))
    else:
        c, a = alpha.read(job.pic(n))
        alpha.write(job.pic(n, job.done), *(alpha.light(c, a, stars.glow(c.shape, s)) if s else (c, a)))


job.finish(one)
