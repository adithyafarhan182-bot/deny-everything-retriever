# Deny Everything: The Golden Retriever Sofa

[![make.fun · u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/adithyafarhan182-bot/deny-everything-retriever/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/leaderboard)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/adithyafarhan182-bot/deny-everything-retriever/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

An editorial cartoon of a golden retriever sitting proudly in the middle of
an exploded sofa cushion, fluff everywhere, wearing a halo made of the
evidence and delivering its entire defence in two words: **"IT EXPLODED."**

Entry for the make.fun bounty
[Deny Everything: The Golden Retriever Sofa Cushion Contest](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f).
New to make.fun? Join with [this referral](https://make.fun/r/mgwpv082).

## The gag, at a glance

- The suspect sits **in** the wreckage, chest out, chin up, on a throne of
  stuffing, framed like a proud portrait against a sun disc.
- Half-lidded eyes glance hard away from the evidence; one paw is raised
  mid-shrug, pads to camera: *who, me?*
- A halo of cushion fluff, a tuft stuck to the nose and another on the head,
  torn coral shell halves slumped at the seat's front edge, an escaped
  spring still boinging, fabric shards and stuffing bits still settling.
- On the wall, a tilted picture of the sofa back when the cushion was alive.

## How it works

`main.py` is pure Python standard library — no Pillow, no network, no
assets. A tiny 2x supersampling rasterizer (scanline polygon fill, ellipses,
thick round-capped strokes, union-of-circles fluff clouds, a hand-stroked
capital font for the speech bubble) draws the cartoon from code, box-
downsamples to 1024x1024, and writes a real PNG to `/output/entry.png`
with a hand-rolled PNG encoder (`zlib` + CRC chunks). Fully deterministic:
two runs produce byte-identical output (~62 KB, well under the 1 MiB gate).

Run it with:

```sh
python3 -P -s main.py   # writes /output/entry.png
```

## License

MIT — see [LICENSE](LICENSE).
