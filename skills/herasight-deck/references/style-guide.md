# Herasight deck design guide (v2)

The look is set by `assets/herasight-deck.css` and applied by `scripts/deck.py`. You only need this file when you hand-write a `raw` slide, add a new slide type, or judge a render.

## 1. Canvas and grid

- 1920 x 1080. Margins 128 left and right, 112 top.
- Content width 1664.
- Header: eyebrow, 72 px serif title, logo at right, then a two-tone rule (168 px of blue, the rest navy).
- Footer: a hairline at y 948, section label left, serif page number right, on one 24 px row. Nothing but the footer sits below y 930.
- The body between header and footer is vertically centred. Gaps: 40 between blocks, 20 to 40 between cards.

## 2. Colour

| Token | Hex | Use |
|---|---|---|
| Navy | `#202B38` | Text, dark slides, primary panels, header rule |
| Blue | `#3F6FA8` | Accent: card top borders, numerals, the accent statement slide, italic emphasis on light slides |
| Sky | `#B8D1ED` | Eyebrows, leads and italic emphasis on dark slides; baseline bars |
| Slate | `#6C7E92` | Middle tone of three (navy, slate, sky) |
| Dark panel | `#2C3A4B` | Cards on a navy slide |
| Numeral | `#2A3848` | The large section number on dividers |
| Muted | `#566475` | Eyebrows on light slides, footers, secondary text |
| Paper | `#F5F8F9` | Alternate background, card fill |
| Light | `#FBFCFD` | Default background |
| Rule | `#C9D0D4` | Hairlines |
| Note | `#EAF1FA` | Callouts |

No other hues. No orange, no red or green for good and bad. Charts: sky is the baseline or "without", navy is Herasight or "with", blue is neutral.

## 3. Type

- Headlines: EB Garamond regular. Cover and section 96 to 124 px, slide title 72 px, big numbers 92 to 220 px, tabular figures.
- One italic phrase per cover, section, statement or quote, coloured blue on light and sky on dark. That is the only italic in a deck.
- Body: Google Sans Flex. Body 28 px, lead 40 px, card heading 32 px semibold, eyebrow 24 px caps with 3 px tracking.
- Nothing under 24 px, including footnotes, chart labels and table cells.
- Lines never end on one stray word. Headlines are balanced by the builder; body text uses `text-wrap: pretty` plus a non-breaking space before the last word.

## 4. The flourishes, and when they appear

| Flourish | Where | Rule |
|---|---|---|
| Ring motif (concentric circles, two arcs) | Cover only | Never on content slides |
| Large section numeral and tracker | Section slides | Tracker shows only with 2 to 6 sections |
| Two-tone header rule | Every content slide | Do not recolour |
| Hairline footer with serif page number | Every slide but cover and close | Footnotes and sources replace the left label |
| Accent statement slide (blue) | Once or twice per deck | For the one sentence to remember |
| Icon chips | One or two card slides per deck | All cards or none |
| Rise-in motion | Cards, rows, bars arrive in order, within about a second | No other animation; click reveals only when asked |
| Paper background | Alternates with light to pace the deck | Stats, checks, flow and panels default to paper |

Restraint is the style. If a slide looks plain, fix the words, not the decoration.

## 5. Images

- Logos and QR: bundled in `assets/brand/`. Never redraw or retype the logo.
- Photos: real Herasight people and the real lab (`assets/people/`, `assets/photos/`). No stock photos, no clip art, no generated imagery, no emoji.
- Diagrams: simple inline SVG in the palette, with labels as `<p>` elements and an `aria-label`.
- Every `<img>` has alt text.

## 6. Hand-written (`raw`) slides: the rules of the Slides format

- One `<section id="…">` per file; speaker notes in a final `<aside>`.
- Use the stylesheet's classes. Start from the header and footer the builder writes (`.hd`, `.ft`); with a v1 `.head` and `.foot` it converts them for you.
- No `z-index` (later elements paint on top). No attribute selectors, `:has`, or nested CSS rules.
- No `<text>` inside SVG. Every `<svg>` has `aria-label` or `data-alt="decorative"`.
- Inline spans may change colour, weight or italics only; a different size needs its own block.
- `text-wrap` takes `wrap` or `pretty`. Motion is CSS `@keyframes` on opacity and transform only.
- `<x-icon name="…">` needs a 32 px or larger filled chip behind it. `<x-shape kind="arrow-right">` for arrows.
- Pinned elements (`position:absolute`) stay inside the canvas and out of the footer band.

## 7. Judging a render

Run `node scripts/render_check.js ROOT` and open the contact sheets in `ROOT/shots/`. A slide is done when:

- nothing touches the footer rule and nothing is clipped;
- no line ends on one stray word, and neighbouring cards break their headings the same way;
- card tops, dividers and baselines line up across a row;
- the slide reads in five seconds: title, then one thing to look at;
- there is one accent per slide (a number, a navy panel, or a highlighted column), not three.

Local renders draw icons and arrows as plain stand-ins. Look at the published deck for the real ones.
