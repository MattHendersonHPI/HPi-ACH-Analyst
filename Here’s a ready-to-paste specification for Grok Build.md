Here’s a ready-to-paste specification for Grok Build. It is written as a single clear prompt you can drop in.

---

**Grok Build Prompt: Modern ACH Desktop App**

Build a professional local desktop application called **ACH Analyst** that implements Richards Heuer’s Analysis of Competing Hypotheses (ACH) method from *Psychology of Intelligence Analysis*. Target users are private investigators and analysts who need a clean, modern tool they can share and run offline. Do **not** try to copy the old PARC ACH interface.

**Technology**
- Python 3.10+
- GUI: FreeSimpleGUI or PyQt6 (prefer FreeSimpleGUI if it keeps the code simpler and more maintainable)
- Data storage: local JSON files (one file per project) plus an optional SQLite option later
- Packaging: ready for PyInstaller so it can be distributed as a single .exe
- No internet required after install; everything runs locally

**Core Functionality**

1. **Projects**
   - Create, open, save, save-as, and delete projects
   - Each project has: title, question/problem statement, analyst notes, date created/modified
   - Store projects as JSON files in a user-chosen folder

2. **Hypotheses**
   - Add, edit, reorder, delete hypotheses
   - Each hypothesis: short title, longer description, optional notes
   - Encourage mutually exclusive hypotheses (UI reminder only)

3. **Evidence**
   - Add, edit, reorder, delete evidence items
   - Fields for each evidence item:
     - Description
     - Source / type (dropdown: hard evidence, assumption, logical deduction, absence of evidence, open source, confidential, other)
     - Date (optional)
     - Credibility (High / Medium / Low)
     - Relevance (High / Medium / Low)
     - Notes
   - Ability to mark evidence as archived / non-diagnostic without deleting it

4. **Matrix**
   - Clear matrix view: hypotheses as columns, evidence as rows
   - Cell scoring options (dropdown or click-to-cycle):
     - CC (strongly consistent)
     - C (consistent)
     - N (neutral / not applicable)
     - I (inconsistent)
     - II (strongly inconsistent)
     - NA
   - Quick keyboard navigation and scoring if practical
   - Visual highlighting for inconsistent cells
   - Ability to sort evidence by diagnosticity, credibility, relevance, or date

5. **Scoring (transparent and classic)**
   Implement two scores, both clearly labeled as rough guides only:
   - **Raw Inconsistency Score**: count of I (=1) and II (=2) for each hypothesis. Ignore C, CC, N, NA.
   - **Weighted Inconsistency Score**:
     - Credibility weights: Low = 0.7, Medium = 1.0, High = 1.4
     - Relevance weights: Low = 0.7, Medium = 1.0, High = 1.4
     - Evidence weight = Credibility × Relevance
     - For each I cell: add (1 × evidence weight)
     - For each II cell: add (2 × evidence weight)
   - Display both scores under each hypothesis column
   - Rank hypotheses from lowest weighted inconsistency (most likely) to highest
   - Explicit UI note: “Lowest inconsistency is tentatively most likely. Analyst judgment overrides the numbers.”

6. **Analysis Aids**
   - Summary panel showing ranked hypotheses with scores
   - Simple sensitivity helper: highlight evidence items that, if removed or changed, would most affect the ranking
   - Notes field for overall conclusions and indicators to watch
   - Ability to export a clean report (Markdown or PDF) containing the question, hypotheses, matrix, scores, and analyst notes

7. **Tutorial & Examples**
   - Built-in interactive tutorial that walks through the classic 8 steps with short explanations
   - At least two pre-loaded example projects:
     1. A classic intelligence-style example (e.g., simplified version of a known case or Heuer-style scenario)
     2. A practical private-investigation example (infidelity, missing person, or workers’ compensation fraud style)
   - Ability to reset an example or load a blank project

**Professional UI Requirements**
- Clean, modern, dark-mode-friendly interface
- Readable fonts, good spacing, clear section headers
- Left or top navigation: Projects | Hypotheses | Evidence | Matrix | Summary | Tutorial
- Status bar showing current project and last saved time
- Consistent professional color scheme (neutral blues/grays, high contrast)
- No clutter; prioritize the matrix and scores
- Window size should remember last position/size

**Additional Requirements**
- All data stays local; no telemetry or cloud calls
- Clear error handling and confirmation dialogs for deletes
- Keyboard shortcuts for common actions (Ctrl+S save, Ctrl+N new project, etc.)
- Help menu with short methodology reminder linking to the 8 steps
- Code should be well-structured, commented, and easy to maintain or extend
- Include a requirements.txt and a simple README with install/run instructions

**Deliverable**
Produce a complete, working application that can be run with `python main.py`. Structure the code into logical modules (models, scoring, GUI, export, examples). Make the first version solid and professional rather than feature-complete with every possible extra.

Start by creating the project structure, data models, scoring engine, and a functional matrix interface. Then add examples, tutorial, and export.
