---
name: s2m-text-effects
description: Make 3D text or a glowing picture as a clip WITHOUT background and lay it into the user's own video, in front of everything or behind an object. Styles - Wave Fabric (sequin cloth in the wind), Contrast Glow and White Litho (lithophane cubes with light inside), Cube Glow 2D (also for logos and pictures), Metal Spin and Metal Reveal (turning metal blocks), Fur (letters with real hair), Christmas Greeting (Santa, gifts, fireworks). Any text, colours, font, size and length; Telugu and Hindi too. Use when the user asks for a text effect, title, highlight word, intro, name animation, transparent or alpha text clip, text over or behind something in a video, or names one of these styles.
---

# S2M text effects

Everything is done by one program, on the user's own computer:

```
python "${CLAUDE_SKILL_DIR}/../../s2m.py" <doctor | styles | make | place> ...
```

Answer in the user's language and in plain words. Many users are not developers: they say what they want, you choose the options. Do not show them commands unless they ask.

## First time
Run `doctor`. If something is missing, say what it is, what it is for and where to get it, and ask before you install anything. `wave-fabric` and `litho-glow-2d` work without Blender.

## 1. Understand the wish
Needed: the words. Everything else has a good default; ask at most one short question, and only when the answer changes the result.
- **Style:** if none is named, choose by the mood (`styles` lists what each is good for) and say why in a few words. Mention the time: fur, metal and Christmas take long on a small graphics card.
- **Size:** the same shape as their film (`--size tall`, `wide`, `square` or WIDTHxHEIGHT). For a word that will only be small in the film, a smaller size renders much faster.
- **Lines and colours:** `|` starts a new line; colours by line `a|b`, by word `a,b|c`. Use the user's words exactly as written, in their script.
- **Font:** a file, or the name of an installed font (`--font "Poppins Bold"`). "no font on this computer has these letters" (mostly Linux): ask the user for a font file of that script, or to install fonts-noto-core.
- **Length:** for a highlight in an explainer 5 to 6 seconds are enough.

## 2. Look before you render
`make ... --test "1.5,4,8"` writes single pictures (`still_*.png`). Look at them yourself: spelling, nothing cut off, readable, right colours. Change and repeat if needed, then show one to the user.

## 3. Render
The same command without `--test`, in the background when the printed estimate is over a minute. Tell the user the estimate. One render at a time. If it stops, the same command goes on.
At the end it checks the pictures and files itself and prints `ready` or `NOT GOOD`. Look at `preview.mp4` or a few pictures too before you say it is done.

## 4. Into the film
`place --video FILM --clip clip.mov --at SECOND --where top --scale 0.6 --out NEW.mp4`
- Try `--still SECOND --out look.jpg` first and look at it: is the text readable, does it cover a face?
- `--shadow 0.5` helps on a busy picture. `--sound video` keeps only the film's own sound.
- **Behind something** needs a mask of that object (`--behind`): white = stays in front; a picture if the camera stands still, a film if anything moves; a cut-out with transparency works too. If the user has none, say so honestly and offer what is possible: they cut the object out in their editing program or phone, or a cut-out tool that is installed makes it. Do not promise that it works by itself.
- The user's film is never overwritten. Give the new one its own name.

## Settings
`styles NAME` lists them; give them as `--set key=value`. Only change what the wish needs.
- `--background studio` shows the style's own room; a colour, picture or film as `--background` makes `video.mp4` as well. Without it there is no background, and that is what most users want.

## Honest limits
- `metal-reveal`: exactly three English words, wide pictures only. `christmas-greeting`: English letters, fixed colours.
- Glow and flashes are light: over a very bright film they are seen less.
- Tested on Windows 11 with Blender 5.2 and an NVIDIA card; small pictures also with Blender 5.3 and on fresh Windows, macOS and Linux computers. If Blender crashes or hangs because of the graphics card, set `S2M_DEVICE=CPU` (slow; not for `contrast-glow` and `white-litho`).
