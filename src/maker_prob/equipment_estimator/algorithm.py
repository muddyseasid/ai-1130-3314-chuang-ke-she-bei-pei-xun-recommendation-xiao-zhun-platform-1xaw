from .contracts import EquipmentEstimator
from collections import defaultdict


def calculate(request: EquipmentEstimator) -> dict:
    counted_displays = request.counted_displays
    training_labels = request.training_labels
    book = defaultdict(lambda: {"shows": 0, "clicks": 0, "mature": 0, "complete": 0})
    for row in counted_displays:
        stats = book[row["device"]]
        stats["shows"] += 1
        stats["clicks"] += row["clicked"]
        key = row["exposure"]
        if key in training_labels:
            label = training_labels[key]
            if not row["clicked"] or type(label) is not int or label not in (0, 1):
                raise ValueError("invalid completion data")
            stats["mature"] += 1
            stats["complete"] += label
    predictions = {}
    for device, stats in sorted(book.items()):
        predictions[device] = {
            **stats,
            "ctr": round((stats["clicks"] + 1) / (stats["shows"] + 3), 8),
            "cvr": round((stats["complete"] + 1) / (stats["mature"] + 4), 8),
        }
    pairs = []
    for row in counted_displays:
        label = training_labels.get(row["exposure"])
        if label is None:
            continue
        stats = book[row["device"]]
        pairs.append(
            {
                "key": row["exposure"],
                "label": label,
                "pred": round((stats["complete"] - label + 1) / (stats["mature"] + 3), 8),
            }
        )
    return {"device_predictions": predictions, "holdout_predictions": pairs}


def review(request: EquipmentEstimator, output: dict) -> dict:
    if not (all(0 <= row["pred"] <= 1 for row in output["holdout_predictions"])):
        raise ValueError("equipment_estimator" + " 结果无法与业务输入对账")
    result = {
        "device_model_count": len(output["device_predictions"]),
        "holdout_records": len(output["holdout_predictions"]),
        "average_observed_conversion": sum(row["label"] for row in output["holdout_predictions"])
        / len(output["holdout_predictions"])
        if output["holdout_predictions"]
        else None,
    }
    return result
