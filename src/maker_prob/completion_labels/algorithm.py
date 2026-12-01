from .contracts import CompletionLabels
from collections import defaultdict


def calculate(request: CompletionLabels) -> dict:
    counted_displays = request.counted_displays
    training = request.training
    audited_at = request.audited_at
    conversion_window = request.conversion_window
    if conversion_window < 1:
        raise ValueError("invalid completion horizon")
    completions = defaultdict(set)
    for event in training:
        if event["done"] <= audited_at:
            completions[event["exposure"]].add(event["done"])
    labels = {}
    waiting = []
    for row in counted_displays:
        if not row["clicked"]:
            continue
        key = row["exposure"]
        until = row["shown"] + conversion_window
        if until > audited_at:
            waiting.append(key)
            continue
        labels[key] = int(any(row["shown"] <= point < until for point in completions[key]))
    return {"training_labels": labels, "pending_training": sorted(waiting)}


def review(request: CompletionLabels, output: dict) -> dict:
    if not (set(output["training_labels"]).isdisjoint(output["pending_training"])):
        raise ValueError("completion_labels" + " 结果无法与业务输入对账")
    result = {
        "attributed_course_passes": sum(output["training_labels"].values()),
        "pending_course_outcomes": len(output["pending_training"]),
        "settled_course_clicks": len(output["training_labels"]),
    }
    return result
