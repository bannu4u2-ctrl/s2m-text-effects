# All styles and their settings

This page is written by `python docs/make_styles.py` from the `style.json` files. Do not change it by hand.

## Christmas Greeting

Santa waves, a snowman, a lit tree, gifts and sweets really fall, the wish in glowing blocks, the New Year in metal blocks, fireworks, an own arrangement of Jingle Bells and a name line.

![Christmas Greeting](../examples/christmas-greeting.jpg)

- **Name in commands:** `christmas-greeting`
- **Good for:** Christmas and New Year greetings of a shop, firm or family
- **Letters:** English
- **Needs:** Blender, a graphics card (without one it is very slow)
- **Length:** 10 to 30 seconds
- **Limits:** the colours are fixed; the tree reaches the right edge, so lay the clip over the whole width of a film
- **Own room** (`--background studio`): a snowy village at night

```
python s2m.py make --style christmas-greeting --text "MERRY|CHRISTMAS" --colors "#ffffff" --out out/christmas-greeting
```

| Setting (`--set key=value`) | What it does | Values | Default |
|---|---|---|---|
| `year` | the second title, up to three lines joined with \| | text | HAPPY NEW YEAR\|2027 |
| `footer` | the name line at the end | text | (empty) |
| `snow` | falling snow | true, false | true |
| `samples` | more = cleaner and slower | 4 to 256 | 14 |

## Contrast Glow

Letters built of small cubes in a deep colour with near-white light glowing inside: fireflies in the first row, lightning in the second, water ripples in the third. The colours are deepened by themselves until the light can be seen.

![Contrast Glow](../examples/contrast-glow.jpg)

- **Name in commands:** `contrast-glow`
- **Good for:** titles over photos and films, topics in explainer videos
- **Letters:** any
- **Needs:** Blender
- **Length:** 5 to 30 seconds
- **With `--background photo.jpg`** the title lays its light and shadow on the photo

```
python s2m.py make --style contrast-glow --text "DESIGN|IDEAS" --colors "#1466ff|#ff1a14" --out out/contrast-glow
```

| Setting (`--set key=value`) | What it does | Values | Default |
|---|---|---|---|
| `glow` | strength of the light inside the cubes | 0.3 to 2 | 1 |
| `room` | photo only: how dark the photo becomes | 0.2 to 1 | 0.55 |
| `spill` | photo only: how much light falls on the photo | 0 to 3 | 1.2 |

## Fur

Thick letters covered with real hair. They pop up with a spring, the fur swings and settles and bends when the wind passes.

![Fur](../examples/fur.jpg)

- **Name in commands:** `fur`
- **Good for:** children, toys, pets, festivals, playful words
- **Letters:** any (short words read best)
- **Needs:** Blender, a graphics card (without one it is very slow)
- **Length:** 5 to 20 seconds
- **Own room** (`--background studio`): a coloured wall

```
python s2m.py make --style fur --text "SOFT|WORDS" --colors "#ff5a2e|#1d86e2" --out out/fur
```

| Setting (`--set key=value`) | What it does | Values | Default |
|---|---|---|---|
| `palette` | own = the colours given with --colors; else every letter another colour | own, warm, cool, party | own |
| `hair` | length of the hair | 0.4 to 1.4 | 1 |
| `tune` | christmas adds small bells | none, christmas | none |
| `wall` | colour of the wall, only with --background studio | colour | #8f7ad8 |
| `samples` | more = cleaner and slower | 4 to 256 | 18 |

## Cube Glow 2D

Flat lithophane cubes that glow slowly like fireflies, each in its own time. Works for lettering and for any picture (--picture). The clip can be looped.

![Cube Glow 2D](../examples/litho-glow-2d.jpg)

- **Name in commands:** `litho-glow-2d`
- **Good for:** logos, portraits, idols, long quiet backgrounds; computers without a graphics card
- **Letters:** any
- **Needs:** Chrome or Edge
- **Length:** 5 to 30 seconds
- **Own room** (`--background studio`): a dark room

```
python s2m.py make --style litho-glow-2d --text "HELLO" --colors "#ffb03a" --out out/litho-glow-2d
```

| Setting (`--set key=value`) | What it does | Values | Default |
|---|---|---|---|
| `cube` | size of a cube in pixels (0 = by itself) | 0 to 80 | 0 |
| `glow` | strength | 0.3 to 2 | 1 |

## Metal Reveal

Brushed metal blocks with four side colours. The letters of the first word come one by one right up to the eye in slow motion and fly back with a turn; the second word comes as a whole, the third half way.

![Metal Reveal](../examples/metal-reveal.jpg)

- **Name in commands:** `metal-reveal`
- **Good for:** a strong opening for a name of three words
- **Letters:** English
- **Needs:** Blender, a graphics card (without one it is very slow)
- **Limits:** exactly three words, wide pictures only; the length follows the first word (5 letters = 12 seconds)
- **Own room** (`--background studio`): a white studio

```
python s2m.py make --style metal-reveal --text "MAKE|BOLD|TITLES" --colors "#e6e9ef|#e0040c|#0830e8" --out out/metal-reveal
```

