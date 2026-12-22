from typing import Annotated

from fastapi import Path, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel, ResponseBaseModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_autotest.entity.vo.autotest_function_vo import AiGenerateModel, FunctionModel, FunctionTagModel
from module_autotest.entity.vo.autotest_variable_vo import VariableModel, VariableTreeModel
from module_autotest.service.autotest_function_service import AutoTestFunctionService
from module_autotest.service.autotest_variable_service import AutoTestVariableService
from utils.response_util import ResponseUtil

autotest_controller = APIRouterPro(
    prefix='/autotest',
    order_num=46,
    tags=['自动化测试'],
    dependencies=[PreAuthDependency()],
)

PLACEHOLDER_MODULES = (
    ('scenario', '场景管理'),
    ('case', '用例管理'),
    ('task', '任务管理'),
    ('config', '配置管理'),
    ('param', '参数配置'),
)


@autotest_controller.get(
    '/function/tree',
    response_model=DataResponseModel[list[dict]],
    summary='查询函数目录树',
    dependencies=[UserInterfaceAuthDependency('autotest:function:list')],
)
async def function_tree(
    db: Annotated[AsyncSession, DBSessionDependency()],
    project_id: Annotated[str | None, Query(alias='projectId')] = None,
) -> Response:
    return ResponseUtil.success(data=await AutoTestFunctionService.tree(db, project_id))


@autotest_controller.get(
    '/function/list',
    response_model=DataResponseModel[dict],
    summary='查询函数列表',
    dependencies=[UserInterfaceAuthDependency('autotest:function:list')],
)
async def function_list(
    db: Annotated[AsyncSession, DBSessionDependency()],
    cus_name: Annotated[str | None, Query(alias='cusName')] = None,
    cus_type: Annotated[int | None, Query(alias='cusType')] = None,
    cus_node: Annotated[str | None, Query(alias='cusNode')] = None,
    cus_project_id: Annotated[str | None, Query(alias='cusProjectId')] = None,
    page_num: Annotated[int, Query(alias='pageNum', ge=1)] = 1,
    page_size: Annotated[int, Query(alias='pageSize', ge=1, le=500)] = 15,
) -> Response:
    data = await AutoTestFunctionService.page_list(
        db, page_num, page_size, cus_name, cus_type, cus_node, cus_project_id
    )
    return ResponseUtil.success(
        rows=data['rows'],
        dict_content={'total': data['total'], 'pageNum': data['pageNum'], 'pageSize': data['pageSize']},
    )


