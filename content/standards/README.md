# Standards files

Each `*.json` file here is one standards framework, loaded by
`uv run python -m app.modules.standards.importer ../content/standards/<file>.json` (from
`backend/`). Imports are idempotent and keep standard ids stable, so item links survive a
re-import. Every file declares `provenance` (`official` needs a `source`); the placeholder guard
test checks this.

## qa-arabic-moehe-2018.json

The Qatar national Arabic language standards, KG to Grade 12 (MoEHE, 2018), with grades 11 and 12
in literary and scientific streams. Built by `tools/extract_moehe_arabic_2018.py` from the text
copy in the project's Qatar education library (source PDF hosted by ABEGS; the text copy's
SHA-256 is in `source.text_copy_sha256`). Re-running the tool on the same copy gives the same
file.

| What | Provenance | Notes |
|---|---|---|
| Domains, strands, codes, standards, outcomes, competencies | official | From pages 8-9 and 82-333. |
| Wording | official, `text_status: machine_extracted` | The PDF's Arabic fonts map some letters wrongly; a dictionary repair fixes common cases. Proof-read before quoting as official. Standards with `review` reasons are the first to check. |
| Domain weights (`framework.domain_weights`) | official | Appendix A, page 334. |
| Per-standard `weight` | unofficial_mapping | Appendix A column split equally between the standards that draw on it, normalised to 1 per grade (and stream). KG-3 word-and-sentence standards have no weight: the source teaches them through the other four domains. |
| `prerequisites` | unofficial_mapping | Same strand and number one grade down within a band; across bands (G3 to G4, G6 to G7) a hand-made strand bridge. For WS9's plans; never a score. |

Codes: `AR.<grade>.<strand>.<standard>[.<outcome>]`, grade `KG`, `G01`..`G10`, `G11L`, `G11S`,
`G12L`, `G12S`. The PDF prints codes right to left (`3.1.2` is strand 2, standard 1, outcome 3).
Strand numbers restart per band: KG-3 has 11 strands, 4-6 has 10, 7-12 has 20.
