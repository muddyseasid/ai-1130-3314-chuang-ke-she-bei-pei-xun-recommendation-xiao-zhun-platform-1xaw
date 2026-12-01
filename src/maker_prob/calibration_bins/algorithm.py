from .contracts import CalibrationBins
from bisect import bisect_right
from math import fsum


def calculate(request: CalibrationBins) -> dict:
    holdout_predictions = request.holdout_predictions
    bin_edges = request.bin_edges
    if (
        len(bin_edges) < 2
        or bin_edges[0] != 0
        or bin_edges[-1] != 1
        or any(left >= right for left, right in zip(bin_edges, bin_edges[1:]))
    ):
        raise ValueError("invalid calibration bin boundaries")
    buckets = [[] for _ in bin_edges[1:]]
    for item in holdout_predictions:
        if not 0 <= item["pred"] <= 1 or item["label"] not in [0, 1]:
            raise ValueError("invalid calibration point")
        index = min(len(buckets) - 1, bisect_right(bin_edges, item["pred"]) - 1)
        buckets[index].append(item)
    stats = []
    for start, end, rows in zip(bin_edges, bin_edges[1:], buckets):
        total = len(rows)
        observed = fsum(row["label"] for row in rows) / total if total else None
        expected = fsum(row["pred"] for row in rows) / total if total else None
        stats.append(
            {"lo": start, "hi": end, "count": total, "observed": observed, "expected": expected}
        )
    count = len(holdout_predictions)
    ece = (
        fsum(row["count"] * abs(row["observed"] - row["expected"]) for row in stats if row["count"])
        / count
        if count
        else None
    )
    return {"calibration": stats, "ece": round(ece, 8) if ece is not None else None}


def review(request: CalibrationBins, output: dict) -> dict:
    if not (sum(row["count"] for row in output["calibration"]) == len(request.holdout_predictions)):
        raise ValueError("calibration_bins" + " 结果无法与业务输入对账")
    result = {
        "ece_bin_count": len(output["calibration"]),
        "occupied_probability_buckets": sum(bool(row["count"]) for row in output["calibration"]),
        "evaluated_completion_points": sum(row["count"] for row in output["calibration"]),
    }
    return result
