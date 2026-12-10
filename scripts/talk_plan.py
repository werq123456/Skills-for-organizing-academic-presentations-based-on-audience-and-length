#!/usr/bin/env python3
"""Select an evidence-linked academic talk under a stated audience and time budget."""

import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
import math
from pathlib import Path
import re

CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\U00020000-\U0002ebef]")
WORDS = re.compile(r"[^\W_]+(?:[.’'-][^\W_]+)*", flags=re.UNICODE)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value, field, minimum=0):
    require(type(value) is int and value >= minimum, f"{field}: expected an integer ≥ {minimum}")
    return value


def nonempty(value, field):
    require(isinstance(value, str) and value.strip(), f"{field}: supply text")
    return value.strip()


def indexed(items, field):
    result = {}
    for item in items:
        key = nonempty(item["id"], f"{field} id")
        require(key not in result, f"{field}: duplicate ID {key!r}")
        result[key] = item
    return result


def evidence(item, sources, field):
    keys = item.get("evidence", [])
    require(isinstance(keys, list) and all(key in sources for key in keys),
            f"{field}: evidence IDs must resolve to the original sources")
    if not keys:
        nonempty(item.get("uncertainty"), f"{field} uncertainty")
    return list(dict.fromkeys(keys))


def counted(text, pace):
    symbols = len(CJK.findall(text))
    words = len(WORDS.findall(CJK.sub(" ", text)))
    seconds = math.ceil(words*60/pace["words_per_minute"] + symbols*60/pace["cjk_per_minute"])
    return {"word_tokens": words, "cjk_characters": symbols, "spoken_estimate_seconds": seconds}


@dataclass(frozen=True)
class Choice:
    key: str
    slot: str
    role: str
    cost: int
    priority: int
    components: dict
    record: dict


def prepare(spec):
    audience = spec["audience"]
    for field in ("label", "objective"):
        nonempty(audience.get(field), f"Audience {field}")
    weights = audience.get("weights", {})
    require(isinstance(weights, dict) and all(type(v) is int for v in weights.values()),
            "Audience weights must be integer priorities keyed by evidence interest")
    time = spec["time"]
    total = integer(time["total_seconds"], "Session seconds", 1)
    questions = integer(time.get("included_qa_seconds", 0), "Q&A included in the session")
    buffer = integer(time.get("reserve_seconds", 0), "Reserve seconds")
    budget = total-questions-buffer
    require(budget > 0, "Q&A and reserve leave no time for the main talk")
    custom = time.get("pace", {})
    pace = {key: integer(custom.get(key, default), key, 1) for key, default in
            (("words_per_minute", 140), ("cjk_per_minute", 240))}
    sources = indexed(spec["sources"], "sources")
    require(sources, "At least one source must be specified")
    for ident, source in sources.items():
        for field in ("file", "locator"):
            nonempty(source.get(field), f"{ident} source {field}")
    slots = indexed(spec["slots"], "story slots")
    require(slots, "Provide ordered story slots")
    for key, slot in slots.items():
        nonempty(slot.get("role"), f"{key} narrative role")
        require(type(slot.get("optional", False)) is bool, f"{key}: optional must be true or false")
    optional = [slot.get("optional", False) for slot in slots.values()]
    required = optional.count(False)
    ceiling = min(len(slots), integer(time.get("max_slides", len(slots)), "Slide ceiling", 1))
    count = integer(time["slide_count"], "Required slide count", 1) if "slide_count" in time else None
    require(required <= ceiling, f"{required} required story slots exceed the {ceiling}-slide ceiling")
    if count is not None:
        require(max(1, required) <= count <= ceiling,
                f"Requested {count} slides cannot fit {required} required slots and a {ceiling}-slide ceiling")
    groups, prior, all_choices = [], set(), {}
    for key, slot in slots.items():
        current = indexed(slot["options"], f"options in {key}")
        require(current, f"{key}: no options")
        require(not (set(current) & prior), "Candidate IDs must be unique across the talk")
        needed = slot.get("required_option")
        require(needed is None or needed in current, f"{key}: required option is unavailable")
        group = []
        for ident, option in current.items():
            nonempty(option.get("claim"), f"{ident} claim")
            evidence(option, sources, ident)
            spoken = nonempty(option.get("spoken"), f"{ident} speaker script")
            transition = option.get("transition", "")
            require(isinstance(transition, str), f"{ident}: transition must be text")
            needs = option.get("requires", [])
            require(isinstance(needs, list) and set(needs) <= prior,
                    f"{ident}: prerequisites must refer to earlier options")
            tags = option.get("interests", [])
            require(isinstance(tags, list) and all(isinstance(tag, str) for tag in tags),
                    f"{ident}: interests must be a list of labels")
            tags = list(dict.fromkeys(tags))
            score = option.get("priority", 0)
            require(type(score) is int, f"{ident}: option priority must be an integer")
            matching = {tag: weights[tag] for tag in tags if tag in weights}
            components = {"base_priority": score, "audience_interests": matching}
            estimate = counted(spoken+" "+transition, pace)
            pauses = integer(option.get("pause_seconds", 0), f"{ident} pauses")
            estimate["pause_seconds"] = pauses
            estimate["minimum_seconds"] = max(1, estimate["spoken_estimate_seconds"]+pauses,
                                               integer(option.get("min_seconds", 0), f"{ident} floor"))
            preferred = option.get("aim_seconds", estimate["minimum_seconds"])
            estimate["aim_seconds"] = max(estimate["minimum_seconds"], integer(preferred, f"{ident} aim"))
            decision = Choice(ident, key, slot["role"], estimate["minimum_seconds"],
                              score+sum(matching.values()), {**components, **estimate}, option)
            all_choices[ident] = decision
            if needed is None or ident == needed:
                group.append(decision)
        groups.append(group)
        prior.update(current)
    return sources, slots, groups, all_choices, pace, (total, questions, buffer, budget), (count, ceiling, optional)


