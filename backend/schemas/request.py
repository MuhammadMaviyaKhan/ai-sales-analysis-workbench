from typing import Literal

from pydantic import BaseModel, Field, StrictBool, StringConstraints, ConfigDict
from typing_extensions import Annotated

Month = Annotated[str, StringConstraints(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$")]


class Request(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    question: str = Field(min_length=1, max_length=800)
    search: StrictBool = False
    rows: list[dict] = Field(min_length=1, max_length=5000)


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["monthly_trend","product_line_comparison","sales_decline_analysis","missing_data_response"]
    months: list[Month] = Field(max_length=120)
    product: str = Field(max_length=100)
    profit: StrictBool
    report_month: Month | None
