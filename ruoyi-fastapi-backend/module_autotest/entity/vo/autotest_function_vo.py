from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class FunctionParamModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    cus_in_para_sid: str | None = None
    cus_fun_sid: str | None = None
    cus_para_name: str | None = None
    cus_para_type: str | None = None
    cus_para_sort: int | None = None
    cus_para_io_type: str | None = None
    cus_para_desc: str | None = None
    cus_para_name_zh: str | None = None
    cus_para_length: str | None = None
    cus_para_enum: str | None = None
    cus_para_default_value: str | None = None
    cus_para_required: int | None = None
    cus_control_type: str | None = None
    old_cus_para_id: str | None = None


class FunctionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: str | None = None
    cus_name: str | None = Field(default=None, max_length=200)
    cus_name_zh: str | None = Field(default=None, max_length=500)
    cus_node: str | None = Field(default=None, max_length=50)
    cus_type: int | None = None
    cus_desc: str | None = None
    cus_is_step: str | None = None
    cus_language_type: int | None = None
    cus_code_block: str | None = None
    cus_stage: str | None = None
    cus_is_sync: int | None = 0
    cus_project_id: str | None = None
    atf_func_id: str | None = None
    is_step_function: int | None = 0
    func_type: str | None = None
    system_name: str | None = None
    tags: list[str] | None = None
    params: list[FunctionParamModel] | None = None


class FunctionTagModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class AiGenerateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    cus_name: str | None = None
    cus_name_zh: str | None = None
    cus_desc: str | None = None
    language_type: int | None = 1
    prompt: str | None = None