@autotest_controller.get(
    '/function/{function_id}',
    response_model=DataResponseModel[dict],
    summary='查询函数详情',
    dependencies=[UserInterfaceAuthDependency('autotest:function:list')],
)
async def function_detail(
    function_id: Annotated[str, Path(alias='function_id')],
    db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    return ResponseUtil.success(data=await AutoTestFunctionService.detail(db, function_id))


@autotest_controller.post(
    '/function/tags',
    response_model=ResponseBaseModel,
    summary='批量设置函数标签',
    dependencies=[UserInterfaceAuthDependency('autotest:function:tag')],
)
async def function_set_tags(
    data: FunctionTagModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    count = await AutoTestFunctionService.set_tags(db, data.ids, data.tags, user)
    return ResponseUtil.success(msg=f'已更新 {count} 个函数的标签')


@autotest_controller.post(
    '/function/ai-generate',
    response_model=DataResponseModel[dict],
    summary='AI生成函数（占位）',
    dependencies=[UserInterfaceAuthDependency('autotest:function:ai')],
)
async def function_ai_generate(data: AiGenerateModel) -> Response:
    return ResponseUtil.success(data=AutoTestFunctionService.ai_generate_placeholder(data))


@autotest_controller.post(
    '/function/generate-smoke',
    response_model=DataResponseModel[dict],
    summary='生成冒烟测试（占位）',
    dependencies=[UserInterfaceAuthDependency('autotest:function:list')],
)
async def function_generate_smoke() -> Response:
    return ResponseUtil.success(data=AutoTestFunctionService.smoke_generate_placeholder())


@autotest_controller.post(
    '/function/debug',
    response_model=DataResponseModel[dict],
    summary='调试函数（占位）',
    dependencies=[UserInterfaceAuthDependency('autotest:function:edit')],
)
async def function_debug(data: FunctionModel) -> Response:
    return ResponseUtil.success(data=AutoTestFunctionService.debug_placeholder(data))


@autotest_controller.post(
    '/function',
    response_model=DataResponseModel[dict],
    summary='新增函数',
    dependencies=[UserInterfaceAuthDependency('autotest:function:add')],
)
async def function_add(
    data: FunctionModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    return ResponseUtil.success(msg='新增成功', data=await AutoTestFunctionService.add(db, data, user))


@autotest_controller.put(
    '/function',
    response_model=DataResponseModel[dict],
    summary='编辑函数',
    dependencies=[UserInterfaceAuthDependency('autotest:function:edit')],
)
async def function_update(
    data: FunctionModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    return ResponseUtil.success(msg='更新成功', data=await AutoTestFunctionService.update_function(db, data, user))


@autotest_controller.delete(
    '/function/{ids}',
    response_model=ResponseBaseModel,
    summary='删除函数',
    dependencies=[UserInterfaceAuthDependency('autotest:function:remove')],
)
async def function_delete(
    ids: Annotated[str, Path()],
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await AutoTestFunctionService.delete_functions(db, ids, user)
    return ResponseUtil.success(msg='删除成功')


@autotest_controller.post(
    '/function/{function_id}/copy',
    response_model=DataResponseModel[dict],
    summary='复制函数',
    dependencies=[UserInterfaceAuthDependency('autotest:function:copy')],
)
async def function_copy(
    function_id: Annotated[str, Path(alias='function_id')],
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    return ResponseUtil.success(msg='复制成功', data=await AutoTestFunctionService.copy_function(db, function_id, user))


@autotest_controller.get(
    '/variable/tree',
    response_model=DataResponseModel[list[dict]],
    summary='查询变量目录树',
    dependencies=[UserInterfaceAuthDependency('autotest:variable:list')],
)
async def variable_tree(
    db: Annotated[AsyncSession, DBSessionDependency()],
    project_id: Annotated[str | None, Query(alias='projectId')] = None,
    name: Annotated[str | None, Query()] = None,
) -> Response:
    return ResponseUtil.success(data=await AutoTestVariableService.tree(db, project_id, name))


@autotest_controller.post(
    '/variable/tree',
    response_model=DataResponseModel[dict],
    summary='新增变量目录',
    dependencies=[UserInterfaceAuthDependency('autotest:variable:add')],
)
async def variable_tree_add(
    data: VariableTreeModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    return ResponseUtil.success(msg='新增成功', data=await AutoTestVariableService.add_tree(db, data, user))


@autotest_controller.put(
    '/variable/tree',
    response_model=DataResponseModel[dict],
    summary='重命名变量目录',
    dependencies=[UserInterfaceAuthDependency('autotest:variable:edit')],
)
async def variable_tree_update(
    data: VariableTreeModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    return ResponseUtil.success(msg='更新成功', data=await AutoTestVariableService.update_tree(db, data, user))


@autotest_controller.delete(
    '/variable/tree/{node_id}',
    response_model=ResponseBaseModel,
    summary='删除变量目录',
    dependencies=[UserInterfaceAuthDependency('autotest:variable:remove')],
)
async def variable_tree_delete(
    node_id: Annotated[str, Path(alias='node_id')],
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await AutoTestVariableService.delete_tree(db, node_id, user)
    return ResponseUtil.success(msg='删除成功')


@autotest_controller.get(
    '/variable/list',
    response_model=DataResponseModel[dict],
    summary='查询变量列表',
    dependencies=[UserInterfaceAuthDependency('autotest:variable:list')],
)
async def variable_list(
    db: Annotated[AsyncSession, DBSessionDependency()],
    var_node: Annotated[str | None, Query(alias='varNode')] = None,
    var_name: Annotated[str | None, Query(alias='varName')] = None,
    project_id: Annotated[str | None, Query(alias='projectId')] = None,
    page_num: Annotated[int, Query(alias='pageNum', ge=1)] = 1,
    page_size: Annotated[int, Query(alias='pageSize', ge=1, le=500)] = 15,
) -> Response:
    data = await AutoTestVariableService.page_list(db, page_num, page_size, var_node, var_name, project_id)
    return ResponseUtil.success(
        rows=data['rows'],
        dict_content={'total': data['total'], 'pageNum': data['pageNum'], 'pageSize': data['pageSize']},
    )


@autotest_controller.get(
    '/variable/{var_id}',
    response_model=DataResponseModel[dict],
    summary='查询变量详情',
    dependencies=[UserInterfaceAuthDependency('autotest:variable:list')],
)
async def variable_detail(
    var_id: Annotated[str, Path(alias='var_id')],
    db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    return ResponseUtil.success(data=await AutoTestVariableService.detail(db, var_id))


@autotest_controller.post(
    '/variable',
    response_model=DataResponseModel[dict],
    summary='新增变量',
    dependencies=[UserInterfaceAuthDependency('autotest:variable:add')],
)
async def variable_add(
    data: VariableModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    return ResponseUtil.success(msg='新增成功', data=await AutoTestVariableService.add(db, data, user))


@autotest_controller.put(
    '/variable',
    response_model=DataResponseModel[dict],
    summary='编辑变量',
    dependencies=[UserInterfaceAuthDependency('autotest:variable:edit')],
)
async def variable_update(
    data: VariableModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    return ResponseUtil.success(msg='更新成功', data=await AutoTestVariableService.update_variable(db, data, user))


@autotest_controller.delete(
    '/variable/{ids}',
    response_model=ResponseBaseModel,
    summary='删除变量',
    dependencies=[UserInterfaceAuthDependency('autotest:variable:remove')],
)
async def variable_delete(
    ids: Annotated[str, Path()],
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await AutoTestVariableService.delete_variables(db, ids, user)
    return ResponseUtil.success(msg='删除成功')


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


for _module_path, _module_name in PLACEHOLDER_MODULES:
    _register_placeholder_list(_module_path, _module_name)
