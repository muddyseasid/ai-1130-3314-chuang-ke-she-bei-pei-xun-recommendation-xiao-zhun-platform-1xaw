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


POLICY = "设备概率有 Beta 先验。校准使用逐曝光留一概率，避免拿同样本标签预测自身。"
STAGE = "equipment_estimator"


class CountedDisplaysRow(TypedDict):
    clicked: StrictBool
    device: StrictStr
    exposure: StrictStr
    shown: StrictInt


class EquipmentEstimator(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    counted_displays: list[CountedDisplaysRow]
    training_labels: dict[str, JsonValue]

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if self.training_labels.keys() - {row["exposure"] for row in self.counted_displays}:
            raise ValueError("训练转化标签须关联可见曝光")
        if len({row["exposure"] for row in self.counted_displays}) != len(self.counted_displays):
            raise ValueError("预估入口的曝光标识须唯一")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> EquipmentEstimator:
    try:
        return EquipmentEstimator.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = EquipmentEstimator.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
