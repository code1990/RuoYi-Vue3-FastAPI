from typing import Annotated

from fastapi import Path, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel, ResponseBaseModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_autotest.entity.vo.autotest_case_vo import CaseModel, CaseTagModel, CaseTreeModel, RunModel, TestSetModel
from module_autotest.entity.vo.autotest_function_vo import AiGenerateModel, FunctionModel, FunctionTagModel
from module_autotest.entity.vo.autotest_project_vo import ProjectModel
from module_autotest.entity.vo.autotest_task_vo import (
    ExecutionRerunModel,
    ExecutionStatusModel,
    RecordIdsModel,
    TaskExecuteModel,
    TaskModel,
    TaskStatusModel,
)
from module_autotest.entity.vo.autotest_variable_vo import VariableModel, VariableTreeModel
from module_autotest.service.autotest_case_service import AutoTestCaseService
from module_autotest.service.autotest_function_service import AutoTestFunctionService
from module_autotest.service.autotest_project_service import AutoTestProjectService
from module_autotest.service.autotest_task_service import AutoTestTaskService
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


@autotest_controller.get(
    '/task/exec-set/list',
    response_model=DataResponseModel[dict],
    summary='查询可选执行集',
    dependencies=[UserInterfaceAuthDependency('autotest:task:list')],
)
async def task_exec_set_list(
    db: Annotated[AsyncSession, DBSessionDependency()],
    set_name: Annotated[str | None, Query(alias='setName')] = None,
    project_id: Annotated[str | None, Query(alias='projectId')] = None,
    page_num: Annotated[int, Query(alias='pageNum', ge=1)] = 1,
    page_size: Annotated[int, Query(alias='pageSize', ge=1, le=500)] = 15,
) -> Response:
    data = await AutoTestTaskService.exec_set_list(db, page_num, page_size, set_name, project_id)
    return ResponseUtil.success(
        rows=data['rows'],
        dict_content={'total': data['total'], 'pageNum': data['pageNum'], 'pageSize': data['pageSize']},
    )


@autotest_controller.get(
    '/task/list',
    response_model=DataResponseModel[dict],
    summary='查询测试任务列表',
    dependencies=[UserInterfaceAuthDependency('autotest:task:list')],
)
async def task_list(
    db: Annotated[AsyncSession, DBSessionDependency()],
    task_name: Annotated[str | None, Query(alias='taskName')] = None,
    task_status: Annotated[int | None, Query(alias='taskStatus')] = None,
    task_type: Annotated[int | None, Query(alias='taskType')] = None,
    project_id: Annotated[str | None, Query(alias='projectId')] = None,
    page_num: Annotated[int, Query(alias='pageNum', ge=1)] = 1,
    page_size: Annotated[int, Query(alias='pageSize', ge=1, le=500)] = 15,
) -> Response:
    data = await AutoTestTaskService.page_list(db, page_num, page_size, task_name, task_status, task_type, project_id)
    return ResponseUtil.success(
        rows=data['rows'],
        dict_content={'total': data['total'], 'pageNum': data['pageNum'], 'pageSize': data['pageSize']},
    )


@autotest_controller.get(
    '/task/records',
    response_model=DataResponseModel[list[dict]],
    summary='查询任务执行记录',
    dependencies=[UserInterfaceAuthDependency('autotest:task:list')],
)
async def task_records(
    db: Annotated[AsyncSession, DBSessionDependency()],
    task_id: Annotated[str, Query(alias='taskId')],
) -> Response:
    return ResponseUtil.success(data=await AutoTestTaskService.records(db, task_id))


@autotest_controller.get(
    '/task/monitor/overview',
    response_model=DataResponseModel[dict],
    summary='查询任务监控概览',
    dependencies=[UserInterfaceAuthDependency('autotest:task:list')],
)
async def task_monitor_overview(
    db: Annotated[AsyncSession, DBSessionDependency()],
    record_id: Annotated[str | None, Query(alias='recordId')] = None,
    task_id: Annotated[str | None, Query(alias='taskId')] = None,
) -> Response:
    return ResponseUtil.success(data=await AutoTestTaskService.monitor_overview(db, record_id, task_id))


