from .contracts import SeatDispatch


def calculate(request: SeatDispatch) -> dict:
    device_predictions = request.device_predictions
    calibration = request.calibration
    pending_training = request.pending_training
    ece = request.ece
    capacity = request.capacity
    min_clicks = request.min_clicks
    max_ece = request.max_ece
    priority_devices = request.priority_devices
    if (
        min_clicks < 1
        or not 0 <= max_ece <= 1
        or any(type(v) is not int or v < 0 for v in capacity.values())
    ):
        raise ValueError("invalid training seat policy")
    reasons = []
    if ece is None or ece > max_ece:
        reasons.append("CALIBRATION_UNRELIABLE")
    seats = []
    if not reasons:
        for device in dict.fromkeys(priority_devices):
            stats = device_predictions.get(device)
            if stats and stats["mature"] >= min_clicks and capacity.get(device, 0) > 0:
                seats.append(
                    {
                        "device": device,
                        "seats": capacity[device],
                        "conversion": round(stats["ctr"] * stats["cvr"], 8),
                    }
                )
    if not seats and not reasons:
        reasons.append("NO_SUPPORTED_DEVICE")
    outcome = {
        "decision": "ISSUE_TRAINING_SEATS" if seats else "HOLD_TRAINING_SEATS",
        "seat_register": seats,
        "ece": ece,
        "calibration_report": calibration,
        "awaiting": len(pending_training),
        "reasons": reasons,
    }
    outcome["handoff"] = handoff(request, outcome)
    return outcome


def review(request: SeatDispatch, output: dict) -> dict:
    if not (
        len(output["seat_register"]) == len({row["device"] for row in output["seat_register"]})
    ):
        raise ValueError("seat_dispatch" + " 结果无法与业务输入对账")
    result = {
        "released_training_seats": sum(row["seats"] for row in output["seat_register"]),
        "scheduled_training_devices": len(output["seat_register"]),
        "calibrator_allowed": output["ece"] is not None and output["ece"] <= request.max_ece,
    }
    return result


def handoff(request: SeatDispatch, outcome: dict) -> dict:
    """将批准的工场培训名额转换为班组配额，保留每台设备的成熟点击与估计完课人数。"""
    schedules = []
    for result in outcome["seat_register"]:
        device = result["device"]
        traits = request.device_predictions[device]
        schedules.append(
            {
                "equipment": device,
                "approved_seats": result["seats"],
                "estimated_completions": round(result["seats"] * traits["cvr"], 3),
                "reference_click_support": traits["mature"],
            }
        )
    remaining = {equipment: count for equipment, count in request.capacity.items()}
    for schedule in schedules:
        remaining[schedule["equipment"]] -= schedule["approved_seats"]
    return {
        "training_slots": schedules,
        "unused_capacity": remaining,
        "required_ece_ceiling": request.max_ece,
        "observed_ece": outcome["ece"],
        "pending_completions": outcome["awaiting"],
    }