def best_options(groups, budget, count, ceiling, optional, required_evidence=()):
    # Retain prerequisites that later slides use and evidence still missing from the main talk.
    evidence_bits = {key: 1 << i for i, key in enumerate(dict.fromkeys(required_evidence))}
    coverage = {choice.key: sum(evidence_bits.get(key, 0) for key in set(choice.record.get("evidence", [])))
                for group in groups for choice in group}
    evidence_later = [0 for _ in groups]
    required_later = [set() for _ in groups]
    mandatory_later = [0 for _ in groups]
    future = set()
    mandatory = 0
    available = 0
    for i in reversed(range(len(groups))):
        required_later[i] = future.copy()
        mandatory_later[i] = mandatory
        future.update(key for choice in groups[i] for key in choice.record.get("requires", []))
        evidence_later[i] = available
        for choice in groups[i]:
            available |= coverage[choice.key]
        mandatory += not optional[i]
    missing = [key for key, bit in evidence_bits.items() if not available & bit]
    require(not missing, f"No eligible slide option covers required main-talk evidence: {', '.join(missing)}")
    minimum, maximum = (count, count) if count is not None else (1, ceiling)
    page_limit = str(minimum) if minimum == maximum else f"{minimum}–{maximum}"
    all_required = (1 << len(evidence_bits))-1
    states = {(0, 0, frozenset(), all_required): (0, ())}
    for i, group in enumerate(groups):
        next_states = {}
        blocked_evidence = 0
        options = [*group, None] if optional[i] else group
        remaining = len(groups)-i-1
        for (spent, used, relevant, uncovered), (score, ids) in states.items():
            for option in options:
                pages = used + (option is not None)
                if pages+mandatory_later[i] > maximum or pages+remaining < minimum:
                    continue
                if option is None:
                    cost, needed, candidate = spent, relevant, (score, ids)
                    still_needed = uncovered
                else:
                    cost = spent+option.cost
                    if not set(option.record.get("requires", [])) <= relevant:
                        continue
                    needed = relevant | {option.key}
                    candidate = (score+option.priority, ids+(option.key,))
                    still_needed = uncovered & ~coverage[option.key]
                if cost > budget:
                    continue
                unavailable = still_needed & ~evidence_later[i]
                if unavailable:
                    blocked_evidence |= unavailable
                    continue
                key = (cost, pages, frozenset(needed & required_later[i]), still_needed)
                origin = next_states.get(key)
                if origin is None or (-candidate[0], candidate[1]) < (-origin[0], origin[1]):
                    next_states[key] = candidate
        if not next_states:
            blocked = [key for key, bit in evidence_bits.items() if blocked_evidence & bit]
            constraint = f"; required evidence would be omitted: {', '.join(blocked)}" if blocked else ""
            raise ValueError(f"No supported story fits the {budget} s and {page_limit} slide constraints "
                             f"through slot {group[0].slot!r}{constraint}")
        states = next_states
    return min(states.items(), key=lambda item: (-item[1][0], item[0][0], item[1][1]))[1][1]


