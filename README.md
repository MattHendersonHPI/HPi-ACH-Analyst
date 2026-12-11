# HPi ACH Analyst

A local desktop tool for Richards J. Heuer Jr.'s Analysis of Competing Hypotheses. It is for private investigators and analysts who want a clear matrix, two transparent inconsistency scores, and files that never leave the computer.

This is an independent implementation of the method. It is not affiliated with the author, the CIA, or PARC, and it does not copy the old PARC interface.

The interface is PyQt6. The matrix needs per-cell colors, keyboard scoring, and a stable layout. Those are ordinary in Qt. A table workaround on top of FreeSimpleGUI would be larger and harder to keep correct, so PyQt6 is the simpler program.

## Install

Python 3.10 or newer.

```powershell
cd C:\Projects\ACH
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run

Double-click `HPi ACH Analyst.bat`. It uses `.venv\Scripts\pythonw.exe` when that environment exists, and `pythonw` otherwise, and it opens the window without leaving a console on screen.

From this folder you can also run:

```powershell
python main.py
```

or `python -m ach_analyst`.

The first launch creates a project folder at `Documents\HPi ACH Analyst`. Change it from the Projects page. If this computer already had ACH Analyst settings, those are copied to `%APPDATA%\HPi ACH Analyst\settings.json` and the existing project folder is left where it is. Window size, theme, and the last opened file live in that settings file. There is no account, no telemetry, and no network call.



## What the program does

- Projects are one JSON file each. Create, open, save, save as, and delete.
- Hypotheses have a title, a description, and notes. Reorder them with Up and Down.
- Evidence has a description, a source type, an optional date, credibility, relevance, and notes. Archive an item to keep it without scoring it.
- The matrix is hypotheses across the top and evidence down the side. Click a cell to cycle CC, C, N, I, II, NA. The number keys 1–5 set a score and move down the column.
- Inconsistent cells are highlighted. Sort rows by entry order, diagnosticity, credibility, relevance, or date.
- Summary ranks hypotheses, shows which cells added points, and lists items that would change the order if set aside.
- Export a Markdown or PDF report from File or from the Summary page.
- The Tutorial walks the eight steps. File → Load example opens two fictional practice files: a summit postponement, and a warehouse injury claim. Reset example restores the built-in version of an example you loaded. The file on disk changes only when you save.

## Scores

Both numbers are rough guides. They are not probabilities.

**Raw inconsistency.** I adds 1. II adds 2. CC, C, N, and NA add nothing. Archived evidence is ignored.

**Weighted inconsistency.** Evidence weight = credibility × relevance. Low = 0.7, Medium = 1.0, High = 1.4. I adds 1 × weight. II adds 2 × weight. High × High is 1.96, so a II on that item adds 3.92.

Hypotheses are ordered by weighted inconsistency, lowest first. Equal weighted scores share a rank.

Lowest inconsistency is tentatively most likely. Analyst judgment overrides the numbers. A score of zero means nothing was scored inconsistent. It does not mean the hypothesis is proven.

Diagnosticity is only a way to sort evidence. It is higher when an item is inconsistent with some hypotheses and not others. The sensitivity list reruns the scores with each active item removed, one at a time. High means the lead changes.

## Keyboard

| Shortcut | Action |
| --- | --- |
| Ctrl+N | New project |
| Ctrl+O | Open |
| Ctrl+S | Save |
| Ctrl+Shift+S | Save as |
| Ctrl+1 … Ctrl+6 | Projects, Hypotheses, Evidence, Matrix, Summary, Tutorial |
| F1 | Tutorial |
| Delete | Delete the selected hypothesis or evidence (asks first) |
| Ctrl+Up / Ctrl+Down | Reorder the selected row |

In the matrix: 1 CC, 2 C, 3 N, 4 I, 5 II, 0 or Backspace NA. Click cycles forward. Shift+click cycles backward. Right-click chooses a score.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

## Build a single .exe

Install PyInstaller in the same environment, then:

```powershell
pip install pyinstaller
.\build_windows.bat
```

The executable is `dist\HPiACHAnalyst.exe`. The first start is slower than later starts, which is normal for a one-file build. Case files are still written to the project folder you choose, not into the exe.

## Layout

```
main.py                 launch
ach_analyst/models.py   project, hypothesis, evidence
ach_analyst/scoring.py  both scores, rank, diagnosticity, sensitivity
ach_analyst/storage.py  JSON read and write
ach_analyst/examples.py practice matrices
ach_analyst/export_md.py
ach_analyst/export_pdf.py
ach_analyst/gui/        windows and pages
```

SQLite is not included. The JSON file is the whole project, which keeps a later storage option from having to invent a second source of truth.
