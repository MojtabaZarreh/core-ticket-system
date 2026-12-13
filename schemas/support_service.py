from pydantic import BaseModel, ConfigDict, Field


class SupportServiceCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    slug: str = Field(
        min_length=1,
        max_length=64,
        pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$",
    )
    domain: str | None = Field(default=None, min_length=1, max_length=100)



class SupportServiceSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    domain: str | None


class SupportServiceResponse(SupportServiceSummary):
    is_active: bool