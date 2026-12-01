from collections.abc import Mapping
from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    JsonValue,
    StrictBool,
    StrictInt,
    StrictStr,
    ValidationError,
    model_validator,
)


from typing_extensions import NotRequired, TypedDict


POLICY = "只有校准误差足够小和点击数达标的设备才分配正式席位，按设备去重。"
STAGE = "seat_dispatch"


class CalibrationRow(TypedDict):
    count: StrictInt
    expected: float | None
    hi: float
    lo: float
    observed: float | None


class SeatDispatch(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    device_predictions: dict[str, JsonValue]
    calibration: list[CalibrationRow]
    pending_training: list[StrictStr]
    ece: JsonValue
    capacity: dict[str, JsonValue]
    min_clicks: StrictInt
    max_ece: float
    priority_devices: list[StrictStr]

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if any(not device.strip() for device in self.priority_devices):
            raise ValueError("设备席位调度单含空设备号")
        if any(seats > 1000 for seats in self.capacity.values()):
            raise ValueError("单设备培训场次席位超限")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> SeatDispatch:
    try:
        return SeatDispatch.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = SeatDispatch.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
