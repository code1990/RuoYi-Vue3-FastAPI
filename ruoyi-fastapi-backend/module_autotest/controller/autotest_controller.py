from typing import Annotated

from fastapi import Query, Response

from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel
from utils.response_util import ResponseUtil

autotest_controller = APIRouterPro(
    prefix='/autotest',
    order_num=46,
    tags=['自动化测试'],
    dependencies=[PreAuthDependency()],
)

PLACEHOLDER_MODULES = (
    ('function', '函数管理'),
    ('scenario', '场景管理'),
    ('case', '用例管理'),
    ('task', '任务管理'),
    ('config', '配置管理'),
    ('variable', '变量管理'),
    ('param', '参数配置'),
)


def _register_placeholder_list(module_path: str, module_name: str) -> None:
    perm = f'autotest:{module_path}:list'

    @autotest_controller.get(
        f'/{module_path}/list',
        response_model=DataResponseModel[dict],
        summary=f'查询{module_name}列表（占位）',
        dependencies=[UserInterfaceAuthDependency(perm)],
    )
    async def placeholder_list(
        page_num: Annotated[int, Query(alias='pageNum', ge=1)] = 1,
        page_size: Annotated[int, Query(alias='pageSize', ge=1, le=1000)] = 10,
    ) -> Response:
        return ResponseUtil.success(
            data={
                'rows': [],
                'total': 0,
                'pageNum': page_num,
                'pageSize': page_size,
                'placeholder': True,
            }
        )

    placeholder_list.__name__ = f'{module_path}_list'


for _module_path, _module_name in PLACEHOLDER_MODULES:
    _register_placeholder_list(_module_path, _module_name)
