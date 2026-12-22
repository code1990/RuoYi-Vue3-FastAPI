from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class VariableModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    var_id: str | None = None
    var_node: str | None = Field(default=None, max_length=64)
    var_name: str | None = Field(default=None, max_length=500)
    var_value: str | None = None
    var_desc: str | None = Field(default=None, max_length=500)
    var_type: str | None = Field(default='String', max_length=20)
    project_id: str | None = Field(default=None, max_length=64)


class VariableTreeModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: str | None = None
    parent_id: str | None = Field(default=None, max_length=50)
    name: str | None = Field(default=None, max_length=500)
    project_id: str | None = Field(default=None, max_length=50)