def build_report(spec, input_path):
    sources, slots, groups, cards, pace, (total, questions, reserve, budget), limits = prepare(spec)
    count, ceiling, optional = limits
    required = spec.get("required_evidence", [])
    require(isinstance(required, list) and all(isinstance(key, str) and key in sources for key in required),
            "required_evidence must list existing source IDs")
    required = list(dict.fromkeys(required))
    selected = [cards[key] for key in best_options(groups, budget, *limits, required_evidence=required)]
    slack = budget-sum(card.cost for card in selected)
    timings = {card.key: card.cost for card in selected}
    # Give any author-specified extra time to higher-priority selected slides.
    for card in sorted(selected, key=lambda c: (-c.priority, c.key)):
        added = min(slack, card.components["aim_seconds"]-card.cost)
        timings[card.key] += added
        slack -= added
    lookup = {card.key: i+1 for i, card in enumerate(selected)}
    chosen = {card.key: card for card in selected}
    used_slots = {card.slot: card.key for card in selected}
    running, slides, deferred = 0, [], []
    for page, card in enumerate(selected, start=1):
        info = card.record
        start = running
        running += timings[card.key]
        slides.append({
            "number": page, "id": card.key, "slot": card.slot, "role": card.role,
            "start_seconds": start, "end_seconds": running, "budgeted_seconds": timings[card.key],
            "claim": info["claim"], "evidence": info.get("evidence", []),
            "evidence_strength": info.get("evidence_strength"), "uncertainty": info.get("uncertainty"),
            "spoken": info["spoken"], "transition": info.get("transition"),
            "timing_and_audience": card.components, "score": card.priority,
        })
    for card in cards.values():
        if card.key in chosen:
            continue
        missing = sorted(set(card.record.get("requires", []))-set(chosen))
        deferred.append({
            "id": card.key, "slot": card.slot, "role": card.role, "claim": card.record["claim"],
            "evidence": card.record.get("evidence", []), "chosen_in_slot": used_slots.get(card.slot),
            "minimum_seconds": card.cost, "audience_score": card.priority,
            "audience_interests": card.components["audience_interests"], "unselected_prerequisites": missing,
            "editor_note": card.record.get("fallback"),
        })
    qa = []
    for ident, item in indexed(spec.get("qa", []), "Q&A cards").items():
        for field in ("question", "answer"):
            nonempty(item.get(field), f"{ident} {field}")
        ids = evidence(item, sources, ident)
        anchors = item.get("supports", [])
        require(isinstance(anchors, list) and all(key in cards for key in anchors),
                f"{ident}: Q&A is linked to an unknown story option")
        slide_numbers = sorted({lookup[key] for key in anchors if key in lookup})
        qa.append({
            **item, "evidence": ids, "main_slide_numbers": slide_numbers,
            "native_cue_slide": slide_numbers[0] if slide_numbers else None,
            "deferred_story_options": sorted({key for key in anchors if key not in lookup}),
        })
    return {
        "input_id": spec.get("input_id"), "input_sha256": sha256(input_path.read_bytes()).hexdigest(),
        "audience": spec["audience"], "sources": list(sources.values()), "pace": pace,
        "time": {"total_seconds": total, "included_qa_seconds": questions, "reserve_seconds": reserve,
                 "main_budget_seconds": budget, "planned_main_seconds": running,
                 "requested_slide_count": count, "slide_ceiling": ceiling,
                 "unallocated_main_seconds": slack, "main_slide_count": len(slides)},
        "slides": slides, "deferred_options": deferred, "qa": qa,
        "required_evidence_coverage": {key: [slide["number"] for slide in slides if key in slide["evidence"]]
                                       for key in required},
        "deferred_slots": [{"id": key, "role": slot["role"]} for key, slot in slots.items() if key not in used_slots],
    }, chosen


