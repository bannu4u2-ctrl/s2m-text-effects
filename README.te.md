# S2M Text Effects

మీ వీడియోల కోసం 3D అక్షరాలు, **బ్యాక్‌గ్రౌండ్ లేకుండా**, మీ సొంత కంప్యూటర్‌లోనే తయారవుతాయి.

పదాలు, రంగులు, ఫాంట్ మీరు చెప్పండి. వెనకాల ఏమీ లేని ఒక క్లిప్ వస్తుంది. దాన్ని మీ వీడియోలో ముందు పెట్టవచ్చు, మూలలో చిన్నగా పెట్టవచ్చు, లేదా మనిషి వెనక, బిల్డింగ్ వెనక పెట్టవచ్చు. ఏదీ ఇంటర్నెట్‌కి వెళ్లదు.

![మంచు ఊరిలో Santa Claus, గిఫ్ట్‌లు, MERRY CHRISTMAS, HAPPY NEW YEAR 2027](examples/christmas-greeting.jpg)

## ఏమేమి చేయవచ్చు

ఇవన్నీ మా సొంత క్లిప్‌ల నుంచి తీసిన ఫొటోలు. పదాలు, రంగులు, ఫాంట్ మీ ఇష్టం.

<table>
<tr>
<td width="50%" valign="top"><img src="examples/wave-fabric.jpg" alt="మెరిసే బట్టలో HAPPY NEW YEAR 2027" width="100%"><br><b><code>wave-fabric</code></b><br>వేల మెరుపు బిళ్ళల బట్ట, గాలికి కదులుతుంది</td>
<td width="50%" valign="top"><img src="examples/fur.jpg" alt="రంగురంగుల ఫర్‌లో MERRY CHRISTMAS" width="100%"><br><b><code>fur</code></b><br>గాలికి ఊగే నిజమైన వెంట్రుకల అక్షరాలు</td>
</tr>
<tr>
<td width="50%" valign="top"><img src="examples/metal-spin.jpg" alt="బంగారు, నీలం, నారింజ మెటల్ బ్లాక్స్‌తో మూడు పదాలు" width="100%"><br><b><code>metal-spin</code></b><br>తిరుగుతూ రంగులు మారే మెటల్ బ్లాక్స్</td>
<td width="50%" valign="top"><img src="examples/metal-reveal.jpg" alt="మెటల్ బ్లాక్స్‌తో పెద్ద N అక్షరం" width="100%"><br><b><code>metal-reveal</code></b><br>ఒక్కో అక్షరం కంటి దగ్గరికి వచ్చి వెళ్తుంది</td>
</tr>
<tr>
<td width="50%" valign="top"><img src="examples/contrast-glow.jpg" alt="రంగుల క్యూబ్స్ అక్షరాలు, లోపల తెల్ల వెలుగు" width="100%"><br><b><code>contrast-glow</code></b><br>రంగుల క్యూబ్స్, లోపల తెల్ల వెలుగు, మెరుపులు</td>
<td width="50%" valign="top"><img src="examples/white-litho.jpg" alt="తెల్ల క్యూబ్స్ అక్షరాలు, లోపల రంగుల వెలుగు" width="100%"><br><b><code>white-litho</code></b><br>తెల్ల క్యూబ్స్, లోపల రంగుల వెలుగు</td>
</tr>
<tr>
<td width="50%" valign="top"><img src="examples/litho-glow-2d.jpg" alt="నారింజ క్యూబ్స్‌లో వెలిగే NIHAN" width="100%"><br><b><code>litho-glow-2d</code></b><br>మిణుగురుల్లా వెలిగే క్యూబ్స్; ఫొటోలు, లోగోలకి కూడా</td>
<td width="50%" valign="top"><img src="examples/without-background.jpg" alt="నాలుగు క్లిప్‌లు, సగం నలుపు మీద, సగం తెలుపు మీద" width="100%"><br><b>బ్యాక్‌గ్రౌండ్ లేదు:</b> అవే క్లిప్‌లు నలుపు మీద, తెలుపు మీద</td>
</tr>
</table>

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
