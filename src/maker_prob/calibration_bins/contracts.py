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


POLICY = "用左闭右开分桶，概率 1 归最后一箱。计算匹配概率与实际完课之间的 ECE。"
STAGE = "calibration_bins"


class HoldoutPredictionsRow(TypedDict):
    key: StrictStr
    label: StrictInt | None
    pred: float


class CalibrationBins(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    holdout_predictions: list[HoldoutPredictionsRow]
    bin_edges: JsonValue

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if not isinstance(self.bin_edges, list) or len(self.bin_edges) > 51:
            raise ValueError("校准分桶须为最多51个边界的数组")
        if len({row["key"] for row in self.holdout_predictions}) != len(self.holdout_predictions):
            raise ValueError("一次展示只贡献一个留一预测")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> CalibrationBins:
    try:
        return CalibrationBins.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = CalibrationBins.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
