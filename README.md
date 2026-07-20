# Oceanus OSINT — VAST 2025 Mini-Challenge 3

Visual analytics dashboard built for the **VAST 2025 Mini-Challenge 3**: a knowledge graph of
intercepted radio communications around the island of Oceanus, analysed to expose an illegal
logistics network operating behind a tourism front.

Visual Analytics course project — University of Pisa, Prof. Salvatore Rinzivillo.
Author: Filippo Del Rosso.

**Target user (persona):** Clepper Jensen, investigative journalist. Not a graph expert — every
view has to be readable without knowing what a Louvain community or a cosine similarity is.

---

## Running it

Open **`dashboard/index.html`** by double-clicking it. No server, no build step, no install.

The data is loaded through a plain `<script src="data.js">` tag, so it works from `file://`
without running into CORS. All libraries (Vue 3, D3 v7, d3-sankey, Tailwind) come from CDNs, so
the first load needs an internet connection.

---

## Folder structure

```
├── dashboard/              THE DELIVERABLE — the dashboard itself
│   ├── index.html            single-file app: data model + D3 charts + Vue state
│   └── data.js               generated — the graph plus all offline-computed fields
│
├── pipeline/               data preparation, numbered in EXECUTION ORDER
│   ├── 01_ingestion.ipynb          raw graph -> cleaned, enriched JSON
│   ├── 02_topic_model.py           BERTopic topics + "about" mentions + first communities
│   ├── 03_sender_resolution.py     who really sent each message (Task 3)
│   └── 04_communities.py           recomputes communities on the corrected attribution
│
├── data/
│   ├── raw/                  challenge data as distributed (MC3_graph.json, schema, brief)
│   └── processed/            vast_mc3_optimized.json (pipeline working copy) + CSV extracts
│
├── report/
│   └── Report_VAST_MC3_DelRosso.docx   the written report
│
└── docs/
    ├── design_rationale.md   design decisions, course alignment, limits & assumptions
    ├── storyboards/          one storyboard per MC3 task
    └── mockups/              early design mockups
```

---

## The data pipeline

The four steps must run **in order** — this is why they are numbered. Each one rewrites both
`data/processed/vast_mc3_optimized.json` and `dashboard/data.js`.

```bash
jupyter notebook pipeline/01_ingestion.ipynb   # raw graph -> optimized JSON
python pipeline/02_topic_model.py              # BERTopic topics    (bertopic, umap, hdbscan)
python pipeline/03_sender_resolution.py        # sender/recipient   (transformers, torch)
python pipeline/04_communities.py              # communities        (networkx)
```

Why the order matters: step 2 computes communities using the **raw radio metadata**, because the
corrected attribution does not exist yet. Step 3 produces that correction, and step 4 recomputes
the communities on top of it. **Stopping after step 2 leaves the dashboard showing the wrong
factions.**

The pipeline is only needed to *regenerate* the data. `dashboard/data.js` is committed, so the
dashboard runs as-is without executing any of it.

---

## The four tabs answer the four MC3 tasks

| Tab | MC3 task | What it shows |
|-----|----------|---------------|
| 1 — Temporal Patterns | Task 1: temporal patterns | Day × hour heatmap of the 584 messages, plus a "who influences whom" panel inferring conversational triggers from timing |
| 2 — Factions | Task 2: communities and topics | Force-directed communication network, 5 Louvain factions, per-group topics and corruption events |
| 3 — Pseudonyms | Task 3: entity resolution | Behavioral similarity pseudonym × entity, radio-vs-text confusion matrices, and the network re-drawn with aliases collapsed |
| 4 — Dossier | Task 4: profiling Nadia Conti | Ego-network, evidence timeline, corruption events over time, and the 38-message evidence chain with the incriminating phrases highlighted |

---

## The central methodological decision

The dataset's core difficulty is deliberate, and it *is* Task 3: **the radio metadata about who
sent each message are frequently wrong.** They contradict the message text in 177 of 584 cases
(30%), including 31 impossible self-loops such as `Davis -> Davis`, where the text plainly reads
*"Davis, Mako here"*.

The rule adopted here — applied once in `DataModel.init()` and mirrored in `04_communities.py`,
so the frontend and the pipeline cannot disagree:

> Radio procedure forces operators to open with a formula naming **both** roles
> (*"Davis, Nadia here"*, *"Green Guardians, Sentinel reporting"*, *"V. Miesel HQ to Nadia"*).
> When one of those five formulas is present — 541 of 584 messages — **the text wins and
> corrects the metadata**. Otherwise the radio metadata stand.

Weaker extractions (generic regexes, BERT question-answering) are recorded in the data but are
**never** used to correct anything: they are noisy, and treating them as evidence would
manufacture doubt where a transparent rule already gives a clean answer.

This is not a cosmetic fix. On the raw metadata the top sender is `Green Guardians` with 44
messages — an artefact of self-loops in which it is actually the *recipient*. After the
correction it leaves the top five and `Mako` rises from 35 to 52. The heatmap, the network, the
factions and the dossier all change accordingly.

Where the dashboard corrects a value it always **says so and shows the original** (the light-blue
"corrected by the text" badge in Tab 4), so no correction is silent.

---

## Reading the code

`dashboard/index.html` is a single file in three blocks, in this order:

1. **`DataModel`** — the data layer. Derives everything the views need from the raw graph and
   knows nothing about pixels. The attribution rule lives here, which is what keeps all four tabs
   consistent with one another.
2. **`D3Charts`** — the rendering layer. One method per chart; reads from `DataModel`, writes SVG.
3. **Vue app** — state: the active tab and the filters, redrawing charts when they change.

Heavy derivations that need real ML (BERTopic, BERT extraction, Louvain) run offline in
`pipeline/` and arrive pre-computed in `data.js`; everything cheap enough to recompute on the fly
is derived in JavaScript so that filtering stays interactive.

The non-obvious parts carry explanatory comments in place.

## Limits and assumptions

Stated in full in `docs/design_rationale.md`. The four load-bearing ones:

- **The canonical preamble is reliable.** The whole correction rests on operators following radio
  procedure. If an operator lied in the preamble, the dashboard believes the lie.
- **The keyword rules are in English** and were calibrated on the actual message texts. They are
  transparent and auditable, but they are keyword rules, not semantic understanding.
- **Alias matches are claims, not facts.** The graph contains no "is-alias-of" relation, so every
  match in Tab 3 ships with the evidence it rests on and can be rejected by the reader.
- **The topic labels are curated.** BERTopic produces keyword lists; the human-readable names were
  assigned by hand after reading each cluster.
