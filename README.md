# S2M Text Effects

3D words for your videos, **without background**, made on your own computer.

You give the words, the colours and the font. You get a clip with a transparent background that you can lay over your own film: in front, small in a corner, or behind a person or a building. Nothing is uploaded, there is no subscription, and every picture is made by code in this repository.

[తెలుగులో చదవండి](README.te.md)

![Santa Claus, a snowman and falling gifts in a snowy village; MERRY CHRISTMAS, HAPPY NEW YEAR and 2027 in coloured blocks](examples/christmas-greeting.jpg)

*`christmas-greeting` with `--background studio`*

## What you can make

Pictures from our own clips, one for each of the other seven styles. Words, colours and font are yours to choose.

| ![HAPPY NEW YEAR 2027 in green and orange sequin cloth](examples/wave-fabric.jpg) | ![MERRY CHRISTMAS in coloured fur](examples/fur.jpg) |
|---|---|
| **`wave-fabric`**<br>cloth with thousands of shiny sequins, moved by the wind | **`fur`**<br>letters with real hair that bends in the wind |
| ![Three words of gold, blue and orange metal blocks in a white studio](examples/metal-spin.jpg) | ![A big letter N of brushed metal blocks, some of them turned to red, green, blue and yellow](examples/metal-reveal.jpg) |
| **`metal-spin`**<br>shiny metal blocks that turn and change colour | **`metal-reveal`**<br>brushed metal, each letter flies right up to the eye |
| ![Blue, red, violet and green letters of small cubes with white light and lightning inside](examples/contrast-glow.jpg) | ![White letters of small cubes with blue, red, violet and warm light inside](examples/white-litho.jpg) |
| **`contrast-glow`**<br>coloured cubes with white light and lightning inside | **`white-litho`**<br>white cubes with coloured light inside |
| ![NIHAN in flat orange cubes that glow](examples/litho-glow-2d.jpg) | ![Four clips, each half on black and half on light grey, nothing behind the letters](examples/without-background.jpg) |
| **`litho-glow-2d`**<br>flat cubes that glow like fireflies; pictures and logos too | **no background:** the same clips on dark and on light |

## Christmas: Santa Claus with your own words

