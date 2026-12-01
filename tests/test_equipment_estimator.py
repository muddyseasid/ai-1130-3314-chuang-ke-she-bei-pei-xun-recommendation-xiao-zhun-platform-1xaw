from copy import deepcopy

import pytest
from maker_prob.equipment_estimator.service import execute, inspect, schema
from maker_prob.equipment_estimator.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "counted_displays": [
        {"clicked": True, "device": "Laser", "exposure": "E1", "shown": 1},
        {"clicked": True, "device": "Laser", "exposure": "E2", "shown": 2},
        {"clicked": True, "device": "Lathe", "exposure": "E3", "shown": 3},
        {"clicked": False, "device": "Lathe", "exposure": "E4", "shown": 4},
        {"clicked": True, "device": "Laser", "exposure": "E5", "shown": 19},
    ],
    "training_labels": {"E1": 1, "E2": 1, "E3": 0},
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_equipment_estimator_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "device_predictions.Laser.cvr") == 0.5
    assert value_at(payload, "holdout_predictions.0.pred") == 0.4


def test_holdout_probability_excludes_its_own_label(inputs):
    amendment = {"training_labels": {"E1": 0, "E2": 1, "E3": 0}}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "holdout_predictions.0.pred") == 0.4
    assert value_at(payload, "holdout_predictions.1.pred") == 0.2


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "equipment_estimator"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["counted_displays"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "counted_displays"
    assert "counted_displays" in schema()["required"]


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
