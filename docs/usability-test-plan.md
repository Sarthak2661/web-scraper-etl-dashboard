# SkillSync Usability Test Plan

Use this lightweight test with five people who have not worked on SkillSync. A session should take 15-20 minutes. Test the interface, not the participant: do not explain where to click unless they are fully stuck.

## Goal

Check whether a first-time user can move from a market signal to a defensible learning action within two minutes:

1. Identify a valuable skill.
2. Explain why it appears valuable.
3. Find a relevant learning resource, certification, or practice project.

## Participant Mix

Recruit five people with different levels of familiarity:

- One student or career changer.
- One data or BI professional.
- One software, cloud, or IT professional.
- One recruiter, mentor, or hiring manager.
- One person unfamiliar with labor-market dashboards.

## Setup

1. Run the deterministic `curated` jobs and `hybrid` learning configuration.
2. Start FastAPI and the Next.js frontend.
3. Open the landing page in a clean browser window at desktop size.
4. Record the screen only with the participant's permission.
5. Keep a timer and a copy of the observation sheet below.

## Opening Script

> SkillSync compares technology job demand with learning resources. Please think aloud as you use it. I am testing the product, not you, so confusion is useful feedback. I will mostly stay quiet and may ask what you expected to happen.

## Tasks

### Task 1: Understand The Product

Ask: "Without clicking yet, what do you think this application helps you do?"

Success: the participant mentions technology skills, job demand, learning, or career decisions.

### Task 2: Find A Skill

Ask: "Imagine you are targeting a technology role that interests you. Find one skill that looks worth investigating."

Success: the participant selects a role or data scope, opens Explore Skills, and chooses a skill.

Record:

- Time to first useful skill.
- Whether navigation labels were understood.
- Any filter mistakes or hesitation.

### Task 3: Explain The Score

Ask: "Using only what is on this page, explain why this skill received its opportunity score."

Success: the participant identifies at least two positive inputs and one penalty or limitation.

Record:

- Whether metric tooltips were used.
- Whether the weighted contribution breakdown was understood.
- Whether the participant mistakes the score for a forecast or guarantee.

### Task 4: Choose An Action

Ask: "Find one realistic action you could take to learn or demonstrate this skill."

Success: the participant reaches a course, certification, or GitHub practice issue and can explain why it is relevant.

### Task 5: Check Trust

Ask: "How would you check whether this recommendation is based on reliable and recent data?"

Success: the participant reaches Data & Methodology, Sources, Quality, Pipeline Runs, or the methodology page.

## Follow-Up Questions

- What was the clearest part of the application?
- What felt crowded or technical?
- Which label did not mean what you expected?
- What information did you need but could not find?
- How confident would you feel using this to choose what to study next, from 1 to 5?
- What is the first thing you would change?

## Observation Sheet

| Measure | Result |
| --- | --- |
| Participant profile | |
| Product purpose understood without help | Yes / Partly / No |
| Time to identify a skill | |
| Opportunity score explained correctly | Yes / Partly / No |
| Learning or practice action found | Yes / No |
| Data trust path found | Yes / No |
| Number of moderator hints | |
| Confidence rating | 1-5 |
| Most serious confusion | |
| Best direct quote | |

## Decision Rules

After five sessions, prioritize patterns rather than individual preferences:

- Fix any blocker seen by two or more participants.
- Rename a label when two or more people interpret it incorrectly.
- Simplify a page when three or more people pause for over ten seconds before acting.
- Keep a design choice when at least four people complete the related task without help.

Summarize the results in one short portfolio note: participant mix, task completion rate, median time to select a skill, the two main issues found, and what changed afterward. Do not claim formal usability research from five informal sessions.
