# Document Type Routing

Classify each PDF before choosing an analysis schema and report structure.

## Detection Signals

| Type | Signals |
|---|---|
| **Academic paper** | Author block, abstract, DOI, references, IMRaD sections, venue header |
| **Technical report** | Org logo, report number, executive summary, appendices, no peer-review venue |
| **Whitepaper / product doc** | Product name, feature lists, architecture diagrams, marketing + technical mix |
| **Policy / brief** | Recommendations, stakeholder framing, short length, numbered policy points |
| **Manual / guide** | Step numbering, UI screenshots, procedure tables, version changelog |
| **Book chapter** | Chapter title, page range within larger work, fewer formal citations |
| **Slides / deck PDF** | Large type, sparse text, one idea per page, slide numbers |
| **Scanned / OCR-heavy** | Broken text layer, skew, poor `extracted_items` quality |

When type is ambiguous, ask the user or default to **general document** schema.

## Schema Selection

| Type | Analysis schema | Report emphasis |
|---|---|---|
| Academic paper | `academic` | Question, method, evidence, limits, takeaway |
| Technical report | `report` | Problem, approach, results, recommendations |
| Whitepaper | `whitepaper` | Claims, architecture, trade-offs, audience fit |
| Policy brief | `policy` | Context, options, recommendation, risks |
| Manual | `manual` | Purpose, workflow, key procedures, gaps |
| Book chapter | `chapter` | Argument arc, evidence, connection to broader work |
| General | `general` | Purpose, structure, key points, open questions |

## Slides and Poor Text Layers

- Slides: treat each page as a section; rely less on `figures`/`tables` caption matching.
- Scanned PDFs: note extraction quality in analysis JSON `extraction_notes`; consider OCR pre-processing only if the user requests it.

## Multi-Type Batches

When comparing documents of different types (e.g. paper + whitepaper), use `comparison.json` to foreground **complementary lenses** rather than forcing identical section headings in the report.
