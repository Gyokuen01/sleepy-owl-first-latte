# Sleepy Owl's First Latte

![make.fun competition](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db.svg)
![make.fun rank](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/Gyokuen01/sleepy-owl-first-latte/rank.svg)
![make.fun reward](https://make.fun/badge/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db/Gyokuen01/sleepy-owl-first-latte/reward.svg)

Entry for the make.fun competition
[Brewed to Perfection: A Sleepy Owl Barista's First Latte Art](https://make.fun/bounty/u-anhtan7d123-brewed-to-perfection-a-sleepy-owl-ce6116db).

One picture, drawn entirely by a pure-stdlib Python program: a tiny,
ruffled owl barista in a cozy cafe apron, one eye half-shut and the other
locked onto the mug in fierce concentration, pouring steamed milk into a
big ceramic mug. The foam heart came out hilariously crooked — one lobe
heroic, one lobe shy, tip kicked sideways — and the owl whispers
"almost...!" anyway. Morning window, menu board, Zzz, a croissant that
has seen things, and a foam drip making its escape over the rim.

## Run

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # or any path you like
```

No dependencies, no network, no fonts, no image libraries: `main.py`
carries its own little rasterizer (scanline polygons, ellipse spans,
bezier stamps), renders at 2x supersampling, box-downsamples to
1024x1024, and encodes the PNG with `zlib` and `struct`. Output is
byte-identical on every run and comfortably under the 1 MiB cap.

## How the picture is built

- Layered storybook scene: gradient cafe wall, arched sunrise window,
  menu board, string bulbs, wooden counter.
- The owl is plump ellipses and bezier wings; the sleepy eye gets a
  drooping lid with lashes, the awake eye stares at the pour.
- Apron with neckerchief, name badge, pocket spoon and thermometer,
  striped towel over one wing.
- The crooked heart is a hand-tuned asymmetric bezier blob — oversized
  left lobe, shy right lobe, bent tip — squashed for the coffee
  surface's viewing angle and tilted for the gag, with a dotted foam
  trail showing where the pour wandered off course.
- Lettering ("almost...!", "MENU") is a hand-set 5x7 bitmap stamped
  with round dots for a soft storybook feel.

## License

MIT — see [LICENSE](LICENSE).
