# Church of Divine Electricity

Drafts for a Colorado church: a static website, governance papers, a launch checklist, and a small set of marks. Nothing here is filed, adopted, or tax-exempt. The founders reviewing it are David “Dave” Michael Patchanian Jr. and Dylan K.

Dylan lives in Colorado. The church’s place, as far as this repository will say, is Colorado. No city, street, phone number, or worship time is invented. Brackets in the documents are blanks on purpose.

This is not legal advice. A Colorado attorney who works with nonprofit corporations and churches should review the papers in `docs/` before anyone signs or files.

## What is where

| Path | What it is |
| --- | --- |
| `site/` | The public website. Plain HTML, CSS, and a short script. No build step. |
| `docs/governance/` | Articles, bylaws, policies, a statement of faith, and meeting templates. Each one is marked DRAFT. |
| `docs/launch/` | The launch checklist, a twelve-month budget template, the building-fund plan, and legal guardrails. |
| `brand/` | Logo concepts, the color tokens, and notes on type. |
| `.github/workflows/pages.yml` | Deploys `site/` to GitHub Pages. |

Start with [docs/governance/00-read-this-first.md](docs/governance/00-read-this-first.md) and [docs/launch/launch-checklist.md](docs/launch/launch-checklist.md). The checklist uses Colorado’s Revised Nonprofit Corporation Act, the Secretary of State’s current fee schedule, the charitable solicitations exemption for churches, the Department of Revenue sales-tax certificate, and the Division of Property Taxation’s religious exemption and annual report. It also records that IRS Form 1023 is optional for churches, costs $600 if you file it, and that churches cannot use Form 1023-EZ.

## The website

Pages, all marked DRAFT:

- Home
- Vision
- Beliefs
- Gatherings and rites, including the Closing of the Circuit and a year wheel with no set hours
- Ministries, including a Tree of Life map, Power for Neighbors, and Skate Sanctuary
- Building fund, with the donation control disabled
- Get involved, with a Formspree placeholder that does not send
- Privacy

The type is Fraunces and Newsreader, loaded from Google Fonts, with a system fallback. The privacy page says so. The pages send `noindex` until someone removes that tag on purpose.

### Preview on your own computer

From the repository root:

```bash
python3 -m http.server 8080 --directory site
```

Then open `http://127.0.0.1:8080/`. Opening an HTML file directly also works. The form will not deliver mail either way.

### Publish on GitHub Pages

The workflow runs on a push to `main`. It uploads only the `site/` directory and deploys it with GitHub’s Pages actions.

After this repository is on GitHub:

1. Open **Settings → Pages**.
2. Under **Build and deployment**, set **Source** to **GitHub Actions**.
3. Merge the site to `main`, or run the workflow by hand from the Actions tab.
4. The live URL will be the one GitHub shows on that Pages screen. It will still be a draft. Remove the `noindex` tag and the draft banner only when the founders mean the public to treat the site as real.

The donation button is `aria-disabled` and points nowhere. The contact form posts to `https://formspree.io/f/YOUR_FORM_ID`. Replace `YOUR_FORM_ID` with a form the church controls, or change the form’s action to a real `mailto:` once an address exists. Do not turn on either one until the launch checklist’s solicitation step is done.

## Brand

Marks in `brand/` are concepts: a tree whose trunk is a stroke of lightning, a seal without a founding year, and a wordmark. Lightning in this palette is honey-colored, not neon. Notes on color and type are in [brand/README.md](brand/README.md).

## A boundary, said once here

The vision talks about mycelium as the living net in the soil. The legal guardrails explain Colorado’s Natural Medicine Health Act and the federal law that still treats psilocybin as a Schedule I substance. The draft bylaws forbid the church to possess, share, sell, or administer natural medicine. Church status is not a federal exemption. Read [docs/launch/legal-guardrails.md](docs/launch/legal-guardrails.md) before changing that.
