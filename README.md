# Kazakh Ornaments

Grows Kazakh felt ornaments from ram's horns and saves them as SVG, in colour or as lines for a cutter. Every number gives another ornament, and the same number always gives the same one.

![A rug changes its medallions, its felts and its horns](docs/demo.gif)

- **New ornament** - or press `Space`. The back button brings the last one back
- **Click the rug** - only the part you clicked is grown again
- **Shape** - a rug, one medallion, a border strip or a seamless pattern
- **Horns** - round ones, or broken ones with straight lines and right angles
- **Two from one cut** - swap the two felts and see the second rug
- **Save as SVG** - in real size. *In colour* is the finished thing, *Cutting lines* has every cut exactly once, for a laser, a plotter or a knife

The address holds everything, so you can share an ornament as a link.

## Running it

You need Python 3.12+ and Node 22+.

```bash
cd frontend
npm install
npm run build

cd ../backend
pip install -e .
uvicorn ornaments.app:app
```

Open http://localhost:8000. For frontend work, run `npm run dev` alongside.

There is also a command line version:

```bash
kazakh-ornaments rug.svg --cut broken --palette sky --width 60
kazakh-ornaments lines.svg --layout border --border 7 --lines
```

Tests: `pip install -e .[dev] && pytest` in `backend`, `npm test` in `frontend`.

## How it works

A syrmak, the Kazakh felt rug, is made from two felts of different colours. They lie on top of each other and are cut together, then the pieces swap places. That gives two rugs, and what is ornament in one is background in the other. So a good ornament needs a background that looks as good as itself, and this is what the program tries to get.

1. **Horns.** There are a few hundred spirals of different length and tightness. The ones that touch themselves are thrown away.
2. **Growing.** A stem grows along a mirror line and gets the largest horns that still fit, always one strip away from everything else. Only an eighth of a medallion is grown, reflections make the rest.
3. **Choosing.** A dozen candidates are made. The best ones have no empty spots and use both felts equally. Then all strips get a bit wider or narrower to bring the balance closer to half and half.
4. **Drawing.** The outlines become smooth Bezier curves with [Schneider's algorithm](backend/ornaments/curves.py), so the files stay small and are easy to edit.

The border is stricter. Only a quarter of one repeat is grown, and a half-turn makes the same quarter of the background. The two felts have exactly the same shape there, one just stands on its head.

## Limits

- the names follow a simple rule: one pair of horns in a quarter is *koshkar muiz*, two are *kos muiz*, more are *kyryk muiz*. Real masters know far more ornaments, and sources don't agree on what they mean
- the colours are my own choice, not measured from old rugs
- medallions are not perfectly balanced, the ornament covers between 38% and 50% of its square, mostly close to 50%. Borders are exact
- the lines have no allowance for seams or for the width of a laser beam
- the horns are about 1 cm wide on a rug of 1 m, check the size before you cut something small

## Sources

How a syrmak is made: [The Astana Times](https://astanatimes.com/2026/04/syrmak-traditional-art-of-kazakh-felt-carpets/). Names and meanings: [The Astana Times](https://astanatimes.com/2024/08/timeless-beauty-of-kazakh-ornaments/), [e-history.kz](https://e-history.kz/en/amp/news/show/28660), [Wikipedia](https://en.wikipedia.org/wiki/Kazakh_ornaments) and [infourok.ru](https://infourok.ru/material.html?mid=65731). All shapes are generated, none is copied from an existing rug. The fonts are Radio Canada and Radio Canada Big (OFL).
