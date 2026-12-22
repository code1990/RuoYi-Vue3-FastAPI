from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class CaseTreeModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: str | None = None
    parent_id: str | None = Field(default=None, max_length=50)
    name: str | None = Field(default=None, max_length=500)
    project_id: str | None = Field(default=None, max_length=50)
    pkname: str | None = Field(default=None, max_length=200)
    atfsync: int | None = 0


class CaseStepParaModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    tcs_sid: str | None = None
    tcs_case_info_id: str | None = None
    tcs_para_name: str | None = Field(default=None, max_length=500)
    tcs_data_req: str | None = None
    tcs_expectation: str | None = None
    tcs_function_para_id: str | None = Field(default=None, max_length=100)
    tcs_io_type: str | None = Field(default='In', max_length=20)
    tcs_operator: str | None = Field(default=None, max_length=50)
    tcs_precision: str | None = Field(default=None, max_length=50)
    tcs_control_type: str | None = Field(default=None, max_length=50)
    tcs_sync: int | None = 0


class CaseStepModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: str | None = None
    tcs_case_sid: str | None = None
    tcs_ext_id: str | None = Field(default=None, max_length=100)
    tcs_name: str | None = Field(default=None, max_length=500)
    tcs_remark: str | None = Field(default=None, max_length=500)
    tcs_type: int | None = 1
    tcs_sort: int | None = 1
    tcs_sort_str: str | None = Field(default=None, max_length=20)
    tcs_is_enable: int | None = 1
    paras: list[CaseStepParaModel] | None = None


class CaseModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    tc_sid: str | None = None
    tc_tree_node: str | None = Field(default=None, max_length=50)
    tc_sno: str | None = Field(default=None, max_length=100)
    tc_name: str | None = Field(default=None, max_length=500)
    tc_desc: str | None = None
    tc_type: int | None = 1
    tc_status: int | None = 1
    tc_priority_type: str | None = Field(default=None, max_length=20)
    tc_transaction_type: str | None = Field(default=None, max_length=50)
    group_status: str | None = Field(default=None, max_length=50)
    exec_mark: str | None = Field(default=None, max_length=50)
    system_name: str | None = Field(default=None, max_length=200)
    is_function_change: str | None = Field(default=None, max_length=500)
    atf_case_sid: str | None = Field(default=None, max_length=100)
    mc_sid: str | None = Field(default=None, max_length=100)
    mc_no: str | None = Field(default=None, max_length=100)
    tc_tags: str | None = Field(default=None, max_length=500)
    project_id: str | None = Field(default=None, max_length=50)
    steps: list[CaseStepModel] | None = None


class CaseTagModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    ids: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class TestSetModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    set_id: str | None = None
    set_name: str | None = Field(default=None, max_length=500)
    set_desc: str | None = None
    set_level: str | None = Field(default=None, max_length=20)
    project_id: str | None = Field(default=None, max_length=50)
    case_ids: list[str] | None = None


class RunModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    target_type: str | None = 'case'
    target_id: str | None = None
    env_id: str | None = 'test'
    agent_ids: str | None = '56'
    project_id: str | None = '517'
