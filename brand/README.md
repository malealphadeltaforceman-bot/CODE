# Brand drafts

DRAFT for Dave Patchanian and Dylan K. Marks, colors, and type for the Church of Divine Electricity. Nothing here is a registered trademark. The name still has to be checked for availability on the Colorado Secretary of State records before anyone files.

The feeling to protect: wood, trees, paper, and a warm spark. Handmade. Not a technology company. Lightning in this palette is honey and amber. It is not electric blue, not a circuit-board green, and not a neon bolt.

## Marks

| File | Use |
| --- | --- |
| `logo-living-circuit.svg` | Primary mark. A tree whose trunk is also a single stroke of lightning, with ten spheres in the canopy. |
| `logo-seal.svg` | A round seal for a letterhead or a wax-stamp feeling. No founding year, because none has been claimed. |
| `logo-wordmark.svg` | The name, with a small branch inside the O. |

Leave clear space around the mark about the width of the trunk. Do not recolor the spark blue. Do not add a city, a street, or a year until the board has them.

The public site in `/site` draws a cousin of the living-circuit mark in the page header so the site does not depend on this folder when it is published.

## Color

Tokens live in `palette.css`. Ink on paper is the reading combination. Gold is for rules, nodes, and the lamp, not for paragraphs of text. Clay (`#8e3f28`) on paper is the button color; the light gold (`#e4b15c`) fails contrast if it is used as text.

| Token | Hex | Role |
| --- | --- | --- |
| Paper | `#f3eadc` | Page |
| Card | `#fbf6ee` | Raised paper |
| Ink | `#2a2118` | Text |
| Ink soft | `#5c4a3a` | Secondary text |
| Bark | `#4a2e1f` | Header, strong lines |
| Clay | `#8e3f28` | Actions |
| Gold | `#e4b15c` | Spark, lamp, rules |
| Gold deep | `#c4892e` | Rules that must stay visible |
| Moss | `#24382c` | Links, the pledge band |
| Moss mid | `#3d5c45` | Kickers |
| Sap | `#6d8b62` | Paths between spheres |

## Type

The site loads two open-license faces from Google Fonts, with a system fallback if the request fails:

- **Fraunces** for headings. It is a soft old-style serif with a little irregularity, closer to a cut of type than to a user-interface font.
- **Newsreader** for body text. It is a text serif meant for long reading.
- **Avenir Next, Segoe UI, Gill Sans** (already on many computers) for small labels, so the navigation stays crisp.

If the board later wants the site to make no request to Google, both families can be self-hosted under the SIL Open Font License. Until then, the privacy page says the font request happens.

Worship, music, and handmade art are a different question from the type on a notice board. See the Handmade Pledge on the site. These fonts are for the draft website, not a substitute for a human voice in the rite.
