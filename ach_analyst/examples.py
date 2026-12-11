"""Two fictional practice projects.

The matrices live here as tables so a change to a cell is visible in review.
Names, places, and documents are invented. They are training files, not cases.
"""

from __future__ import annotations

from ach_analyst.models import Project

# Hypothesis ids are stable so tests and the sensitivity notes can name them.
ILLNESS = "sh-illness"
DOMESTIC = "sh-domestic"
EMBARRASSMENT = "sh-embarrassment"
SIGNAL = "sh-signal"
SECURITY = "sh-security"

TOTAL = "ch-total"
EXAGGERATED = "ch-exaggerated"
PREEXISTING = "ch-preexisting"
FABRICATED = "ch-fabricated"

SUMMIT_QUIET = "se-quiet-capital"
CLAIM_HISTORY = "ce-recent-history"


def example_catalog() -> list[tuple[str, str, str]]:
    """(key, title, one-line description) for menus."""
    return [
        (
            "summit",
            "Summit postponement",
            "A minister postpones a summit on 48 hours' notice. Five competing explanations.",
        ),
        (
            "claim",
            "Warehouse injury claim",
            "A fictional workers' compensation file. Separate injury, exaggeration, history, and fraud.",
        ),
    ]


def build_example(key: str) -> Project:
    if key == "summit":
        return _summit()
    if key == "claim":
        return _claim()
    raise KeyError(key)


def _build(spec: dict) -> Project:
    project = Project.new_blank()
    project.title = spec["title"]
    project.question = spec["question"]
    project.analyst_notes = spec["analyst_notes"]
    project.conclusions = spec["conclusions"]
    project.indicators = spec["indicators"]
    project.example_key = spec["key"]
    hypothesis_ids: list[str] = []
    for hypothesis in spec["hypotheses"]:
        project.add_hypothesis(
            title=hypothesis["title"],
            description=hypothesis["description"],
            notes=hypothesis.get("notes", ""),
            hypothesis_id=hypothesis["id"],
        )
        hypothesis_ids.append(hypothesis["id"])
    for evidence in spec["evidence"]:
        scores = evidence["scores"]
        if len(scores) != len(hypothesis_ids):
            raise ValueError(
                f"{evidence['id']} has {len(scores)} scores for {len(hypothesis_ids)} hypotheses."
            )
        project.add_evidence(
            description=evidence["description"],
            source_type=evidence["source_type"],
            date=evidence.get("date", ""),
            credibility=evidence["credibility"],
            relevance=evidence["relevance"],
            notes=evidence.get("notes", ""),
            archived=evidence.get("archived", False),
            evidence_id=evidence["id"],
        )
        for hypothesis_id, score in zip(hypothesis_ids, scores):
            project.set_cell(evidence["id"], hypothesis_id, score)
    return project