Santa waves, gifts fall, your wish glows in coloured blocks, then the New Year comes with fireworks and an own arrangement of Jingle Bells. [Install](#install) first (this style needs Blender), then look at three single pictures:

```
python s2m.py make --style christmas-greeting --text "MERRY|CHRISTMAS" --set "year=HAPPY NEW YEAR|2027" --set "footer=YOUR NAME" --size 1280x720 --test "4,9,13" --out out/christmas
```

If you like them, run the same line without `--test "4,9,13"`. `out/christmas/clip.mov` is Santa and the words **without background**, for your own film. Add `--background studio` for the whole scene, a snowy village at night, as `video.mp4`; `--size tall` for phones.

15 seconds take about 1 hour in 1280x720 and 2.5 hours in Full HD on a small laptop card (GTX 1650 Ti); a newer card is several times faster. English letters and digits only.

## The styles

| Style | What it looks like | Good for | 10 s in Full HD* |
|---|---|---|---|
| `wave-fabric` | black cloth with thousands of shiny sequins, moved by the wind | festive titles, names | 2 min |
| `litho-glow-2d` | flat cubes that glow like fireflies; also for **pictures and logos** | quiet loops, logos | 4 min |
| `contrast-glow` | coloured 3D cubes with white light inside, lightning, ripples | topics in explainer videos | 13 min |
| `white-litho` | white 3D cubes with coloured light inside | calm, elegant titles | 13 min |
| `metal-spin` | shiny metal blocks that turn and change colour, star flashes, a phone number at the side | brand intros | 45 min |
| `metal-reveal` | brushed metal, letters fly up to the eye one by one | names of three words | 50 min |
| `fur` | letters with real hair that swings and bends in the wind | children, toys, festivals | 90 min |
| `christmas-greeting` | Santa, snowman, tree, falling gifts, two titles, fireworks, tune | greetings of a shop or family | 95 min |

\* measured or worked out on a small laptop graphics card (GTX 1650 Ti, 4 GB). A newer card is several times faster. The first two styles need no Blender.

More about each one, with all settings: [docs/STYLES.md](docs/STYLES.md)

## Install

1. [Python](https://www.python.org/downloads/) 3.9 or newer
2. [ffmpeg](https://ffmpeg.org/download.html)
3. Google Chrome or Microsoft Edge
4. [Blender](https://www.blender.org/download/) 5.2 or 5.3 (not needed for `wave-fabric` and `litho-glow-2d`)

Then download this repository and run, in its folder:

```
python -m pip install -r requirements.txt
python s2m.py doctor
```

`doctor` tells you what was found and what is missing. It finds the programs by itself; if yours lie somewhere else, give their place in `S2M_BLENDER`, `S2M_FFMPEG` or `S2M_BROWSER`.

If Blender stops or hangs because of the graphics card, set `S2M_DEVICE` to `CPU`: then the processor makes the pictures of `metal-spin`, `metal-reveal`, `fur` and `christmas-greeting`. That is much slower, but the card is not needed.

### What was tested

| Computer | Blender | Result |
|---|---|---|
| Windows 11, NVIDIA GTX 1650 Ti | 5.2 | all 8 styles, complete clips; `wave-fabric` and `litho-glow-2d` in Full HD, the others in small sizes |
| fresh Windows, no graphics card | 5.2.6, 5.3.1 | 6 of 8 styles, single pictures; `contrast-glow` and `white-litho` need a graphics card there |
| fresh macOS, no graphics card of its own | 5.2.6 | all 8 styles, single pictures |
| fresh Linux, no graphics card | 5.2.6, 5.3.1 | all 8 styles, single pictures |

Not tried yet: long clips on macOS and Linux, and AMD, Intel or Apple graphics.

### With Claude Code

Then you only say what you want, in your own language: *"Make HAPPY BIRTHDAY in fur, pink and blue, and put it at the top of my video from second 3."*

```
/plugin marketplace add bannu4u2-ctrl/s2m-text-effects
/plugin install s2m-text-effects@s2m
```

## Make a clip

```
python s2m.py make --style wave-fabric --text "HAPPY|NEW YEAR" --colors "#0fd96c|orange" --out out/title
```

`|` starts a new line. Colours go by line (`red|blue`) and by word (`red,gold|blue`).

You find in `out/title`:

| File | For |
|---|---|
| `clip.mov` | editing programs (ProRes 4444 with transparency): Premiere Pro, DaVinci Resolve, After Effects, Final Cut |
| `clip.webm` | the same, much smaller (VP9 with transparency): browsers, and programs that take it |
| `preview.mp4` | a look at it, over a grey chess board |
| `still.png` | one picture without background |

Useful options:

| You want | Add |
|---|---|
| a quick look first | `--test "1.5,4,9"` for single pictures at these seconds, `--draft` for a small, quick clip |
| a tall film | `--size tall` (also `square`, `portrait`, `4k`, `1280x720`) |
| your own font | `--font MyFont.ttf` or `--font "Poppins Bold"` |
| Telugu, Hindi and other scripts | just type them. Windows and macOS have fonts for them. On Linux: `sudo apt install fonts-noto-core`. If no font has a letter, you are told before anything is made |
| another length | `--seconds 6` |
| your own music, or silence | `--sound music.mp3` (`--keep-effects` for both), `--sound silent` |
| a background after all | `--background studio`, `--background "#101820"`, `--background photo.jpg` or `film.mp4`: then `video.mp4` is made as well |
| to change the look | `python s2m.py styles fur` lists the settings, then `--set hair=1.3` |

If a render stops, for example because the computer was switched off, the same command goes on where it was.

## Put it into your film

```
python s2m.py place --video my.mp4 --clip out/title/clip.mov --at 3 --where top --scale 0.6 --out my_with_title.mp4
```

Your film is never changed; a new one is written. `--still 4` with `--out look.jpg` shows one picture first.

**Behind an object:** give a mask with `--behind`. That is a black and white picture (camera stands still) or film (something moves) of the same view: white stays in front of the words. A cut-out with transparency works too. Many editing programs and phones can make such a cut-out.

```
python s2m.py place --video my.mp4 --clip out/title/clip.mov --behind building_mask.png --out behind.mp4
```

You can of course also drag `clip.mov` into your editing program and do it there.

## Good to know

- Telugu, Hindi and other scripts work in all styles except `metal-reveal` and `christmas-greeting`.
- Short words look best. Two to four words, in one to three lines.
- One render at a time: each one uses the whole graphics card.
- Fur, metal and Christmas need patience on a small card. Look at `--test` pictures first, then let it run overnight.
- If a program shows `clip.webm` with patches of colour in place of an empty background, it does not know this kind of transparency. Take `clip.mov` there.
- The background is really empty, but glow and flashes are light: over a very bright film they are seen less.

## Take part

How it is built: [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md) · add your own style: [docs/ADD_A_STYLE.md](docs/ADD_A_STYLE.md) · what may come next: [docs/ROADMAP.md](docs/ROADMAP.md) · [CONTRIBUTING.md](CONTRIBUTING.md)

## Licence

Code: [MIT](LICENSE). Your clips belong to you. The font Sora, the library three.js and a small part of tiny-sdf have their own free licences: [THIRD_PARTY.md](THIRD_PARTY.md).

Made by NIHAN VISUAL CREATIONS.
