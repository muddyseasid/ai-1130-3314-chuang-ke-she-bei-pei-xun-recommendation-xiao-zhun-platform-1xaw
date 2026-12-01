from copy import deepcopy

import pytest
from maker_prob.skill_exposures.service import execute, inspect, schema
from maker_prob.skill_exposures.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "displays": [
        {"exposure": "E1", "device": "Laser", "shown": 1, "clicked": True},
        {"exposure": "E2", "device": "Laser", "shown": 2, "clicked": True},
        {"exposure": "E3", "device": "Lathe", "shown": 3, "clicked": True},
        {"exposure": "E4", "device": "Lathe", "shown": 4, "clicked": False},
        {"exposure": "E5", "device": "Laser", "shown": 19, "clicked": True},
    ],
    "audited_at": 20,
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_skill_exposures_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "counted_displays.0.device") == "Laser"
    assert value_at(payload, "after_audit") == []


def test_future_equipment_displays_do_not_enter_calibration(inputs):
    amendment = {"audited_at": 3}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "after_audit") == ["E4", "E5"]


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "skill_exposures"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["displays"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "displays"
    assert "displays" in schema()["required"]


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
