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


POLICY = "只给已过完整表现窗的点击打标，右边界完课不会归入早先展示。"
STAGE = "completion_labels"


class CountedDisplaysRow(TypedDict):
    clicked: StrictBool
    device: StrictStr
    exposure: StrictStr
    shown: StrictInt


class TrainingRow(TypedDict):
    done: StrictInt
    exposure: StrictStr


class CompletionLabels(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    counted_displays: list[CountedDisplaysRow]
    training: list[TrainingRow]
    audited_at: StrictInt
    conversion_window: StrictInt

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if any(row["done"] < 0 for row in self.training):
            raise ValueError("完课时刻不得小于零")
        if self.conversion_window > 365:
            raise ValueError("完课转化窗不能超过一年")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> CompletionLabels:
    try:
        return CompletionLabels.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = CompletionLabels.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