@autotest_controller.get(
    '/task/monitor/efficiency',
    response_model=DataResponseModel[list[dict]],
    summary='查询执行效率趋势',
    dependencies=[UserInterfaceAuthDependency('autotest:task:list')],
)
async def task_monitor_efficiency(
    db: Annotated[AsyncSession, DBSessionDependency()],
    record_id: Annotated[str, Query(alias='recordId')],
) -> Response:
    return ResponseUtil.success(data=await AutoTestTaskService.monitor_efficiency(db, record_id))


@autotest_controller.get(
    '/task/monitor/result-distribution',
    response_model=DataResponseModel[dict],
    summary='查询执行结果分布',
    dependencies=[UserInterfaceAuthDependency('autotest:task:list')],
)
async def task_monitor_result_distribution(
    db: Annotated[AsyncSession, DBSessionDependency()],
    record_id: Annotated[str, Query(alias='recordId')],
) -> Response:
    return ResponseUtil.success(data=await AutoTestTaskService.monitor_result_distribution(db, record_id))


@autotest_controller.get(
    '/task/monitor/agent-resources',
    response_model=DataResponseModel[dict],
    summary='查询执行机资源',
    dependencies=[UserInterfaceAuthDependency('autotest:task:list')],
)
async def task_monitor_agent_resources(
    db: Annotated[AsyncSession, DBSessionDependency()],
    record_id: Annotated[str | None, Query(alias='recordId')] = None,
    task_id: Annotated[str | None, Query(alias='taskId')] = None,
) -> Response:
    return ResponseUtil.success(data=await AutoTestTaskService.monitor_agent_resources(db, record_id, task_id))


@autotest_controller.get(
    '/task/monitor/set-distribution',
    response_model=DataResponseModel[list[dict]],
    summary='查询执行集分布',
    dependencies=[UserInterfaceAuthDependency('autotest:task:list')],
)
async def task_monitor_set_distribution(
    db: Annotated[AsyncSession, DBSessionDependency()],
    record_id: Annotated[str, Query(alias='recordId')],
) -> Response:
    return ResponseUtil.success(data=await AutoTestTaskService.monitor_set_distribution(db, record_id))


@autotest_controller.get(
    '/task/monitor/alarms',
    response_model=DataResponseModel[list[dict]],
    summary='查询任务告警',
    dependencies=[UserInterfaceAuthDependency('autotest:task:list')],
)
async def task_monitor_alarms(
    db: Annotated[AsyncSession, DBSessionDependency()],
    record_id: Annotated[str, Query(alias='recordId')],
) -> Response:
    return ResponseUtil.success(data=await AutoTestTaskService.monitor_alarms(db, record_id))


@autotest_controller.get(
    '/task/monitor/case-results',
    response_model=DataResponseModel[dict],
    summary='查询用例执行结果',
    dependencies=[UserInterfaceAuthDependency('autotest:task:list')],
)
async def task_monitor_case_results(
    db: Annotated[AsyncSession, DBSessionDependency()],
    record_id: Annotated[str, Query(alias='recordId')],
    result_status: Annotated[int | None, Query(alias='resultStatus')] = None,
    page_num: Annotated[int, Query(alias='pageNum', ge=1)] = 1,
    page_size: Annotated[int, Query(alias='pageSize', ge=1, le=500)] = 20,
) -> Response:
    data = await AutoTestTaskService.monitor_case_results(db, record_id, result_status, page_num, page_size)
    return ResponseUtil.success(
        rows=data['rows'],
        dict_content={'total': data['total'], 'pageNum': data['pageNum'], 'pageSize': data['pageSize']},
    )


@autotest_controller.get(
    '/task/monitor/logs',
    response_model=DataResponseModel[list[dict]],
    summary='查询任务动态日志',
    dependencies=[UserInterfaceAuthDependency('autotest:task:list')],
)
async def task_monitor_logs(
    db: Annotated[AsyncSession, DBSessionDependency()],
    record_id: Annotated[str, Query(alias='recordId')],
) -> Response:
    return ResponseUtil.success(data=await AutoTestTaskService.monitor_logs(db, record_id))


