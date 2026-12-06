# Capstone Project

Converted from `Capstone Project.docx` (course brief, rubric and final-phase guide). Where the older text and the updated final-phase guide (24 Nov 2026) disagree, the updated guide applies.

The challenge: in a team of 3–4, build a useful ML system for a real user, stakeholder or decision. Show it works under realistic conditions, back it with evidence, disclose consequential AI use, and defend its strengths and limitations.

Core standard: Build something useful. Prove it with credible evidence. Make sure it actually works. Know where it fails.

## Deliverables (100 pts → 10% of course grade)

| Deliverable | Points | Due |
|---|---|---|
| Proposal (max 2 pages) + signed team contract | 15 | Sun Nov 8, 11:59 PM ET |
| Final System & Evidence Package | 60 | Sun Dec 13, 11:59 PM ET |
| Presentation, Live Demo & Individual Defense | 25 | Mon Dec 14 (instructor-scored, no extra upload) |

## Team formation sequence

- Read How to Form Your Capstone Team
- Step 2 — private, ungraded Interest Card — Sun Oct 18, 11:59 PM ET
- Step 3 — Interest Exchange: post a non-sensitive summary; if seeking teammates, reply to 1–2 classmates — Sun Oct 25, 11:59 PM ET
- Step 4 — one representative submits the private Team Registration — Tue Oct 27, 11:59 PM ET
- Instructor confirms official teams in Blackboard — Wed Oct 28, 6:00 PM ET (a team is only official after this)
- Fri Oct 30 — midterm, no capstone deliverable
- Mon Nov 2 — class time to align scope, data, baseline, test, responsibilities and contract
- Sun Nov 8 — one proposal per confirmed team, contract attached

Registration options: complete team · partial team seeking members · individual seeking placement. Every named student must have agreed to be listed.

Before confirmation: discuss ideas freely, but don't create the final repo or submit the graded proposal.

### Team contract must record

- Working title and members
- Communication channel and regular meeting time
- Primary and secondary responsibilities
- Repository and review workflow
- Blocker and conflict-escalation process
- Acknowledgement that every member must understand the complete system

## Project arc

| Week | Milestone |
|---|---|
| 6 | Explore a decision and data source (no submission) |
| 7 | Read team-formation guidance; private Interest Card |
| 8 | Interest Exchange, register team, instructor confirmation |
| 9 | Align and submit proposal + signed contract |
| 10 | Data audit and baseline |
| 11 | Smallest working system |
| 12 | Controlled experiments |
| 13 | Stress-test the system |
| 14 | Rehearse and peer critique |
| 15 | Submit, present, live-test, defend |

Weeks 10–14 are required repository evidence (not separate Blackboard submissions); their quality is graded in the Final Package.

## Working expectations

- Visible tasks, branches and pull requests for material changes
- Peer-review consequential data, model and evaluation work
- Raise blockers within 48 hours; contact the instructor early if team problems persist
- AI assistants allowed if used responsibly: verify consequential outputs, record material use and failures in AI_USE.docx, and be able to explain every component

## From the Week 6–7 slides

### Purpose and standard

- Purpose: build a working ML system that helps a specific user make a decision or complete a task.
- Team: 3–4 students; the shared repository begins only after confirmation.
- Standard: the system must work on a new input, show credible evidence, and say when it should not be used.
- Accountability: every member contributes visibly and can explain the data, model, evaluation and failure case.
- It centres on a real use case and defensible evidence, not a leaderboard score.

### Example projects (user → test)

| Project | User / task | Evidence |
|---|---|---|
| Course search | Students search courses from natural-language needs | Retrieval relevance on held-out queries |
| Museum search | Visitors find artifacts from text or image prompts | Recall@k plus relevance review |
| Payroll range | Managers estimate a plausible pay range for a role | MAE, interval coverage, error slices |
| Taxi pattern explorer | Planners compare trip patterns by time and neighbourhood | Held-out reconstruction, known-pattern checks |
| Capacity forecast | Ops teams predict CPU, call or staffing demand | Future-window error, drift analysis |
| Triage queue | Reviewers prioritise invoices, tickets or cases | Recall under capacity, calibration, subgroup checks |

