# Slide types and the spec format

A deck is one JSON file (the spec). `scripts/deck.py build` turns it into the Slides files. You never write slide HTML by hand unless you use `raw`.

## The spec

```json
{
  "title": "Herasight PGT-M for Example Fertility",
  "footer": "Herasight for clinics",
  "about": "One line on what the deck is (used as its description)",
  "audience": "REI physicians and embryologists",
  "evergreen": true,
  "slides": [
    {"type": "cover", "title": "Monogenic testing, *without the wait*", "lead": "...", "clinic": "Example Fertility", "notes": "..."},
    {"use": "pgtm"},
    {"use": "pgta/pgtaincluded"},
    {"use": "neurorisk", "skip": ["nrodds"]},
    {"type": "cards", "title": "...", "cards": [...], "notes": "..."},
    {"use": "close"}
  ]
}
```

- `footer` is the default eyebrow and footer label. A `section` slide changes both for the slides that follow it.
- `evergreen: false` allows a date on the cover.
- `allow: ["fee"]` (deck or slide) silences a check for a word you have confirmed is fine.
- `extra_css: "file.css"` adds styles for `raw` slides.

### Reusing approved slides

- `{"use": "module"}` inserts every slide of a module. `"only": [...]` or `"skip": [...]` filter by slide id.
- `{"use": "module/slide-id", "title": "..."}` inserts one slide; any other field overrides the module's.
- A module used without its own `section` slide still shows its own name in the eyebrow and footer (the module's `label`).
- `python3 scripts/deck.py list` prints every recipe, module and slide id.

### Fields every slide takes

| Field | Meaning |
|---|---|
| `notes` | Speaker notes. Required. |
| `title`, `eyebrow` | Header. Eyebrow defaults to the current section. |
| `foot` or `source` | Replaces the footer label, for a footnote or a citation. |
| `id` | Slide id (defaults to a slug of the title). |
| `bg` | `"paper"` for the alternate background, `""` for light. Each type has a sensible default. |
| `reveal` | `true` on cards, panels, steps, checks: items appear one per click. |
| `hidden` | Keep the slide in the deck but skip it when presenting. |
| `status`, `pending`, `based_on`, `change` | For the change file. `pending` is a list of `{"claim": "...", "signoff": "Mat"}`. |

### Text

- `*italic*` for the stressed phrase in a cover, section, statement or quote. `**bold**` in body text, sparingly.
- `\n` forces a line break. Otherwise the builder balances headlines and prevents orphans.
- Straight quotes become curly. Never type an em dash.

## Types

### Openers and closers

| Type | Fields | Use for |
|---|---|---|
| `cover` | `title`, `lead`, `eyebrow` (default "For IVF clinics"), `chips` (list of test names), `clinic`, `clinic_logo` (asset key), `date` | First slide. With `clinic` it reads "Prepared for …". |
| `section` | `title`, `lead`, `label` (short name; sets eyebrow and footer for what follows), `points` (two `{eyebrow, text}` panels), `foot` | Opens a topic. Gets a large numeral and, with 2 to 6 sections, a tracker along the bottom. |
| `agenda` | `items`: list of `{t, d}` or strings | What the session covers. 3 to 6 items. |
| `close` | defaults to Book a call with QR, contacts, legal line. Override `title`, `lead`, `eyebrow`, `contacts` | Always last. Use `{"use": "close"}`. |

### One idea

| Type | Fields | Use for |
|---|---|---|
| `statement` | `text`, `sub`, `eyebrow`, `tone` (`accent` blue, `dark`, `paper`, `light`) | The one sentence the audience should leave with. Once or twice per deck. |
| `quote` | `text`, `who`, `role`, `tone` | A real, attributable quote. Never invent one. |
| `stats` | `stats`: 1 to 3 of `{big, label, note}`; `side` (side card); `note` (callout) | Headline numbers. One stat alone is set very large. |
| `image` | `img` (asset key), `alt`, `label`, `main`, `body`, `ticks`, `side` (`"right"` puts the image right), `fit` (`contain`) | A photo with a short message beside it. |
| `figure` | `img`, `alt`, `side` (side card), `source`, `fit` (`cover`) | A chart or figure that needs most of the slide. |

### Lists and structure

| Type | Fields | Use for |
|---|---|---|
| `cards` | `cards`: 2 to 5 of `{name, h, sub, body, ticks, icon, num}`; `numbered`; `note` | The workhorse. `name` is a large serif product name; `ticks` is a short list; `icon` is one of the names below. |
| `panels` | `panels`: 2 of `{eyebrow, text, sub}` | Two bold statements side by side on navy. |
| `tones` | `panels`: 3 of `{eyebrow, big, cap, lines}` | Three tiers in navy, slate, sky (for example three resolutions). |
| `checks` | `items`: `{label, sub}`; `callout` `{label, text}` | "Included" lists with check marks. |
| `steps` | `steps`: 4 to 6 of `{name, who, detail}` | A process with owners, as numbered rows. |
| `timeline` | `items`: 3 to 5 of `{when, h, text}`; `note` | A sequence over time, left to right. |
| `flow` | `steps`: 3 of `{name, text, art}`; `art` is `dots`, `weights` or `scale` | Three stages joined by arrows, each with a small drawing. |
| `tree` | `root` `{name, sub}`; `leaves`: 2 to 4 of `{name, text, tag}` | One thing that leads to several. |
| `team` | `people`: `{img, name, role, bio}`; `lead` | Headshots. Keys for bundled photos are listed below. |

### Comparison and data

| Type | Fields | Use for |
|---|---|---|
| `versus` | `us` `{big, sub}`, `them` `{label, text}`, `why` `{eyebrow, main, sub}`, `needs` `{eyebrow, items:[{h, body}]}` | One head-to-head number with the reason beside it. |
| `table` | `columns`, `rows`, `us` (index of the Herasight column, default 1), `widths`, `note` | Feature comparison. At most 8 rows. Say "Others", never a name. |
| `pairs` | `legend` (two labels), `rows`: `{label, a, b}`, `max`, `side` | Paired bars: without vs with. Sky is the baseline, navy is Herasight or "with". |
| `bars` | `rows`: `{label, value, display, highlight}`, `base`, `max`, `caption`, `side` | Ranked horizontal bars. |

Side cards (`side`) take `eyebrow`, `lead`, `big`, `h`, `text`, `lines`, `note`, and `navy: true` for a dark card.

### Anything else

`raw` takes `html` (a full `<section>…</section>`) or `file` (path to one). Use it for a one-off diagram or a slide borrowed from another deck. The builder swaps in the v2 header and footer and keeps the rest. Rules for hand-written slides are in `style-guide.md` section 6.

## Icons

`icon` on a card takes one of: Activity, Book, Chart, Chat, Check, CheckCircle, Clock, Cloud, Code, Database, Globe, GraduationCap, Home, Key, Lightbulb, Lightning, Link, Lock, PaperPlane, Play, Search, Settings, Star, ThumbsUp, Tool, Trust, Users, Verified, Warning, Wrench. Use icons on at most one or two slides in a deck, and on every card of that slide or none.

## Images

Every image is an asset key. The builder writes `ROOT/assets.json` with one entry per key and tells you which still need uploading.

| Key | Bundled file |
|---|---|
| `logo_navy`, `logo_white`, `qr` | `assets/brand/` (used automatically by headers, cover and close) |
| `tobias`, `alex`, `spencer`, `jeremy`, `mamad`, `ivan` | `assets/people/` (science team) |
| `justin`, `jennifer`, `katherine`, `candace`, `marybeth`, `james` | `assets/people/` (lab team) |
| `lab_staff`, `lab_long`, `lab_short` | `assets/photos/` |

For any other image (a clinic logo, a chart), pick a key, use it in the spec, and add `"key": {"file": "/abs/path.png", "url": ""}` to `assets.json`. After `upload_asset`, put the returned `/_blob/…` path in `url` and build again.

## Borrowing slides from an existing deck

`python3 scripts/deck.py borrow DIR --as NAME [--slides a,b,c] --artifact SLUG` turns slides fetched from another Slides deck (the folder `read_file` saved, holding `project/`) into a module of `raw` slides. They keep their own layout and take the v2 header and footer. Their pictures live in the source deck: copy them into the new deck with `copy_asset` (ten ids per call; the ids are listed under `blobs` in `assets/modules/NAME.json`). The bundled `science` module was made this way from the intro deck.