def deck_plan(spec, report, chosen, input_path):
    config = dict(spec.get("deck", {}))
    for name in ("template", "starting_deck"):
        if name in config:
            config[name] = str((input_path.parent/config[name]).resolve())
    config.update(input_id=report["input_id"], audience=spec["audience"]["label"],
                  slide_count=report["time"]["main_slide_count"],
                  max_seconds=report["time"]["main_budget_seconds"], sources=report["sources"])
    slides = []
    for row in report["slides"]:
        card = chosen[row["id"]].record
        require(isinstance(card.get("presentation"), dict), f"{row['id']}: no native layout plan specified")
        slide = dict(card["presentation"])
        if "slide" not in slide:
            slide.setdefault("title", row["claim"])
        slide.update(id=row["id"], role=row["role"], claim=row["claim"], seconds=row["budgeted_seconds"],
                     evidence=row["evidence"], uncertainty=row["uncertainty"])
        notes = {"guide": row["spoken"], "transition": row["transition"]}
        if row["uncertainty"]:
            notes["scope"] = f"Untimed scope note\n{row['uncertainty']}"
        questions = [item for item in report["qa"] if item["native_cue_slide"] == row["number"]]
        if questions:
            cues = []
            for item in questions:
                cue = [item["question"], item["answer"]]
                if item.get("uncertainty"):
                    cue.append(item["uncertainty"])
                cues.append("\n".join(cue))
            notes["questions"] = "Untimed Q&A cues\n"+"\n\n".join(cues)
            notes["qa_evidence"] = list(dict.fromkeys(key for item in questions for key in item["evidence"]))
        slide["notes"] = notes
        slide["elements"] = [dict(e) for e in slide.get("elements", [])]
        for element in slide["elements"]:
            if element.get("kind") == "image":
                element["file"] = str((input_path.parent/element["file"]).resolve())
        slides.append(slide)
    config["slides"] = slides
    return config


def minutes(seconds):
    return f"{seconds//60}:{seconds%60:02d}"


