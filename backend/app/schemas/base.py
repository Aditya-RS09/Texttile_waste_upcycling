from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    """Python uses snake_case, the React/Flutter apps use camelCase.

    Responses go out as camelCase (`business_type` -> `businessType`), and
    requests are accepted in either style.
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )
