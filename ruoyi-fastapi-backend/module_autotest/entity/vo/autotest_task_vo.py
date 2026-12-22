from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class TaskModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    task_id: str | None = None
    task_name: str | None = Field(default=None, max_length=500)
    task_status: int | None = 1
    task_type: int | None = 1
    task_desc: str | None = Field(default=None, max_length=500)
    task_cron: str | None = Field(default=None, max_length=50)
    env_id: str | None = Field(default=None, max_length=50)
    agent_ids: str | None = None
    error_retry_count: int | None = 0
    single_exec_number: int | None = 1
    project_id: str | None = Field(default=None, max_length=50)
    task_source: str | None = None
    exec_set_ids: list[str] | None = None


class TaskExecuteModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    env_id: str | None = None
    agent_ids: str | None = None
    error_retry_count: int | None = 0
    single_exec_number: int | None = 1


class TaskStatusModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    task_status: int


class ExecutionStatusModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    record_id: str
    task_status: int


class RecordIdsModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    record_ids: list[str] = Field(default_factory=list)


class ExecutionRerunModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    record_id: str