@autotest_controller.get(
    '/task/execution/detail',
    response_model=DataResponseModel[dict],
    summary='查询执行详情',
    dependencies=[UserInterfaceAuthDependency('autotest:task:list')],
)
async def task_execution_detail(
    db: Annotated[AsyncSession, DBSessionDependency()],
    record_id: Annotated[str, Query(alias='recordId')],
) -> Response:
    return ResponseUtil.success(data=await AutoTestTaskService.execution_detail(db, record_id))


@autotest_controller.get(
    '/task/execution/caseList',
    response_model=DataResponseModel[dict],
    summary='查询执行用例列表',
    dependencies=[UserInterfaceAuthDependency('autotest:task:list')],
)
async def task_execution_case_list(
    db: Annotated[AsyncSession, DBSessionDependency()],
    record_id: Annotated[str, Query(alias='recordId')],
    case_name: Annotated[str | None, Query(alias='caseName')] = None,
    set_id: Annotated[str | None, Query(alias='setId')] = None,
    result_status: Annotated[int | None, Query(alias='resultStatus')] = None,
    agent: Annotated[str | None, Query()] = None,
    page_num: Annotated[int, Query(alias='pageNum', ge=1)] = 1,
    page_size: Annotated[int, Query(alias='pageSize', ge=1, le=500)] = 15,
) -> Response:
    data = await AutoTestTaskService.execution_case_list(
        db, record_id, case_name, set_id, result_status, agent, page_num, page_size
    )
    return ResponseUtil.success(
        rows=data['rows'],
        dict_content={'total': data['total'], 'pageNum': data['pageNum'], 'pageSize': data['pageSize']},
    )


@autotest_controller.get(
    '/task/execution/caseSteps',
    response_model=DataResponseModel[dict],
    summary='查询用例步骤详情',
    dependencies=[UserInterfaceAuthDependency('autotest:task:list')],
)
async def task_execution_case_steps(
    db: Annotated[AsyncSession, DBSessionDependency()],
    record_id: Annotated[str, Query(alias='recordId')],
    case_id: Annotated[str | None, Query(alias='caseId')] = None,
) -> Response:
    return ResponseUtil.success(data=await AutoTestTaskService.execution_case_steps(db, record_id, case_id))


@autotest_controller.get(
    '/task/execution/stepLog',
    response_model=DataResponseModel[dict],
    summary='查询步骤日志',
    dependencies=[UserInterfaceAuthDependency('autotest:task:list')],
)
async def task_execution_step_log(
    db: Annotated[AsyncSession, DBSessionDependency()],
    step_id: Annotated[str, Query(alias='stepId')],
) -> Response:
    return ResponseUtil.success(data=await AutoTestTaskService.execution_step_log(db, step_id))


@autotest_controller.get(
    '/task/execution/config',
    response_model=DataResponseModel[dict],
    summary='查询执行配置',
    dependencies=[UserInterfaceAuthDependency('autotest:task:list')],
)
async def task_execution_config(
    db: Annotated[AsyncSession, DBSessionDependency()],
    record_id: Annotated[str, Query(alias='recordId')],
) -> Response:
    return ResponseUtil.success(data=await AutoTestTaskService.execution_config(db, record_id))


