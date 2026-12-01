from copy import deepcopy

import pytest
from maker_prob.calibration_bins.service import execute, inspect, schema
from maker_prob.calibration_bins.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "holdout_predictions": [
        {"key": "E1", "label": 1, "pred": 0.4},
        {"key": "E2", "label": 1, "pred": 0.4},
        {"key": "E3", "label": 0, "pred": 0.25},
    ],
    "bin_edges": [0, 0.3, 0.6, 1],
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_calibration_bins_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "calibration.1.count") == 2
    assert value_at(payload, "ece") == 0.48333333


def test_empty_calibration_has_no_certifiable_ece(inputs):
    amendment = {"holdout_predictions": []}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "ece") == None
    assert value_at(payload, "calibration.1.observed") == None


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "calibration_bins"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["holdout_predictions"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "holdout_predictions"
    assert "holdout_predictions" in schema()["required"]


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
