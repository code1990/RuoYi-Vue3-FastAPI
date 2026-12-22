from datetime import date

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ProjectModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    p_sid: str | None = None
    p_name: str | None = Field(default=None, max_length=200)
    p_sno: str | None = Field(default=None, max_length=100)
    p_tree_sid: str | None = Field(default=None, max_length=50)
    p_type: str | None = Field(default=None, max_length=20)
    p_mode: str | None = Field(default=None, max_length=20)
    p_manager: str | None = Field(default=None, max_length=500)
    p_org: str | None = Field(default=None, max_length=200)
    p_aim: str | None = Field(default=None, max_length=500)
    p_desc: str | None = Field(default=None, max_length=500)
    p_status: str | None = Field(default='1', max_length=20)
    p_start_time: date | None = None
    p_end_time: date | None = None
    p_dev_name: str | None = Field(default=None, max_length=200)
    p_dev_sno: str | None = Field(default=None, max_length=100)
    p_dev_info: str | None = Field(default=None, max_length=500)