def script_markdown(report):
    time = report["time"]
    heading = [
        "# Speaker plan", "", f"**Audience** {report['audience']['label']}",
        "", f"**Objective** {report['audience']['objective']}", "",
        f"Main segment {minutes(time['planned_main_seconds'])} of {minutes(time['main_budget_seconds'])}. "
        f"Q&A accounting {minutes(time['included_qa_seconds'])}. Session reserve {minutes(time['reserve_seconds'])}.", "",
    ]
    sources = {item["id"]: item for item in report["sources"]}

    def locators(ids):
        return [f"- {sources[key]['file']} · {sources[key]['locator']}" for key in ids]

    for slide in report["slides"]:
        heading.extend([f"## {minutes(slide['start_seconds'])}–{minutes(slide['end_seconds'])} · "
                        f"Slide {slide['number']} · {slide['claim']}", "", slide["spoken"], ""])
        if slide["transition"]:
            heading.extend([slide["transition"], ""])
        if slide["uncertainty"]:
            heading.extend(["> Untimed scope note for reference", ">",
                            *["> "+line for line in slide["uncertainty"].splitlines()], ""])
        if slide["evidence"]:
            heading.extend(["**Evidence for reference**", "", *locators(slide["evidence"]), ""])
    if report["qa"]:
        heading.extend(["## Questions and answers", ""])
        for item in report["qa"]:
            heading.extend([f"### {item['question']}", "", item["answer"], ""])
            if item.get("uncertainty"):
                heading.extend([item["uncertainty"], ""])
            if item["main_slide_numbers"]:
                heading.extend(["Use slides "+", ".join(map(str, item["main_slide_numbers"]))+".", ""])
            if item["deferred_story_options"]:
                heading.extend(["Deferred evidence options "+", ".join(item["deferred_story_options"])+".", ""])
            heading.extend([*locators(item["evidence"]), ""])
    return "\n".join(heading).rstrip()+"\n"


def keep_sources(spec, input_path, outputs):
    deck = spec.get("deck", {})
    known = [deck[key] for key in ("template", "starting_deck") if key in deck]
    known += [source["file"] for source in spec.get("sources", [])
              if isinstance(source.get("file"), str) and "://" not in source["file"]]
    known += [element["file"] for slot in spec.get("slots", []) for option in slot.get("options", [])
              for element in (option.get("presentation") or {}).get("elements", []) if element.get("kind") == "image"]
    for filename in known:
        try:
            source = (input_path.parent/filename).resolve()
        except (OSError, ValueError):
            continue  # A source locator can be a cited label rather than a local path.
        for output in outputs:
            alias = source.exists() and output.exists() and source.samefile(output)
            require(source != output.resolve() and not alias, f"Output would overwrite source {source}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--profile", type=Path, help="Alternate audience and timing for the same evidence bank")
    parser.add_argument("--script", type=Path)
    parser.add_argument("--deck-plan", type=Path)
    args = parser.parse_args()
    paths = [value.resolve() for value in vars(args).values() if isinstance(value, Path)]
    if len(set(paths)) != len(paths) or any(a.exists() and b.exists() and a.samefile(b)
                                            for i, a in enumerate(paths) for b in paths[i+1:]):
        parser.error("Keep the talk input and all requested outputs separate")
    try:
        spec = json.loads(args.input.read_text(encoding="utf-8-sig"))
        if args.profile:
            variant = json.loads(args.profile.read_text(encoding="utf-8-sig"))
            require(set(variant) == {"audience", "time"}, "Profile must set audience and time only")
            spec["audience"] = {**spec["audience"], **variant["audience"]}
            time, changed_time = spec["time"], variant["time"]
            spec["time"] = {**time, **changed_time,
                            "pace": {**time.get("pace", {}), **changed_time.get("pace", {})}}
        report, chosen = build_report(spec, args.input)
        if args.profile:
            report["profile"] = {"file": str(args.profile),
                                 "sha256": sha256(args.profile.read_bytes()).hexdigest()}
        output = {args.report: json.dumps(report, ensure_ascii=False, indent=2)+"\n"}
        if args.deck_plan:
            output[args.deck_plan] = json.dumps(deck_plan(spec, report, chosen, args.input), ensure_ascii=False, indent=2)+"\n"
        if args.script:
            output[args.script] = script_markdown(report)
        keep_sources(spec, args.input, output)
        for path in output:
            path.parent.mkdir(parents=True, exist_ok=True)
        for path, body in output.items():
            path.write_text(body, encoding="utf-8")
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as error:
        parser.exit(1, f"talk-plan: {error}\n")


if __name__ == "__main__":
    main()
