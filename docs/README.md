# AASE — Documentation and Deliverables

Capstone deliverables for **AASE: Agent Autopsy & Self-Evolution Engine**.

G B Abhilash (PES1PG25CA064) · MCA, PES University · Guide: Ms. Pooja T S

## Contents

### `report/`
The Phase 1 capstone report (46 body pages).

- `AASE_Capstone_Phase1_Report.docx` / `.pdf` — the built report.
- `main.js` — assembles the document; run with `node main.js`.
- `build_report.js` — shared layout helpers (headings, tables, captions, page setup).
- `prelim.js` — front matter: title page, certificate, declaration, acknowledgment, abstract, table of contents, list of tables, list of figures.
- `ch1.js` … `ch10.js` — one module per chapter.
- `appendixA.js` — bibliography. `appendixB.js` — user manual.
- `fig1_arch.py`, `fig2_flow.py`, `fig3_usecase.py`, `fig4_sequence.py` — matplotlib figure generators.
- `fig5_class.dot`, `fig6_docstruct.dot` — Graphviz figure sources.
- `figs/` — generated figures and console screenshots used by the report.
- `guideline.md` — the department's formatting requirements.

### `paper/`
Publication draft derived from the report.

- `AASE_Paper.docx` / `.pdf`
- `paper.js` — build script.
- `paper_extract.md` — extracted text.

### `presentation/`
- `AASE_phase_3.pptx` / `.pdf` — 41-slide review deck.
- `flow_ppt.png` — process-flow diagram, shared with the report's Figure 5.2.

## Rebuilding

The report and paper are generated, not hand-edited. Edit the chapter modules, then:

```bash
cd docs/report
node main.js                    # writes AASE_Capstone_Phase1_Report.docx
python3 fig1_arch.py            # regenerate a figure if its script changed
```

Page numbers in the table of contents, list of tables and list of figures are
hardcoded in `prelim.js`. Any edit that changes pagination means re-checking them
against the rendered PDF before the document is considered correct.
