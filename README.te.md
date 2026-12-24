# S2M Text Effects

మీ వీడియోల కోసం 3D అక్షరాలు, **బ్యాక్‌గ్రౌండ్ లేకుండా**, మీ సొంత కంప్యూటర్‌లోనే తయారవుతాయి.

పదాలు, రంగులు, ఫాంట్ మీరు చెప్పండి. వెనకాల ఏమీ లేని ఒక క్లిప్ వస్తుంది. దాన్ని మీ వీడియోలో ముందు పెట్టవచ్చు, మూలలో చిన్నగా పెట్టవచ్చు, లేదా మనిషి వెనక, బిల్డింగ్ వెనక పెట్టవచ్చు. ఏదీ ఇంటర్నెట్‌కి వెళ్లదు.

![మంచు ఊరిలో Santa Claus, గిఫ్ట్‌లు, MERRY CHRISTMAS, HAPPY NEW YEAR 2027](examples/christmas-greeting.jpg)

| ![మెరిసే బట్టలో HAPPY NEW YEAR 2027](examples/wave-fabric.jpg) | ![రంగురంగుల ఫర్‌లో MERRY CHRISTMAS](examples/fur.jpg) |
|---|---|
| `wave-fabric` | `fur` |

## Christmas: Santa Claus, మీ పదాలతో

ముందు కింద ఉన్నవి ఇన్‌స్టాల్ చేయండి (దీనికి Blender కావాలి). ఈ కమాండ్ మూడు ఫోటోలు చూపిస్తుంది. నచ్చితే `--test "4,9,13"` తీసేసి మళ్ళీ నడపండి, పూర్తి క్లిప్ వస్తుంది. ఇంగ్లీష్ అక్షరాలు, అంకెలు మాత్రమే.

```
python s2m.py make --style christmas-greeting --text "MERRY|CHRISTMAS" --set "footer=YOUR NAME" --size 1280x720 --test "4,9,13" --out out/christmas
```

## కావలసినవి

1. [Python](https://www.python.org/downloads/)
2. [ffmpeg](https://ffmpeg.org/download.html)
3. Google Chrome లేదా Microsoft Edge
4. [Blender](https://www.blender.org/download/) 5.2 లేదా 5.3 (`wave-fabric`, `litho-glow-2d` స్టైల్స్‌కి ఇది అవసరం లేదు)

ఈ ఫోల్డర్‌లో ఈ రెండు కమాండ్లు నడపండి. ఏది ఉందో, ఏది లేదో రెండోది చెబుతుంది.

```
python -m pip install -r requirements.txt
python s2m.py doctor
```

## Claude Code తో

మీ భాషలో చెబితే చాలు: *"శుభ దీపావళి అని ఫర్ స్టైల్‌లో, గులాబీ రంగులో చేసి, నా వీడియోలో 3వ సెకను నుంచి పైన పెట్టు."*

```
/plugin marketplace add bannu4u2-ctrl/s2m-text-effects
/plugin install s2m-text-effects@s2m
```

## కమాండ్‌తో

```
python s2m.py make --style wave-fabric --text "శుభ|దీపావళి" --colors "gold|orange" --out out/title
python s2m.py place --video my.mp4 --clip out/title/clip.mov --at 3 --where top --scale 0.6 --out new.mp4
```

`|` అంటే కొత్త లైన్. `clip.mov` ఎడిటింగ్ సాఫ్ట్‌వేర్‌కి, `clip.webm` చిన్న సైజు ఫైల్. ఏదైనా సాఫ్ట్‌వేర్‌లో `clip.webm` వెనక రంగు మచ్చలు కనిపిస్తే `clip.mov` వాడండి. మీ అసలు వీడియో మారదు; కొత్త వీడియో తయారవుతుంది.

స్టైల్స్ వివరాలు, మిగతా ఆప్షన్లు: [README.md](README.md) (ఇంగ్లీష్)