| Setting (`--set key=value`) | What it does | Values | Default |
|---|---|---|---|
| `samples` | more = cleaner and slower | 4 to 256 | 24 |

## Metal Spin

Letters of shiny metal blocks that turn in their own place and change between six colours, with star flashes. The first line comes letter by letter right up to the eye, the other lines as whole words; a last line of digits is a phone number that stands at the side.

![Metal Spin](../examples/metal-spin.jpg)

- **Name in commands:** `metal-spin`
- **Good for:** brand intros, names with a phone number
- **Letters:** any
- **Needs:** Blender, a graphics card (without one it is very slow)
- **Length:** 5 to 30 seconds
- **Own room** (`--background studio`): a white studio

```
python s2m.py make --style metal-spin --text "YOUR|BRAND" --colors "#ffbe2e|#4a48f2" --out out/metal-spin
```

| Setting (`--set key=value`) | What it does | Values | Default |
|---|---|---|---|
| `samples` | more = cleaner and slower | 4 to 256 | 12 |

## Wave Fabric

Letters of black cloth covered with thousands of shiny sequins; layered wind waves run through them.

![Wave Fabric](../examples/wave-fabric.jpg)

- **Name in commands:** `wave-fabric`
- **Good for:** festive titles, names, brand words, party and fashion reels
- **Letters:** any
- **Needs:** Chrome or Edge
- **Length:** 5 to 30 seconds
- **Own room** (`--background studio`): a plain dark room

```
python s2m.py make --style wave-fabric --text "HAPPY|NEW YEAR" --colors "#0fd96c|#ff8a0a" --out out/wave-fabric
```

| Setting (`--set key=value`) | What it does | Values | Default |
|---|---|---|---|
| `wave.amplitude` | Wave height | 0 to 2 | 1 |
| `wave.frequency` | Wave count | 0.3 to 3 | 1 |
| `wave.direction` | Wind direction | -180 to 180 | 10 |
| `wave.ripple` | Small ripples | 0 to 4 | 1 |
| `wave.complexity` | Natural wind | 0 to 2 | 1 |
| `colour.mode` | Colours | word, flow | word |
| `colour.shades` | Shades of the colour | 0 to 2 | 1 |
| `colour.speed` | Colour speed | 0 to 4 | 1 |
| `colour.direction` | Colour direction | 0 to 360 | 70 |
| `colour.spread` | Colour spread | 0 to 2 | 0.55 |
| `colour.highlight` | White sparkle | 0 to 2 | 1 |
| `text.small` | Small lines below, without effect (lines joined with \n) | text | (empty) |
| `text.colour1` | First small line | colour | #f3efe6 |
| `text.colour2` | Next small lines | colour | #ffb02e |
| `text.smallsize` | Small line size | 0.5 to 2 | 1 |
| `text.size` | Letter size | 0.3 to 1 | 1 |
| `text.spacing` | Letter spacing | -0.04 to 0.3 | 0.01 |
| `text.gap` | Line gap | 0.02 to 0.8 | 0.26 |
| `text.bold` | Bolder | 0 to 0.08 | 0 |
| `text.align` | Alignment | fill, left, center, right | fill |
| `text.breaks` | Break long lines by itself | true, false | true |
| `fabric.shape` | Sequin shape | square, circle, long | square |
| `fabric.density` | How many sequins | 2 to 10 | 4.7 |
| `fabric.size` | Sequin size | 0.4 to 1.05 | 0.86 |
| `fabric.curve` | Sequin bend | 0 to 2 | 1 |
| `fabric.depth` | Fold depth | 0 to 2 | 1 |
| `fabric.shift` | Brick rows | true, false | false |
| `light.exposure` | Overall light | 0.3 to 2 | 1 |
| `light.coverage` | Lit area | 0.5 to 2.5 | 1.4 |
| `light.strength` | Reflection strength | 0 to 2 | 1 |
| `light.roughness` | Roughness | 0 to 1 | 0.22 |
| `light.ambient` | Room light | 0 to 4 | 1.5 |
| `light.shadow` | Shadow | 0 to 1.3 | 1 |
| `scene.glow` | Soft light | 0 to 1.5 | 0.5 |
| `scene.seam` | Edge seam | 0 to 1 | 0.8 |
| `scene.background` | Room colour, only with --background studio | colour | #050507 |

## White Litho

White cubes, like a lithophane lamp, with coloured light inside; the same movement as Contrast Glow.

![White Litho](../examples/white-litho.jpg)

- **Name in commands:** `white-litho`
- **Good for:** calm, elegant titles, architecture and interiors
- **Letters:** any
- **Needs:** Blender
- **Length:** 5 to 30 seconds
- **With `--background photo.jpg`** the title lays its light and shadow on the photo

```
python s2m.py make --style white-litho --text "DESIGN|IDEAS" --colors "#1466ff|#ffd9a0" --out out/white-litho
```

| Setting (`--set key=value`) | What it does | Values | Default |
|---|---|---|---|
| `glow` | strength of the light inside the cubes | 0.3 to 2 | 1 |
| `room` | photo only: how dark the photo becomes | 0.2 to 1 | 0.55 |
| `spill` | photo only: how much light falls on the photo | 0 to 3 | 1.2 |
