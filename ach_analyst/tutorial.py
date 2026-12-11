"""Short walkthrough of the eight ACH steps, written for this program.

The step order follows Richards J. Heuer Jr.'s Analysis of Competing Hypotheses.
The wording is original to this application.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TutorialStep:
    number: int
    title: str
    body: str
    try_this: str
    # Index into the main window's pages. None stays on the tutorial.
    page_index: int | None
    page_label: str


def tutorial_steps() -> list[TutorialStep]:
    return list(STEPS)


STEPS = (
    TutorialStep(
        number=1,
        title="Identify the hypotheses",
        body=(
            "Write down the plausible answers to the question, including the ones you currently doubt. "
            "Phrase each one so that, as far as you can, only one of them could be true. "
            "The program will not enforce that. Overlapping hypotheses are allowed, and they make the "
            "later scores muddy, because one piece of evidence then has to be scored against two stories "
            "that could both be true.\n\n"
            "Include an alternative you do not like. ACH is a contest among explanations, and a contest "
            "with one contestant is a briefing you have already written. Avoid a leftover bin called "
            "\"other\" unless you can say what it actually is. A vague extra hypothesis collects unexplained "
            "evidence and looks artificially consistent."
        ),
        try_this="Add at least three hypotheses. Put the precise claim in the description, not only a short title.",
        page_index=1,
        page_label="Open hypotheses",
    ),
    TutorialStep(
        number=2,
        title="List the evidence and the arguments",
        body=(
            "List the items that bear on the question: observations, documents, statements, "
            "things that are missing, and the assumptions you are actually using. "
            "Say what each item is, in a sentence a colleague could check.\n\n"
            "Rate credibility and relevance separately, as High, Medium, or Low. "
            "Credibility is how much trust you put in the item being what it appears to be. "
            "Relevance is how directly it bears on this question. An item can be solid and still "
            "barely relevant, or relevant and thinly sourced. Those two ratings become the weight "
            "used in the weighted score: Low 0.7, Medium 1.0, High 1.4, multiplied together.\n\n"
            "Label assumptions as assumptions. Leaving an assumption unlabeled is how it turns into "
            "a fact halfway through the file."
        ),
        try_this="Add the evidence. Set the source type, credibility, and relevance before you score anything.",
        page_index=2,
        page_label="Open evidence",
    ),
    TutorialStep(
        number=3,
        title="Build the matrix, one item at a time",
        body=(
            "Take one evidence item. For each hypothesis, ask only this: if this hypothesis were true, "
            "how well would this evidence fit? Score that cell, then move to the next hypothesis. "
            "Do not pick a favorite column and color it to match a conclusion you already hold.\n\n"
            "CC is strongly consistent. C is consistent. N is neutral or not applicable: you judged the "
            "cell, and it does not bear. I is inconsistent. II is strongly inconsistent. "
            "NA means you have not judged the cell yet. NA is not a soft version of consistent, "
            "and it is not the same as N.\n\n"
            "Evidence is diagnostic when it fits some hypotheses and conflicts with others. "
            "Evidence that fits every story, or that conflicts with every story, does not help you choose. "
            "The diagnosticity sort is a guide to which rows are doing that separating work. "
            "It is not a third score on the hypothesis."
        ),
        try_this="Score the matrix. Click a cell to cycle, or use keys 1 to 5. Inconsistent cells are highlighted.",
        page_index=3,
        page_label="Open the matrix",
    ),
    TutorialStep(
        number=4,
        title="Refine the matrix",
        body=(
            "Look again at items that received the same kind of score in every column. "
            "They are not helping the comparison. Archive them if they should stay in the file "
            "without affecting the scores. Delete them only if they do not belong in the file at all.\n\n"
            "Reconsider the hypotheses at the same time. Split a hypothesis that is hiding two different "
            "claims. Drop one that no evidence you can realistically get will ever touch, and say that "
            "you dropped it. Add a hypothesis if the evidence is pointing at a possibility you left out. "
            "Refining is part of the analysis, not a failure of the first draft."
        ),
        try_this="Archive one non-diagnostic item and confirm the column scores do not move.",
        page_index=2,
        page_label="Open evidence",
    ),
    TutorialStep(
        number=5,
        title="Draw a tentative conclusion from what does not fit",
        body=(
            "Prefer the hypothesis with the least inconsistency, not the one with the longest list of "
            "consistent cells. Evidence is often consistent with several stories. Inconsistency is what "
            "narrows the set.\n\n"
            "Read both scores. The raw score counts each I as 1 and each II as 2. The weighted score "
            "multiplies those points by credibility × relevance, so a thin assumption cannot outweigh "
            "a well-sourced contradiction unless you rated that assumption as if it were solid.\n\n"
            "A low score is not proof. It means the evidence you entered has not knocked that hypothesis "
            "down. A zero means nothing was scored inconsistent with it. Say what you believe in ordinary "
            "language, say what is still open, and if you disagree with the order, write down why. "
            "That disagreement is a finding. It usually means a cell, a weight, or a missing hypothesis "
            "needs another look."
        ),
        try_this="Read the ranked list and the breakdown of which cells added points under the lead.",
        page_index=4,
        page_label="Open the summary",
    ),
    TutorialStep(
        number=6,
        title="See what the conclusion depends on",
        body=(
            "Ask which few items the order actually depends on. If setting one item aside would change "
            "the lead, that item is critical. Go back to its source, its date, and its credibility "
            "before you treat the order as something you would brief.\n\n"
            "The sensitivity list reruns the scores with each active item removed, one at a time. "
            "High means the lead changes. Medium means some other rank changes. Low means a score "
            "moves and the order does not. The list cannot answer the other question you still have "
            "to ask yourself: what if this item is real, but means something else?"
        ),
        try_this="On the summary, find any item marked High and re-read it on the evidence page.",
        page_index=4,
        page_label="Open the summary",
    ),
    TutorialStep(
        number=7,
        title="Report the whole set",
        body=(
            "Report the relative standing of every hypothesis you considered, including the ones that "
            "look unlikely and the evidence that makes them unlikely. A reader of the report should be "
            "able to see the question, the matrix, both scores, and your judgment, and should be able "
            "to disagree with you from the same page.\n\n"
            "State the limit in the report, not only in your head: the lowest inconsistency is "
            "tentatively the most likely, and analyst judgment overrides the numbers. "
            "If the lead is thin, say it is thin. A confident tone on a 0.70-point gap is how a "
            "rough guide gets briefed as a measurement."
        ),
        try_this="Write the conclusion in your own words, then export a Markdown or PDF report.",
        page_index=4,
        page_label="Open the summary",
    ),
    TutorialStep(
        number=8,
        title="Say what you will watch",
        body=(
            "Write down what you would expect to observe if the leading hypothesis is right, and what "
            "you would expect to observe if the nearest alternative is right instead. Those are the "
            "indicators to collect next. Future evidence has a place to land, and you are less likely "
            "to notice only the items that flatter the lead.\n\n"
            "When something new arrives, add it to this project and score it against every hypothesis. "
            "Do not quietly delete a hypothesis because the case has moved on. Let the new evidence "
            "move it, and look again at the sensitivity list. Start a new project when the question "
            "itself has changed, not merely because the file feels settled."
        ),
        try_this="Fill in the indicators box with one observation that would raise the runner-up.",
        page_index=4,
        page_label="Open the summary",
    ),
)