The strongest idea names the user, the action or experience, and the evidence that would change the team's decision.

### What the finished project must contain

- **Decision** — a named user, task or decision, prediction moment, and success criterion
- **Data** — a permitted dataset with provenance and a reproducible preparation path
- **Evidence** — a simple baseline, realistic validation, selected metrics, an experiment table
- **Working system** — a notebook, app, API, dashboard, retrieval tool or repeatable workflow that accepts a new input
- **Failure analysis** — an error slice plus a robustness, subgroup, drift or stress test
- **Handoff** — reproducible repository, system card or report, limitations, AI-use log, contribution record

A polished interface can't substitute for a valid baseline, honest evaluation or a known use boundary.

### Week 7 Interest Card — four parts (due Sun Oct 18)

- Idea — working title plus one sentence: user + decision or task
- Evidence — likely data source, outcome or metric, one feasibility risk
- Contribution — skills or role you bring (data, modelling, product, evaluation, communication)
- Team status — seeking a team / talking with people / proposed team (names only if already discussed)

Example: "Advisor-facing course search; public catalog data; Recall@5; I can build evaluation; seeking a team."

### Timeline as presented in class

| Week | What happens |
|---|---|
| 6 | Privately brainstorm 1–2 ideas; informal teammate talks. Nothing due. |
| 7 | Private Interest Card by Oct 18; no commitment needed |
| 8 | Interest Exchange and team-fit conversations through Oct 25; teams of 3–4 proposed; define success; draft the contract |
| 9 | Register by Oct 27; teams confirmed Oct 28; proposal (viable user, decision, data path, baseline, test) + contract due Nov 8 (aligned in the Nov 2 class) |
| 10–14 | Audit data, build the baseline and system, improve carefully, test failures, rehearse |
| 15 | Final repository, demonstration, presentation and individual defense |

The Oct 30 midterm has no capstone deliverable; proposal work starts after it.

## Final phase — updated guide (Blackboard, 24 Nov 2026)

- **Grading:** Proposal + signed contract 15 pts (complete) · Final System & Evidence Package 60 pts · Presentation, live demo & individual defense 25 pts.
- **Package due Thu 10 Dec, 11:59 PM ET.** One per team, submitted by one member (2 attempts, latest graded): a consolidated PDF named `TeamName_Capstone_Final_Package.pdf` + a text entry with the repo URL, final immutable commit/tag/release, demo link and setup/access notes.
- **Package and repo must cover:** stakeholder, decision, data source, target, provenance, permissions and use limits; evaluation contract (metric, acceptance threshold, what would change your approach); baseline, experiments, selected system, results, error analysis, robustness, limitations, responsible-use boundaries; working implementation, README, environment and data-access instructions, reproducible outputs; a detailed AI_USE.md; an individual contribution statement per member.
- **Reproducibility test:** someone else clones the named commit, follows the README, runs the system and reproduces the principal results. Screenshots or narrative alone are not enough.
- **Ungraded in-class check-ins** (pre-cancellation dates): Nov 30 — baseline, primary metric, blocker, next experiment; Dec 7 — best system vs baseline, error/robustness evidence, failure modes, demo path.
- **Presentation:** about 15 min + questions and individual technical defense, about 11 slides (decision → stakeholder → data → evaluation contract → baseline → experiments → final system → live demo → errors and robustness → responsible use → recommendation). Grading: explanation and decision evidence 7 · live demo 7 · technical responses 6 · individual command 5.
- **Principles:** title each slide with its finding; demo from the tagged commit on the class machine; offline recording as fallback only; show one honest failure case; every member speaks and answers a technical question; at least two timed rehearsals.
- **Dates:** Rahul's guide says presentations are 14 Dec, but Blackboard's calendar now shows AIML on Thu 10 and Thu 17 Dec only (Nov 30 class cancelled; revised schedule pending). Notion has the presentation tentatively on 17 Dec.
