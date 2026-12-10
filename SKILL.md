---
name: audience-timed-academic-talk
description: Organize source-grounded academic presentations for a specified audience, purpose, duration and slide count. Use when choosing what to present, preparing timed speaker notes and source-linked questions, and delivering an editable deck with actual source/template validation and rendered previews.
---

# Audience-timed academic talks

Give the specified audience a defensible conclusion and a feasible path to hear the evidence. Preserve the source and uncertainty as information is shortened or moved.

## Identify the decision, audience and constraints

- In Harbor read `/input/case.json`, the actual `task.md`, relevant supplied material and `environment/resources.yaml` when available. Use `/app/work` for drafts and `/app/output` for real deliverables. Resolve the scripts relative to this file under `/skills/weekly-skill`. Keep the original `case_id` and exact fields/types in `output_contract`. Save a truthful provisional `result.json` after establishing the work order.
- Write the purpose as an audience action, question or judgment. Capture what the audience already knows, which evidence it will challenge, what terms need defining, and whether questions count toward the slot. Preserve actual time and page constraints from the case. Identify presentation segments separately from Q&A and reserve time.
- Read the source paper, figure captions and actual data. Use `scripts/paper.py extract` and `crop` or installed equivalents. Check numbers/units, sample conditions, figure or panel identity, and limitations against the source rendering. Create a source ledger of file, version and page/section or exact table rows. Do not treat uncertainty as a confirmed result. Follow the original material when a case label conflicts.

## Build a story that fits

- Start from question, design, result, and qualification or next decision. Collapse or expand the slots to the requested page count. Give each slot one purposeful assertion. Offer alternatives only where the case permits a choice. Use the same facts with audience-appropriate emphasis. Lab audiences may need reproducibility and next checks, panels may need evidence strength for a decision, and broad audiences may need one precise definition before reading the result. Use the actual audience rather than profile stereotypes.
- Read [the timing and audience plan](references/talk-plan.md). `scripts/talk_plan.py` checks source links and prerequisite order, chooses among authored slide alternatives under a main-talk budget, and emits per-page timing, omitted options, evidence and source-linked Q&A. It estimates speech from the actual script and transitions with explicit pacing assumptions and pauses. Draft what the speaker will say, including how to read essential equations or numbers. Rehearse when the task permits, revise long notes, and recompute the time if the estimated script does not fit.
- Keep questions about mechanism, comparison, methods and scope tied to actual evidence and a slide or backup locator. Give a direct answer and what remains unmeasured. Do not treat unsaid Q&A notes as spoken time in the main segment. Document what moved to notes, Q&A or a backup page and why. Observe the case limit if backups count as slides.

## Deliver and verify

1. Inspect the actual PPTX/POTX layout inventory. Use [the native slide plan](references/slide-plan.md) and `scripts/deck.py` to fill true template placeholders and native charts, tables and notes. When adapting an actual starting PPTX, keep its native structure and preserve unrelated pages or use the expected native editor. Populate slide bodies with short content that explains the evidence, and put interpretation, transition and Q&A support in speaker notes.
2. Export the actual editable PPTX through the installed native renderer. [The source and rendering guide](references/source-and-render.md) describes `scripts/preview.py`. Open the PDF and PNGs and compare source labels, image crops, notes, fonts, slot usage and slide counts. Confirm time and narrative flow from the talk report. Show source locators at slide or evidence-map level as the work order requires.
3. Complete `/app/output/result.json` with the exact case fields, editable deck, genuine exports, timing and audience rationale, page/evidence mappings, speaker and Q&A records, versions and uncertainty. Verify all paths and check each important claim against its source. Mark missing material, unresolved interpretation and export failure distinctly while retaining useful completed artifacts.

[Offline setup and two synthetic runs](README.md). Python 3.9+ implements the planner. Native assembly uses python-pptx and optional image tooling, with LibreOffice or PowerPoint used for rendering.
