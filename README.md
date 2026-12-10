# Organizing Academic Talks by Audience and Duration

Choose a defensible story from supplied research material and deliver a timed plan, speaker notes, Q&A, an editable PPTX and checked previews. The planner keeps one versioned evidence bank across audiences and records selections, time estimates, and deferred alternatives.

## Quickstart

Read [SKILL.md](SKILL.md) with the real work order and input files. Python 3.9+ runs the planner. Install `python -m pip install -r requirements.txt` for editable deck generation and verification. Real previews require LibreOffice or Microsoft PowerPoint. In Harbor, copy the requested outputs to `/app/output` and complete the supplied case schema.

### One fictional study, two audiences

[Brief](examples/brief.md) · [Talk input](examples/talk.json) · [Short-review profile](examples/review-profile.json) · [Observed demo output](examples/example-output.md)

```bash
python examples/make_template.py out/template.pptx
mkdir -p out/examples
cp examples/talk.json out/talk.json
cp examples/brief.md out/examples/brief.md
python scripts/talk_plan.py out/talk.json --report out/lab.json \
  --script out/lab-speaker.md --deck-plan out/lab-plan.json
python scripts/talk_plan.py out/talk.json --profile examples/review-profile.json \
  --report out/review.json --script out/review-speaker.md --deck-plan out/review-plan.json
python scripts/deck.py build out/review-plan.json out/review.pptx --report out/review-slide-map.json
python scripts/preview.py out/review.pptx out/review-preview --report out/review-render.json
```

Use the same last two commands with the lab plan and distinct output names for the four-slide methods version. Both variants keep the required comparison conditions, measured counts and study limits in the main talk. The planner reports their slide numbers. Both retain source-linked Q&A, including multiple questions supported by one slide. The example's values are invented. Use [the planning schema](references/talk-plan.md), [native slide plan](references/slide-plan.md), and [source/rendering guide](references/source-and-render.md) for other cases.

Version 1.2.0. Deck, PDF and preview helpers reuse code from the companion Academic PPT Creation and Editing Skill, bundled in this repository. Timings are planning estimates. The presenter supplies accurate content and rehearses the real talk.