def _summit() -> Project:
    return _build(
        {
            "key": "summit",
            "title": "Example: Summit postponement",
            "question": (
                "Why did Minister Dalca postpone the regional security summit "
                "less than 48 hours before it was due to open?"
            ),
            "analyst_notes": (
                "Fictional training scenario. The names and the reports are invented. "
                "Use it to practice disproof, diagnosticity, and sensitivity. "
                "The analysis date is 16 October 2026. The summit had been set for 17 October. "
                "The postponement was announced on 15 October."
            ),
            "conclusions": (
                "Fear of embarrassment is the least inconsistent explanation, and the lead is thin. "
                "Domestic crisis sits 0.70 weighted points behind it. That gap is the open-source "
                "picture of a quiet capital. If that picture is incomplete, domestic crisis takes the lead.\n\n"
                "Illness is the public story. It is a poor fit with a three-hour budget meeting on "
                "14 October and with logistics that were never stood down. A deliberate snub is a poor "
                "fit with a request to keep the same agenda. A threat to the delegation is a poor fit "
                "with an advance team and a hotel booking left in place.\n\n"
                "Working judgment: brief embarrassment as the leading hypothesis, keep domestic crisis "
                "open, and do not brief illness as a finding. The private remark about a file Dalca "
                "did not want discussed is doing real work and is only medium credibility."
            ),
            "indicators": (
                "Whether the hotel block and the advance team are released, or stay in place.\n"
                "A named diagnosis from an identifiable physician, or an admission that the medical line was a cover.\n"
                "Visible cabinet, protest, or security activity in the capital over the next several days.\n"
                "Whether the summit is rescheduled with the same participants and the same agenda.\n"
                "Any leak of a specific document or dispute Dalca wanted kept out of the room."
            ),
            "hypotheses": [
                {
                    "id": ILLNESS,
                    "title": "Illness",
                    "description": (
                        "Dalca is medically unable to travel. The official statement is taken at face value."
                    ),
                    "notes": "Hard to sustain if he was working normally while described as too ill to travel.",
                },
                {
                    "id": DOMESTIC,
                    "title": "Domestic crisis",
                    "description": (
                        "An urgent political or security problem at home forced the postponement."
                    ),
                    "notes": "Should leave some trace in the capital, or in what his own staff say privately.",
                },
                {
                    "id": EMBARRASSMENT,
                    "title": "Fear of embarrassment",
                    "description": (
                        "Dalca expects to be confronted at the summit with material he is not ready to discuss."
                    ),
                    "notes": "The meeting itself is still wanted. The problem is what would be raised in it.",
                },
                {
                    "id": SIGNAL,
                    "title": "Deliberate signal",
                    "description": (
                        "The postponement is a calculated snub aimed at the host or at another delegation."
                    ),
                    "notes": "A snub is meant to be felt. Preserving the full agenda cuts against that.",
                },
                {
                    "id": SECURITY,
                    "title": "Security threat",
                    "description": (
                        "A credible threat to the delegation's safety made travel unacceptable."
                    ),
                    "notes": "The people at risk, and the booking, would normally be moved or stood down.",
                },
            ],
            # Scores follow the hypothesis order above:
            # Illness, Domestic crisis, Fear of embarrassment, Deliberate signal, Security threat.
            "evidence": [
                {
                    "id": "se-statement",
                    "description": (
                        "The official statement cites medical advice, gives no diagnosis, "
                        "and quotes no physician."
                    ),
                    "source_type": "Open source",
                    "date": "2026-10-15",
                    "credibility": "Medium",
                    "relevance": "Medium",
                    "notes": "Fits the public line. It is also the sort of line a cover story would use, so it barely discriminates.",
                    "scores": ("CC", "C", "C", "C", "C"),
                },
                {
                    "id": "se-hotel",
                    "description": (
                        "The host-city hotel remains booked in the minister's name through the original dates."
                    ),
                    "source_type": "Hard evidence",
                    "date": "2026-10-16",
                    "credibility": "High",
                    "relevance": "High",
                    "notes": "Staff can be slow to unwind a booking. A security cancellation is the story this fits least.",
                    "scores": ("I", "C", "C", "I", "II"),
                },
                {
                    "id": "se-advance",
                    "description": "Dalca's advance security team is still in the host city this morning.",
                    "source_type": "Hard evidence",
                    "date": "2026-10-16",
                    "credibility": "High",
                    "relevance": "High",
                    "notes": "Does not say much about a domestic crisis by itself. It is hard to square with a threat to the delegation in that city.",
                    "scores": ("I", "N", "C", "C", "II"),
                },
                {
                    "id": "se-file",
                    "description": (
                        "A liaison reports that Dalca spent the previous night on a file "
                        "he did not want discussed in front of the others."
                    ),
                    "source_type": "Confidential",
                    "date": "2026-10-15",
                    "credibility": "Medium",
                    "relevance": "High",
                    "notes": "Single source, but specific. This is one of the items that favors embarrassment over a snub or an illness.",
                    "scores": ("I", "N", "CC", "I", "N"),
                },
                {
                    "id": SUMMIT_QUIET,
                    "description": (
                        "No surge in domestic news, protest activity, or emergency cabinet sessions."
                    ),
                    "source_type": "Open source",
                    "date": "2026-10-16",
                    "credibility": "High",
                    "relevance": "Medium",
                    "notes": (
                        "Pivotal for domestic crisis. The scan can miss a closed-door problem. "
                        "If this item is set aside, domestic crisis becomes the least inconsistent hypothesis."
                    ),
                    "scores": ("C", "II", "C", "C", "C"),
                },
                {
                    "id": "se-delay",
                    "description": (
                        "The delegation asked the host for a delay, not a cancellation, "
                        "and asked to keep the agenda intact."
                    ),
                    "source_type": "Confidential",
                    "date": "2026-10-15",
                    "credibility": "High",
                    "relevance": "High",
                    "notes": "A request to preserve the meeting is what a snub usually does not do.",
                    "scores": ("C", "C", "CC", "II", "I"),
                },
                {
                    "id": "se-meeting",
                    "description": "Dalca attended a three-hour internal budget meeting on 14 October.",
                    "source_type": "Hard evidence",
                    "date": "2026-10-14",
                    "credibility": "High",
                    "relevance": "High",
                    "notes": "Strongly inconsistent with being too ill to travel the next day. Compatible with the other stories.",
                    "scores": ("II", "C", "C", "C", "C"),
                },
                {
                    "id": "se-pattern",
                    "description": (
                        "Assumption: Dalca has postponed talks before when unwelcome material was about to surface."
                    ),
                    "source_type": "Assumption",
                    "date": "",
                    "credibility": "Low",
                    "relevance": "Medium",
                    "notes": "Labeled as an assumption on purpose. It is consistent with embarrassment and with a snub, and it should not carry the conclusion.",
                    "scores": ("N", "N", "C", "C", "N"),
                },
                {
                    "id": "se-physician",
                    "description": (
                        "An unconfirmed sighting places a physician who treats senior officials "
                        "at the residence on the night of 14 October."
                    ),
                    "source_type": "Open source",
                    "date": "2026-10-14",
                    "credibility": "Low",
                    "relevance": "Medium",
                    "notes": "Low credibility, so the weight is small. It is the only mild inconsistency currently scored against embarrassment.",
                    "scores": ("C", "N", "I", "N", "N"),
                },
                {
                    "id": "se-spare",
                    "description": (
                        "The chief of staff told a counterpart the summit was postponed because "
                        "the capital cannot spare Dalca this week."
                    ),
                    "source_type": "Confidential",
                    "date": "2026-10-15",
                    "credibility": "Medium",
                    "relevance": "High",
                    "notes": "One person's recollection. It favors a domestic demand and cuts against illness, embarrassment, and a travel threat.",
                    "scores": ("I", "CC", "I", "C", "I"),
                },
                {
                    "id": "se-weather",
                    "description": "Weather at the host city is poor over the summit weekend.",
                    "source_type": "Open source",
                    "date": "2026-10-16",
                    "credibility": "High",
                    "relevance": "Low",
                    "archived": True,
                    "notes": (
                        "Archived as non-diagnostic. Poor weather would inconvenience every traveler "
                        "and does not separate these hypotheses. It stays in the file so it is not mistaken for a reason."
                    ),
                    "scores": ("N", "N", "N", "N", "N"),
                },
            ],
        }
    )


