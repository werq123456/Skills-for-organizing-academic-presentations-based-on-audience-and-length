# Timing, audience and evidence ledger

```bash
python scripts/talk_plan.py talk.json --report timing.json --script speaker.md --deck-plan deck.json
```

Author alternatives from the actual case material. The program selects and times supplied options. The Agent decides the scientific story and what the audience needs.

| Field | Meaning |
|---|---|
| `input_id`, `sources` | Case identity and `[{id,file,locator,version?}]`. Record exact figure, table, page, sheet or source object. |
| `required_evidence` | Optional source IDs the brief requires in the main talk. At least one selected option must carry each listed ID in its `evidence` field. Question cards and deferred options cannot satisfy the requirement. The report lists the selected page numbers by source ID. |
| `audience` | `{label,objective,background?,weights?}`. Weights assign relative priority to real interests such as evidence strength or reproducibility. Use the brief's actual audience. |
| `time` | `{total_seconds,included_qa_seconds?,reserve_seconds?,slide_count?,max_slides?,pace?}`. Set `slide_count` for an exact main-slide count or omit it to allow a plan within `max_slides`. An alternate profile inherits constraints it does not specify. Set `pace:{words_per_minute,cjk_per_minute}` explicitly when known. |
| `slots` | Ordered `[{id,role,optional?,required_option?,options:[…]}]`. A required slot always takes one option. Set `optional:true` only for a slot that can be left out. `required_option` pins the choice when its slot is used. Slot order carries scientific dependencies. |
| `options` | `id`, `claim`, actual `spoken` notes, optional `transition`, `evidence`, `evidence_strength`, `uncertainty`, `requires` (earlier option IDs), `interests`, integer `priority`, `pause_seconds`, `min_seconds`, `aim_seconds`, optional `fallback` and `presentation`. Keep source values and conditions the same across alternatives. |
| `qa` | `[{id,question,answer,evidence,supports:[option IDs],uncertainty?}]`. The report resolves listed IDs to main slide numbers or deferred option IDs. Keep a precise source locator. |
| `deck`, `presentation` | Optional document configuration and per-option native slide specification. Use the actual template or starting deck with real slot/shape IDs. See [the slide plan](slide-plan.md). |

### How selection and time accounting work

The planner sums source-content priority and the audience interest weights. It fills the required slots and can omit an explicitly optional slot to fit the page limit or speaking budget. A choice requiring an omitted option is ineligible. Keep the research question, necessary evidence and scientific limits in the required story. If a short result must combine method and result, write a self-contained option that carries the original context and source IDs. Q&A and reserve are removed from the speaking budget first. A slide's minimum equals the greater of its author-specified floor and the estimate for its spoken text, transition and pauses. The estimate counts ordinary word tokens and CJK characters separately. Speak formulas as intended and allow for setup or interaction.

Among feasible plans the planner maximizes the selected priority total. Ties go to the shorter estimated plan, then stable IDs. Extra time is distributed up to each selected option's authored aim, and any remaining time is reported. Archive why important material was deferred, including unavailable prerequisites, audience priorities and evidence limitations. A separate profile can adjust just the audience and time for the same evidence bank:

```bash
python scripts/talk_plan.py talk.json --profile panel-profile.json --report panel-time.json
```

The profile includes exactly `audience` and `time`. Omitted profile fields inherit the source plan. A supplied audience weights map replaces the base weights. The report keeps both hashes, selected and deferred material, and a separate Q&A cue location. In the generated deck each sourced Q&A cue appears once, on its first selected supporting slide. The speaker file retains all questions, including ones whose evidence is deferred. Scope notes and Q&A answers are labeled as untimed, and Q&A sources are listed separately from the main slide evidence. When required coverage cannot fit, supply a shorter evidence-bearing option or report the unresolved conflict using the case schema.

### Use and verify

Review each evidence item and capability claim against the actual source. Once the plan fits, build the native deck, export and review PDF/PNG, and check time/page count and notes against the case. If the case requires a physically attached backup page, budget it within the actual total deck constraint and identify it separately from the timed main sequence. Keep the original speaker notes or unchanged slide content when the real editing request requires preservation. Do not call a technical timing check a rehearsal.
