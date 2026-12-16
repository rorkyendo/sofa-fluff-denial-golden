# Sofa Fluff Denial

[![make.fun bounty](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1.svg)](https://make.fun/c/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![rank](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/rorkyendo/sofa-fluff-denial-golden/rank.svg)](https://make.fun/c/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![reward](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/rorkyendo/sofa-fluff-denial-golden/reward.svg)](https://make.fun/c/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)

A golden retriever sits proudly amid exploded sofa cushion fluff,
pretending he never touched the cushion — entered in the make.fun
bounty [Sofa Fluff Denial: Pairwise Image Judge](https://make.fun/c/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1).

The joke reads at a glance: a torn teal sofa with stuffing bursting
out, fluff in the air and piled on the rug, a crooked picture frame —
and in the middle, a golden retriever sitting up straight with
raised brows and a side-eye, fluff stuck to his head, cheek and paw,
wearing the expression of a dog who has never met a sofa.

## Run

```sh
python3 main.py                        # writes /output/entry.png
MAKEFUN_OUTPUT_DIR=. python3 main.py   # local test
```

No dependencies, no network. Python 3.13, standard library only:
`main.py` is a small deterministic vector rasteriser (scanline
polygon fill, beziers, thick polylines) that renders the cartoon at
2x, box-downsamples it for anti-aliased edges, and writes a
1024x1024 PNG via `zlib`/`struct` — well under the 1 MiB gate.

## Layout

```text
main.py                 entrypoint: draws the picture to /output/entry.png
.makefun/owner.json     make.fun wallet claim for this repository
LICENSE                 MIT
```