@autotest_controller.post(
    '/task/execution/rerun',
    response_model=DataResponseModel[dict],
    summary='重新执行任务',
    dependencies=[UserInterfaceAuthDependency('autotest:task:execute')],
)
async def task_execution_rerun(
    data: ExecutionRerunModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    return ResponseUtil.success(msg='已创建重新执行记录', data=await AutoTestTaskService.rerun_execution(db, data.record_id, user))


@autotest_controller.post(
    '/task/execution/status',
    response_model=ResponseBaseModel,
    summary='更新执行记录状态',
    dependencies=[UserInterfaceAuthDependency('autotest:task:edit')],
)
async def task_execution_status(
    data: ExecutionStatusModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await AutoTestTaskService.update_execution_status(db, data.record_id, data.task_status, user)
    return ResponseUtil.success(msg='状态已更新')


@autotest_controller.get(
    '/task/history/list',
    response_model=DataResponseModel[dict],
    summary='查询历史统计列表',
    dependencies=[UserInterfaceAuthDependency('autotest:task:list')],
)
async def task_history_list(
    db: Annotated[AsyncSession, DBSessionDependency()],
    env_id: Annotated[str | None, Query(alias='envId')] = None,
    start_time: Annotated[str | None, Query(alias='startTime')] = None,
    end_time: Annotated[str | None, Query(alias='endTime')] = None,
    page_num: Annotated[int, Query(alias='pageNum', ge=1)] = 1,
    page_size: Annotated[int, Query(alias='pageSize', ge=1, le=500)] = 15,
) -> Response:
    data = await AutoTestTaskService.history_list(db, env_id, start_time, end_time, page_num, page_size)
    return ResponseUtil.success(
        rows=data['rows'],
        dict_content={'total': data['total'], 'pageNum': data['pageNum'], 'pageSize': data['pageSize']},
    )


@autotest_controller.delete(
    '/task/history/delete',
    response_model=ResponseBaseModel,
    summary='删除历史执行记录',
    dependencies=[UserInterfaceAuthDependency('autotest:task:remove')],
)
async def task_history_delete(
    data: RecordIdsModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    count = await AutoTestTaskService.delete_history(db, data.record_ids, user)
    return ResponseUtil.success(msg=f'已删除 {count} 条执行记录')


@autotest_controller.post(
    '/task/reset',
    response_model=ResponseBaseModel,
    summary='批量重置任务状态',
    dependencies=[UserInterfaceAuthDependency('autotest:task:reset')],
)
async def task_reset(
    data: dict,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    ids = ','.join(data.get('ids') or []) if isinstance(data.get('ids'), list) else str(data.get('ids') or '')
    count = await AutoTestTaskService.reset_tasks(db, ids, user)
    return ResponseUtil.success(msg=f'已重置 {count} 个任务')


@autotest_controller.get(
    '/task/{task_id}',
    response_model=DataResponseModel[dict],
    summary='查询任务详情',
    dependencies=[UserInterfaceAuthDependency('autotest:task:list')],
)
async def task_detail(
    task_id: Annotated[str, Path(alias='task_id')],
    db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    return ResponseUtil.success(data=await AutoTestTaskService.detail(db, task_id))


@autotest_controller.post(
    '/task',
    response_model=DataResponseModel[dict],
    summary='新增任务',
    dependencies=[UserInterfaceAuthDependency('autotest:task:add')],
)
async def task_add(
    data: TaskModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    return ResponseUtil.success(msg='新增成功', data=await AutoTestTaskService.add(db, data, user))


@autotest_controller.put(
    '/task',
    response_model=DataResponseModel[dict],
    summary='编辑任务',
    dependencies=[UserInterfaceAuthDependency('autotest:task:edit')],
)
async def task_update(
    data: TaskModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    return ResponseUtil.success(msg='更新成功', data=await AutoTestTaskService.update_task(db, data, user))


@autotest_controller.delete(
    '/task/{ids}',
    response_model=ResponseBaseModel,
    summary='删除任务',
    dependencies=[UserInterfaceAuthDependency('autotest:task:remove')],
)
async def task_delete(
    ids: Annotated[str, Path()],
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await AutoTestTaskService.delete_tasks(db, ids, user)
    return ResponseUtil.success(msg='删除成功')


@autotest_controller.post(
    '/task/{task_id}/copy',
    response_model=DataResponseModel[dict],
    summary='复制任务',
    dependencies=[UserInterfaceAuthDependency('autotest:task:add')],
)
async def task_copy(
    task_id: Annotated[str, Path(alias='task_id')],
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    return ResponseUtil.success(msg='复制成功', data=await AutoTestTaskService.copy_task(db, task_id, user))


@autotest_controller.post(
    '/task/{task_id}/execute',
    response_model=DataResponseModel[dict],
    summary='执行任务',
    dependencies=[UserInterfaceAuthDependency('autotest:task:execute')],
)
async def task_execute(
    task_id: Annotated[str, Path(alias='task_id')],
    data: TaskExecuteModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    return ResponseUtil.success(msg='任务已开始执行', data=await AutoTestTaskService.execute(db, task_id, data, user))


@autotest_controller.post(
    '/task/{task_id}/status',
    response_model=ResponseBaseModel,
    summary='更新任务状态',
    dependencies=[UserInterfaceAuthDependency('autotest:task:edit')],
)
async def task_status(
    task_id: Annotated[str, Path(alias='task_id')],
    data: TaskStatusModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await AutoTestTaskService.update_status(db, task_id, data.task_status, user)
    return ResponseUtil.success(msg='状态已更新')


@autotest_controller.get(
    '/case/tree',
    response_model=DataResponseModel[list[dict]],
    summary='查询用例目录树',
    dependencies=[UserInterfaceAuthDependency('autotest:case:list')],
)
async def case_tree(
    db: Annotated[AsyncSession, DBSessionDependency()],
    project_id: Annotated[str | None, Query(alias='projectId')] = None,
    name: Annotated[str | None, Query()] = None,
) -> Response:
    return ResponseUtil.success(data=await AutoTestCaseService.case_tree(db, project_id, name))


@autotest_controller.post(
    '/case/tree',
    response_model=DataResponseModel[dict],
    summary='新增用例目录',
    dependencies=[UserInterfaceAuthDependency('autotest:case:add')],
)
async def case_tree_add(
    data: CaseTreeModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    return ResponseUtil.success(msg='新增成功', data=await AutoTestCaseService.add_tree(db, data, user))


@autotest_controller.put(
    '/case/tree',
    response_model=DataResponseModel[dict],
    summary='重命名用例目录',
    dependencies=[UserInterfaceAuthDependency('autotest:case:edit')],
)
async def case_tree_update(
    data: CaseTreeModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    return ResponseUtil.success(msg='更新成功', data=await AutoTestCaseService.update_tree(db, data, user))


@autotest_controller.delete(
    '/case/tree/{node_id}',
    response_model=ResponseBaseModel,
    summary='删除用例目录',
    dependencies=[UserInterfaceAuthDependency('autotest:case:remove')],
)
async def case_tree_delete(
    node_id: Annotated[str, Path(alias='node_id')],
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await AutoTestCaseService.delete_tree(db, node_id, user)
    return ResponseUtil.success(msg='删除成功')


@autotest_controller.get(
    '/case/list',
    response_model=DataResponseModel[dict],
    summary='查询用例列表',
    dependencies=[UserInterfaceAuthDependency('autotest:case:list')],
)
async def case_list(
    db: Annotated[AsyncSession, DBSessionDependency()],
    tree_node_id: Annotated[str | None, Query(alias='treeNodeId')] = None,
    name: Annotated[str | None, Query()] = None,
    tc_type: Annotated[int | None, Query(alias='tcType')] = None,
    project_id: Annotated[str | None, Query(alias='projectId')] = None,
    page_num: Annotated[int, Query(alias='pageNum', ge=1)] = 1,
    page_size: Annotated[int, Query(alias='pageSize', ge=1, le=500)] = 15,
) -> Response:
    data = await AutoTestCaseService.case_list(db, page_num, page_size, tree_node_id, name, tc_type, project_id)
    return ResponseUtil.success(
        rows=data['rows'],
        dict_content={'total': data['total'], 'pageNum': data['pageNum'], 'pageSize': data['pageSize']},
    )


@autotest_controller.get(
    '/case/run-history',
    response_model=DataResponseModel[dict],
    summary='查询用例执行历史',
    dependencies=[UserInterfaceAuthDependency('autotest:case:list')],
)
async def case_run_history(
    db: Annotated[AsyncSession, DBSessionDependency()],
    page_num: Annotated[int, Query(alias='pageNum', ge=1)] = 1,
    page_size: Annotated[int, Query(alias='pageSize', ge=1, le=500)] = 15,
) -> Response:
    data = await AutoTestCaseService.run_history(db, page_num, page_size)
    return ResponseUtil.success(
        rows=data['rows'],
        dict_content={'total': data['total'], 'pageNum': data['pageNum'], 'pageSize': data['pageSize']},
    )


@autotest_controller.post(
    '/case/tags',
    response_model=ResponseBaseModel,
    summary='批量设置用例标签',
    dependencies=[UserInterfaceAuthDependency('autotest:case:tag')],
)
async def case_set_tags(
    data: CaseTagModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    count = await AutoTestCaseService.set_case_tags(db, data, user)
    return ResponseUtil.success(msg=f'已更新 {count} 个用例标签')


@autotest_controller.post(
    '/case/run',
    response_model=DataResponseModel[dict],
    summary='立即执行用例或执行集',
    dependencies=[UserInterfaceAuthDependency('autotest:case:execute')],
)
async def case_run(
    data: RunModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    return ResponseUtil.success(msg='执行任务已创建', data=await AutoTestCaseService.run(db, data, user))


@autotest_controller.get(
    '/case/{tc_sid}',
    response_model=DataResponseModel[dict],
    summary='查询用例详情',
    dependencies=[UserInterfaceAuthDependency('autotest:case:list')],
)
async def case_detail(
    tc_sid: Annotated[str, Path(alias='tc_sid')],
    db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    return ResponseUtil.success(data=await AutoTestCaseService.case_detail(db, tc_sid))


@autotest_controller.post(
    '/case',
    response_model=DataResponseModel[dict],
    summary='新增用例',
    dependencies=[UserInterfaceAuthDependency('autotest:case:add')],
)
async def case_add(
    data: CaseModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    return ResponseUtil.success(msg='新增成功', data=await AutoTestCaseService.add_case(db, data, user))


@autotest_controller.put(
    '/case',
    response_model=DataResponseModel[dict],
    summary='编辑用例',
    dependencies=[UserInterfaceAuthDependency('autotest:case:edit')],
)
async def case_update(
    data: CaseModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    return ResponseUtil.success(msg='更新成功', data=await AutoTestCaseService.update_case(db, data, user))


@autotest_controller.delete(
    '/case/{ids}',
    response_model=ResponseBaseModel,
    summary='删除用例',
    dependencies=[UserInterfaceAuthDependency('autotest:case:remove')],
)
async def case_delete(
    ids: Annotated[str, Path()],
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await AutoTestCaseService.delete_cases(db, ids, user)
    return ResponseUtil.success(msg='删除成功')


@autotest_controller.post(
    '/case/{tc_sid}/copy',
    response_model=DataResponseModel[dict],
    summary='复制用例',
    dependencies=[UserInterfaceAuthDependency('autotest:case:copy')],
)
async def case_copy(
    tc_sid: Annotated[str, Path(alias='tc_sid')],
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    return ResponseUtil.success(msg='复制成功', data=await AutoTestCaseService.copy_case(db, tc_sid, user))


@autotest_controller.get(
    '/testset/list',
    response_model=DataResponseModel[dict],
    summary='查询执行集列表',
    dependencies=[UserInterfaceAuthDependency('autotest:case:list')],
)
async def testset_list(
    db: Annotated[AsyncSession, DBSessionDependency()],
    name: Annotated[str | None, Query()] = None,
    project_id: Annotated[str | None, Query(alias='projectId')] = None,
    page_num: Annotated[int, Query(alias='pageNum', ge=1)] = 1,
    page_size: Annotated[int, Query(alias='pageSize', ge=1, le=500)] = 15,
) -> Response:
    data = await AutoTestCaseService.testset_list(db, page_num, page_size, name, project_id)
    return ResponseUtil.success(
        rows=data['rows'],
        dict_content={'total': data['total'], 'pageNum': data['pageNum'], 'pageSize': data['pageSize']},
    )


@autotest_controller.get(
    '/testset/{set_id}',
    response_model=DataResponseModel[dict],
    summary='查询执行集详情',
    dependencies=[UserInterfaceAuthDependency('autotest:case:list')],
)
async def testset_detail(
    set_id: Annotated[str, Path(alias='set_id')],
    db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    return ResponseUtil.success(data=await AutoTestCaseService.testset_detail(db, set_id))


@autotest_controller.post(
    '/testset',
    response_model=DataResponseModel[dict],
    summary='新增执行集',
    dependencies=[UserInterfaceAuthDependency('autotest:case:add')],
)
async def testset_add(
    data: TestSetModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    return ResponseUtil.success(msg='新增成功', data=await AutoTestCaseService.save_testset(db, data, user, True))


@autotest_controller.put(
    '/testset',
    response_model=DataResponseModel[dict],
    summary='编辑执行集',
    dependencies=[UserInterfaceAuthDependency('autotest:case:edit')],
)
async def testset_update(
    data: TestSetModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    return ResponseUtil.success(msg='更新成功', data=await AutoTestCaseService.save_testset(db, data, user, False))


@autotest_controller.delete(
    '/testset/{ids}',
    response_model=ResponseBaseModel,
    summary='删除执行集',
    dependencies=[UserInterfaceAuthDependency('autotest:case:remove')],
)
async def testset_delete(
    ids: Annotated[str, Path()],
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await AutoTestCaseService.delete_testsets(db, ids, user)
    return ResponseUtil.success(msg='删除成功')


@autotest_controller.get(
    '/project/devProjects',
    response_model=DataResponseModel[list[dict]],
    summary='搜索关联研发项目',
    dependencies=[UserInterfaceAuthDependency('autotest:project:list')],
)
async def project_dev_list(keyword: Annotated[str | None, Query(max_length=100)] = None) -> Response:
    return ResponseUtil.success(data=await AutoTestProjectService.dev_projects(keyword))


@autotest_controller.get(
    '/project/users',
    response_model=DataResponseModel[list[dict]],
    summary='查询项目经理候选用户',
    dependencies=[UserInterfaceAuthDependency('autotest:project:list')],
)
async def project_users(db: Annotated[AsyncSession, DBSessionDependency()]) -> Response:
    return ResponseUtil.success(data=await AutoTestProjectService.users(db))


@autotest_controller.get(
    '/project/list',
    response_model=DataResponseModel[dict],
    summary='查询项目列表',
    dependencies=[UserInterfaceAuthDependency('autotest:project:list')],
)
async def project_list(
    db: Annotated[AsyncSession, DBSessionDependency()],
    keyword: Annotated[str | None, Query()] = None,
    status: Annotated[str | None, Query()] = None,
    project_type: Annotated[str | None, Query(alias='type')] = None,
    page_num: Annotated[int, Query(alias='pageNum', ge=1)] = 1,
    page_size: Annotated[int, Query(alias='pageSize', ge=1, le=500)] = 15,
) -> Response:
    data = await AutoTestProjectService.page_list(db, page_num, page_size, keyword, status, project_type)
    return ResponseUtil.success(
        rows=data['rows'],
        dict_content={'total': data['total'], 'pageNum': data['pageNum'], 'pageSize': data['pageSize']},
    )


@autotest_controller.get(
    '/project/{p_sid}',
    response_model=DataResponseModel[dict],
    summary='查询项目详情',
    dependencies=[UserInterfaceAuthDependency('autotest:project:list')],
)
async def project_detail(
    p_sid: Annotated[str, Path(alias='p_sid')],
    db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    return ResponseUtil.success(data=await AutoTestProjectService.detail(db, p_sid))


@autotest_controller.post(
    '/project',
    response_model=DataResponseModel[dict],
    summary='新增项目',
    dependencies=[UserInterfaceAuthDependency('autotest:project:add')],
)
async def project_add(
    data: ProjectModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    return ResponseUtil.success(msg='新增成功', data=await AutoTestProjectService.add(db, data, user))


@autotest_controller.put(
    '/project',
    response_model=DataResponseModel[dict],
    summary='编辑项目',
    dependencies=[UserInterfaceAuthDependency('autotest:project:edit')],
)
async def project_update(
    data: ProjectModel,
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    return ResponseUtil.success(msg='更新成功', data=await AutoTestProjectService.update_project(db, data, user))


@autotest_controller.delete(
    '/project/{ids}',
    response_model=ResponseBaseModel,
    summary='删除项目',
    dependencies=[UserInterfaceAuthDependency('autotest:project:remove')],
)
async def project_delete(
    ids: Annotated[str, Path()],
    db: Annotated[AsyncSession, DBSessionDependency()],
    user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await AutoTestProjectService.delete_projects(db, ids, user)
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
