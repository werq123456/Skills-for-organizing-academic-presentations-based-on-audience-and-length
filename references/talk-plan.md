# Timing, audience and evidence ledger

```bash
python scripts/talk_plan.py talk.json --report timing.json --script speaker.md --deck-plan deck.json
```

Author alternatives from the actual case material. The program selects and times supplied options. The Agent decides the scientific story and what the audience needs.

| Field | Meaning |
|---|---|
| `input_id`, `sources` | Case identity and `[{id,file,locator,version?}]`. Record exact figure, table, page, sheet or source object. |
| `audience` | `{label,objective,background?,weights?}`. Weights assign relative priority to real interests such as evidence strength or reproducibility. Use the brief's actual audience. |
| `time` | `{total_seconds,included_qa_seconds?,reserve_seconds?,slide_count?,max_slides?,pace?}`. `slide_count` counts the main slots. Set `pace:{words_per_minute,cjk_per_minute}` explicitly if available. |
| `slots` | Ordered `[{id,role,required_option?,options:[…]}]`. One option fills each slot. Slot order carries scientific dependencies. |
| `options` | `id`, `claim`, actual `spoken` notes, optional `transition`, `evidence`, `evidence_strength`, `uncertainty`, `requires` (earlier option IDs), `interests`, integer `priority`, `pause_seconds`, `min_seconds`, `aim_seconds`, optional `fallback` and `presentation`. Keep source values and conditions the same across alternatives. |
| `qa` | `[{id,question,answer,evidence,supports:[option IDs],uncertainty?}]`. The report resolves listed IDs to main slide numbers or deferred option IDs. Keep a precise source locator. |
| `deck`, `presentation` | Optional document configuration and per-option native slide specification. Use the actual template or starting deck with real slot/shape IDs. See [the slide plan](slide-plan.md). |

### How selection and time accounting work

The planner sums source-content priority and the audience interest weights. It chooses one option per slot subject to prerequisites and the total speaking budget. Q&A and reserve are removed from that budget first. A slide's minimum time is the maximum of the author-specified floor and the estimate for its spoken text and transition plus pauses. The estimate counts ordinary word tokens and CJK characters separately. It is a planning estimate. Speak formulas and hard-to-time terms as intended and allow for setup or interaction. Shorten the script or move optional material to Q&A if the result is infeasible.

Among feasible plans the planner maximizes the selected priority total. Ties go to the shorter estimated plan, then stable IDs. Extra time is distributed up to each selected option's authored aim, and any remaining time is reported. Archive why important material was deferred, including unavailable prerequisites, audience priorities and evidence limitations. A separate profile can adjust just the audience and time for the same evidence bank:

```bash
python scripts/talk_plan.py talk.json --profile panel-profile.json --report panel-time.json
```

The profile includes exactly `audience` and `time`. Omitted profile fields inherit the source plan, including Q&A, reserve, pacing and slide counts. A supplied audience weights map replaces the base weights. The report retains both input and profile hashes. Main notes in the generated deck plan carry the selected spoken script, transition and one relevant Q&A cue. Full Q&A stays in the report and speaker file. Cue answers and supporting locations do not count as spoken main-talk text.

### Use and verify

Review each evidence item and capability claim against the actual source. Once the plan fits, build the native deck, export and review PDF/PNG, and check time/page count and notes against the case. If the case requires a physically attached backup page, budget it within the actual total deck constraint and identify it separately from the timed main sequence. Keep the original speaker notes or unchanged slide content when the real editing request requires preservation. Do not call a technical timing check a rehearsal.
