"""Lithophane cubes, used by the styles contrast-glow (coloured cubes, white light) and white-litho (white cubes, coloured light).
title.json: size, seconds 5-30, speed 0.5-2, font, lines [{text, lights [one colour per word]}], look "contrast" | "white", settings {glow}, photo (optional: the title is laid into this picture, with its light and shadow)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "core")); sys.dont_write_bytecode = True
import engine, layout, shapes

job = engine.Job(__file__)
T = layout.apply(job.T)
T["look"], T["params"], T["shapes"] = T.get("look", "contrast"), job.set, shapes.collect(T, job.font)
planned = job.save("planned.json", T)
env = dict(TITLE=planned)
if T["look"] == "contrast": job.python("glow_plan.py", planned)
if not job.test:
    job.python("src/sound.py", env=env)
    raw = os.path.join(job.out, "raw.wav")
    os.replace(job.wav, raw)
    job.sound(raw, "anull")
job.pictures(lambda left: job.blender("src/scene.py", job.out, ",".join(map(str, left)), env=env))
import finish
finish.prepare(T, job.out)
job.finish(lambda n: finish.one(n, job.pic(n), job.pic(n, job.done)))
