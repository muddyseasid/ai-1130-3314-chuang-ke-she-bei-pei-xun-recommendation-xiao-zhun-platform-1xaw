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


POLICY = "按展示标识去重，忽略截断后的展示并保留每条设备去向。"
STAGE = "skill_exposures"


class DisplaysRow(TypedDict):
    clicked: StrictBool
    device: StrictStr
    exposure: StrictStr
    shown: StrictInt


class SkillExposures(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    displays: list[DisplaysRow]
    audited_at: StrictInt

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if self.audited_at < 0:
            raise ValueError("抽查日期不能早于日志起点")
        if len(self.displays) > 100_000:
            raise ValueError("请拆分大批培训推荐展示")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> SkillExposures:
    try:
        return SkillExposures.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = SkillExposures.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