def _claim() -> Project:
    return _build(
        {
            "key": "claim",
            "title": "Example: Warehouse injury claim",
            "question": (
                "What best explains Jordan Hale's reported inability to work "
                "after a warehouse incident on 3 March 2026?"
            ),
            "analyst_notes": (
                "Fictional private-investigation training file. Jordan Hale is not a real person. "
                "This is not legal or medical advice. The useful question is which explanation "
                "the evidence fails to fit. Prior claims are in the file and were not scored as "
                "inconsistency with a genuine injury."
            ),
            "conclusions": (
                "Total disability is the most inconsistent story. The same-day clinical note supports "
                "a real strain, and the independent exam describes a short limitation, not a prolonged "
                "inability to work. A fabricated claim is inconsistent with both of those medical observations.\n\n"
                "The least inconsistent hypothesis is a genuine injury whose limits are exaggerated. "
                "A pre-existing condition is close behind. The separation rests on the work and treatment "
                "history before 3 March. If that history is incomplete, exaggeration and a pre-existing "
                "flare are tied, and the report should say so.\n\n"
                "One short surveillance episode shows activity beyond the claimed limit. It should not "
                "be briefed as proof that no injury exists."
            ),
            "indicators": (
                "Further surveillance: sustained heavy work, versus one short episode followed by real limitation.\n"
                "A complete treatment history, including other clinics and pharmacy records, for the year before 3 March.\n"
                "Whether the next examination changes the work restriction.\n"
                "Any record that the grocery-loading episode was followed by several days of incapacity.\n"
                "Whether a specialist, once seen, describes limits that match the claim or the independent exam."
            ),
            "hypotheses": [
                {
                    "id": TOTAL,
                    "title": "Genuine total disability",
                    "description": (
                        "The 3 March incident caused a serious back injury that currently prevents regular work."
                    ),
                    "notes": "The claim as presented: near-total limitation, not a short strain.",
                },
                {
                    "id": EXAGGERATED,
                    "title": "Genuine but exaggerated",
                    "description": "There is a real injury, but the reported limits are overstated.",
                    "notes": "Expect some objective findings, and activity beyond the claimed limit.",
                },
                {
                    "id": PREEXISTING,
                    "title": "Pre-existing condition",
                    "description": (
                        "Current symptoms come mainly from an earlier back condition. "
                        "The incident is not the primary cause."
                    ),
                    "notes": "A long quiet period of normal work before the incident cuts against this as the main cause.",
                },
                {
                    "id": FABRICATED,
                    "title": "Fabricated claim",
                    "description": "The disability is not real. The claim is being staged.",
                    "notes": "Same-day clinical findings and an exam that describes a real mild strain cut against a pure invention.",
                },
            ],
            # Scores: Genuine total disability, Genuine but exaggerated,
            # Pre-existing condition, Fabricated claim.
            "evidence": [
                {
                    "id": "ce-er",
                    "description": (
                        "The emergency-room note on 3 March documents a lumbar strain "
                        "and restricted range of motion."
                    ),
                    "source_type": "Hard evidence",
                    "date": "2026-03-03",
                    "credibility": "High",
                    "relevance": "High",
                    "notes": "A same-day clinical finding. Inconsistent with a claim that nothing happened, not with exaggeration.",
                    "scores": ("CC", "CC", "C", "I"),
                },
                {
                    "id": "ce-statement",
                    "description": "Hale told the physician, \"I can't lift anything, and I can barely walk.\"",
                    "source_type": "Hard evidence",
                    "date": "2026-03-03",
                    "credibility": "High",
                    "relevance": "Medium",
                    "archived": True,
                    "notes": (
                        "Archived as non-diagnostic. It restates the claim. "
                        "It is equally consistent with a genuine limit, an exaggeration, and a script."
                    ),
                    "scores": ("C", "C", "C", "C"),
                },
                {
                    "id": "ce-surveillance",
                    "description": (
                        "On 9 March, surveillance shows Hale loading several grocery bags and a case of water "
                        "into a car, bending and twisting, over about four minutes."
                    ),
                    "source_type": "Hard evidence",
                    "date": "2026-03-09",
                    "credibility": "High",
                    "relevance": "High",
                    "notes": "One episode. Strongly inconsistent with total disability. Compatible with exaggeration, a milder injury, or a staged claim that is not maintained in public.",
                    "scores": ("II", "C", "C", "C"),
                },
                {
                    "id": "ce-pt",
                    "description": (
                        "Physical-therapy notes show improving range of motion, "
                        "with pain still reported at 8/10."
                    ),
                    "source_type": "Hard evidence",
                    "date": "2026-03-20",
                    "credibility": "High",
                    "relevance": "Medium",
                    "notes": "Objective improvement plus a high pain report is the pattern exaggeration predicts. It does not, by itself, rule out the other stories.",
                    "scores": ("C", "CC", "C", "C"),
                },
                {
                    "id": "ce-prior-mri",
                    "description": (
                        "Primary-care records from January 2025 mention chronic low-back pain "
                        "and an MRI with a disc bulge."
                    ),
                    "source_type": "Hard evidence",
                    "date": "2025-01-10",
                    "credibility": "High",
                    "relevance": "High",
                    "notes": "Establishes an earlier condition. It does not say that condition is the cause of the current claim.",
                    "scores": ("C", "C", "CC", "N"),
                },
                {
                    "id": "ce-coworker",
                    "description": (
                        "A coworker says the pallet incident looked minor, and that Hale finished the shift."
                    ),
                    "source_type": "Other",
                    "date": "2026-03-06",
                    "credibility": "Medium",
                    "relevance": "High",
                    "notes": "One witness, medium credibility. Inconsistent with a totally disabling event that day. Weak against the other hypotheses.",
                    "scores": ("I", "C", "C", "C"),
                },
                {
                    "id": "ce-ime",
                    "description": (
                        "An independent exam finds a mild strain consistent with two to four weeks of limitation, "
                        "not a prolonged total disability."
                    ),
                    "source_type": "Hard evidence",
                    "date": "2026-03-27",
                    "credibility": "High",
                    "relevance": "High",
                    "notes": "Cuts hard against total disability. A real mild strain also cuts against a purely fabricated claim.",
                    "scores": ("II", "C", "C", "I"),
                },
                {
                    "id": "ce-prior-claims",
                    "description": "Hale has filed two prior soft-tissue claims in seven years. Both settled.",
                    "source_type": "Hard evidence",
                    "date": "2026-03-18",
                    "credibility": "High",
                    "relevance": "Medium",
                    "notes": (
                        "Context only. Scored neutral against a genuine injury and against exaggeration. "
                        "A prior claim is not, by itself, inconsistency with this one."
                    ),
                    "scores": ("N", "N", "N", "C"),
                },
                {
                    "id": "ce-no-surgery",
                    "description": (
                        "As of the independent exam, no specialist has recommended surgery or extended bed rest."
                    ),
                    "source_type": "Absence of evidence",
                    "date": "2026-03-27",
                    "credibility": "Medium",
                    "relevance": "Medium",
                    "notes": (
                        "Absence of a recommendation is not proof the injury is minor. "
                        "Scored only as a mild inconsistency with total disability, and only at medium credibility."
                    ),
                    "scores": ("I", "C", "C", "C"),
                },
                {
                    "id": "ce-bad-assumption",
                    "description": "Assumption: anyone who can load groceries cannot have a real back injury.",
                    "source_type": "Assumption",
                    "date": "",
                    "credibility": "Low",
                    "relevance": "Low",
                    "archived": True,
                    "notes": (
                        "Archived on purpose. Activity and a real injury can coexist. "
                        "Kept in the file so the assumption stays visible and is not scored."
                    ),
                    "scores": ("II", "I", "I", "C"),
                },
                {
                    "id": CLAIM_HISTORY,
                    "description": (
                        "No back treatment is documented for the 13 months before the incident, "
                        "and the supervisor says Hale regularly lifted about 40 lb until 3 March."
                    ),
                    "source_type": "Hard evidence",
                    "date": "2026-03-11",
                    "credibility": "High",
                    "relevance": "High",
                    "notes": (
                        "This is the item that currently separates a pre-existing condition from exaggeration. "
                        "If the history is incomplete, those two hypotheses tie on the weighted score."
                    ),
                    "scores": ("C", "C", "I", "C"),
                },
            ],
        }
    )
