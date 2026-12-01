from .contracts import SkillExposures


def calculate(request: SkillExposures) -> dict:
    displays = request.displays
    audited_at = request.audited_at
    known = {}
    ignored = []
    for row in displays:
        if (
            not row["exposure"]
            or not row["device"]
            or type(row["clicked"]) is not bool
            or row["shown"] < 0
        ):
            raise ValueError("malformed equipment display")
        if row["shown"] > audited_at:
            ignored.append(row["exposure"])
            continue
        if known.setdefault(row["exposure"], row) != row:
            raise ValueError("contradictory equipment exposure")
    return {
        "counted_displays": sorted(known.values(), key=lambda row: row["exposure"]),
        "after_audit": sorted(set(ignored)),
    }


def review(request: SkillExposures, output: dict) -> dict:
    if not (
        len({row["exposure"] for row in output["counted_displays"]})
        == len(output["counted_displays"])
    ):
        raise ValueError("skill_exposures" + " 结果无法与业务输入对账")
    result = {
        "eligible_equipment_placements": len(output["counted_displays"]),
        "future_equipment_rows": len(output["after_audit"]),
        "number_of_equipment_kinds": len({row["device"] for row in output["counted_displays"]}),
    }
    counts = {}
    for exposure in output["counted_displays"]:
        station = counts.setdefault(exposure["device"], {"clicked": 0, "skipped": 0})
        if exposure["clicked"]:
            station["clicked"] += 1
        else:
            station["skipped"] += 1
    result["known_workshop_device_placements"] = counts
    return result
