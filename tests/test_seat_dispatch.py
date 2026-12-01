from copy import deepcopy

import pytest
from maker_prob.seat_dispatch.service import execute, inspect, schema
from maker_prob.seat_dispatch.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "device_predictions": {
        "Laser": {
            "shows": 3,
            "clicks": 3,
            "mature": 2,
            "complete": 2,
            "ctr": 0.66666667,
            "cvr": 0.5,
        },
        "Lathe": {"shows": 2, "clicks": 1, "mature": 1, "complete": 0, "ctr": 0.4, "cvr": 0.2},
    },
    "calibration": [
        {"lo": 0, "hi": 0.3, "count": 1, "observed": 0.0, "expected": 0.25},
        {"lo": 0.3, "hi": 0.6, "count": 2, "observed": 1.0, "expected": 0.4},
        {"lo": 0.6, "hi": 1, "count": 0, "observed": None, "expected": None},
    ],
    "pending_training": ["E5"],
    "ece": 0.48333333,
    "capacity": {"Laser": 1, "Lathe": 2},
    "min_clicks": 1,
    "max_ece": 0.5,
    "priority_devices": ["Laser", "Laser", "Lathe"],
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_seat_dispatch_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "decision") == "ISSUE_TRAINING_SEATS"
    assert value_at(payload, "seat_register.0.device") == "Laser"
    assert value_at(payload, "seat_register.1.device") == "Lathe"


def test_biased_probability_cannot_release_any_class_capacity(inputs):
    amendment = {"max_ece": 0}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "decision") == "HOLD_TRAINING_SEATS"
    assert value_at(payload, "seat_register") == []


def test_duplicate_priority_device_does_not_obtain_a_second_quota(inputs):
    amendment = {"priority_devices": ["Laser", "Laser"]}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "seat_register.0.seats") == 1


def test_policy_recheck_respects_existing_calibrated_inputs(inputs):
    amendment = {"min_clicks": 3}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "decision") == "HOLD_TRAINING_SEATS"
    assert value_at(payload, "reasons") == ["NO_SUPPORTED_DEVICE"]


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "seat_dispatch"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["device_predictions"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "device_predictions"
    assert "device_predictions" in schema()["required"]


def test_stage_observations_are_present_and_stable(inputs):
    stage_record = inspect(inputs)
    assert stage_record["observations"]
    assert stage_record["observations"] == inspect(inputs)["observations"]


def test_stage_never_mutates_the_request(inputs):
    pristine = deepcopy(inputs)
    first = execute(inputs)
    second = execute(inputs)
    assert inputs == pristine
    assert first == second
    assert first is not second
