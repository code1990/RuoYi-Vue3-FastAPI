from datetime import datetime
from uuid import uuid4

from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_autotest.entity.do.autotest_function_do import (
    CustomFunction,
    CustomFunctionInputPara,
    CustomFunctionTag,
    CustomFunctionTree,
)
from module_autotest.entity.vo.autotest_function_vo import AiGenerateModel, FunctionModel

FUNCTION_COLUMNS = (
    'cus_name',
    'cus_name_zh',
    'cus_node',
    'cus_type',
    'cus_desc',
    'cus_is_step',
    'cus_language_type',
    'cus_code_block',
    'cus_stage',
    'cus_is_sync',
    'atf_func_id',
    'is_step_function',
    'func_type',
    'system_name',
)

PARAM_COLUMNS = (
    'cus_para_name',
    'cus_para_type',
    'cus_para_sort',
    'cus_para_io_type',
    'cus_para_desc',
    'cus_para_name_zh',
    'cus_para_length',
    'cus_para_enum',
    'cus_para_default_value',
    'cus_para_required',
    'cus_control_type',
    'old_cus_para_id',
)

PARAM_ALIASES = {
    'cus_para_default_value': 'cus_para_default_value',
    'old_cus_para_id': 'OLD_CUS_PARA_ID',
}

FUNC_TYPE_CUS_TYPE = {
    'normal': 1,
    'common': 1,
    'business': 2,
    'step': 3,
    'tool': 4,
}


class AutoTestFunctionService:
    @staticmethod
    def _user_name(user: CurrentUserModel | None) -> str:
        return user.user.user_name if user and getattr(user, 'user', None) else 'admin'

    @staticmethod
    async def _tree_map(db: AsyncSession, project_id: str | None = None) -> dict[str, CustomFunctionTree]:
        stmt = select(CustomFunctionTree)
        if project_id:
            stmt = stmt.where(CustomFunctionTree.project_id == project_id)
        rows = (await db.scalars(stmt)).all()
        return {row.id: row for row in rows}

    @staticmethod
    def _node_path(node_id: str | None, nodes: dict[str, CustomFunctionTree]) -> str:
        names: list[str] = []
        current = nodes.get(node_id or '')
        visited: set[str] = set()
        while current and current.id not in visited:
            visited.add(current.id)
            names.append(current.name or current.id)
            current = nodes.get(current.parent_id or '')
        return ' / '.join(reversed(names)) if names else ''

    @staticmethod
    async def _tags_map(db: AsyncSession, function_ids: list[str]) -> dict[str, list[str]]:
        if not function_ids:
            return {}
        rows = (await db.scalars(
            select(CustomFunctionTag)
            .where(CustomFunctionTag.function_id.in_(function_ids))
            .order_by(CustomFunctionTag.tag_name)
        )).all()
        result: dict[str, list[str]] = {}
        for row in rows:
            result.setdefault(row.function_id, []).append(row.tag_name)
        return result

    @staticmethod
    def _to_function_dict(
        row: CustomFunction,
        nodes: dict[str, CustomFunctionTree],
        tags: list[str] | None = None,
    ) -> dict:
        node = nodes.get(row.cus_node or '')
        return {
            'id': row.id,
            'cusName': row.cus_name,
            'cusNameZh': row.cus_name_zh,
            'cusNode': row.cus_node,
            'cusType': row.cus_type,
            'cusDesc': row.cus_desc,
            'cusIsStep': row.cus_is_step,
            'cusLanguageType': row.cus_language_type,
            'createTime': row.create_time,
            'updateTime': row.update_time,
            'createBy': row.create_by,
            'updateBy': row.update_by,
            'cusCodeBlock': row.cus_code_block,
            'cusStage': row.cus_stage,
            'cusIsSync': row.cus_is_sync,
            'cusProjectId': row.cus_project_id,
            'isDelete': row.is_delete,
            'atfFuncId': row.atf_func_id,
            'isStepFunction': row.is_step_function,
            'funcType': row.func_type,
            'oldFuncId': row.old_func_id,
            'systemName': row.system_name,
            'funcPath': AutoTestFunctionService._node_path(row.cus_node, nodes),
            'pkname': node.pkname if node else None,
            'tags': tags or [],
        }

    @staticmethod
    def _to_param_dict(row: CustomFunctionInputPara) -> dict:
        return {
            'cusInParaSid': row.cus_in_para_sid,
            'cusFunSid': row.cus_fun_sid,
            'cusParaName': row.cus_para_name,
            'cusParaType': row.cus_para_type,
            'cusParaSort': row.cus_para_sort,
            'cusParaIoType': row.cus_para_io_type,
            'cusParaDesc': row.cus_para_desc,
            'cusParaNameZh': row.cus_para_name_zh,
            'cusParaLength': row.cus_para_length,
            'cusParaEnum': row.cus_para_enum,
            'cusParaDefaultValue': row.cus_para_default_value,
            'cusParaRequired': row.cus_para_required,
            'cusControlType': row.cus_control_type,
            'oldCusParaId': row.old_cus_para_id,
        }

    @classmethod
    async def tree(cls, db: AsyncSession, project_id: str | None = None) -> list[dict]:
        stmt = select(CustomFunctionTree)
        if project_id:
            stmt = stmt.where(CustomFunctionTree.project_id == project_id)
        node_rows = (await db.scalars(stmt)).all()
        if not node_rows:
            return []
        count_rows = (await db.execute(
            select(CustomFunction.cus_node, func.count())
            .where(CustomFunction.is_delete == 0)
            .group_by(CustomFunction.cus_node)
        )).all()
        direct_counts = dict(count_rows)
        node_map: dict[str, dict] = {}
        for row in node_rows:
            node_map[row.id] = {
                'id': row.id,
                'parentId': row.parent_id,
                'name': row.name,
                'projectId': row.project_id,
                'pkname': row.pkname,
                'atsync': row.atsync,
                'count': direct_counts.get(row.id, 0),
                'directCount': direct_counts.get(row.id, 0),
                'children': [],
            }
        roots: list[dict] = []
        for node in node_rows:
            item = node_map[node.id]
            parent = node_map.get(node.parent_id or '')
            if parent and node.parent_id != node.id:
                parent['children'].append(item)
            else:
                roots.append(item)

        def rollup(node: dict) -> int:
            total = node['directCount']
            for child in node['children']:
                total += rollup(child)
            node['count'] = total
            return total

        for root in roots:
            rollup(root)
        return roots

    @classmethod
    async def page_list(
        cls,
        db: AsyncSession,
        page_num: int,
        page_size: int,
        cus_name: str | None = None,
        cus_type: int | None = None,
        cus_node: str | None = None,
        cus_project_id: str | None = None,
    ) -> dict:
        nodes = await cls._tree_map(db)
        stmt = select(CustomFunction).where(CustomFunction.is_delete == 0)
        if cus_project_id:
            stmt = stmt.where(CustomFunction.cus_project_id == cus_project_id)
        if cus_name:
            keyword = f'%{cus_name}%'
            stmt = stmt.where(or_(CustomFunction.cus_name.like(keyword), CustomFunction.cus_name_zh.like(keyword)))
        if cus_type is not None:
            stmt = stmt.where(CustomFunction.cus_type == cus_type)
        if cus_node:
            node_ids = {cus_node}
            changed = True
            all_nodes = (await db.scalars(select(CustomFunctionTree))).all()
            while changed:
                changed = False
                for node in all_nodes:
                    if node.parent_id in node_ids and node.id not in node_ids:
                        node_ids.add(node.id)
                        changed = True
            stmt = stmt.where(CustomFunction.cus_node.in_(node_ids))

        total = (await db.scalar(select(func.count()).select_from(stmt.subquery()))) or 0
        rows = (await db.scalars(
            stmt.order_by(CustomFunction.update_time.desc(), CustomFunction.id.desc())
            .offset((page_num - 1) * page_size)
            .limit(page_size)
        )).all()
        tags = await cls._tags_map(db, [row.id for row in rows])
        return {
            'rows': [cls._to_function_dict(row, nodes, tags.get(row.id, [])) for row in rows],
            'total': total,
            'pageNum': page_num,
            'pageSize': page_size,
        }

    @classmethod
    async def detail(cls, db: AsyncSession, function_id: str) -> dict:
        row = await db.get(CustomFunction, function_id)
        if not row or row.is_delete == 1:
            raise ServiceException(message='函数不存在')
        nodes = await cls._tree_map(db)
        tags = await cls._tags_map(db, [row.id])
        params = (await db.scalars(
            select(CustomFunctionInputPara)
            .where(CustomFunctionInputPara.cus_fun_sid == function_id)
            .order_by(CustomFunctionInputPara.cus_para_io_type, CustomFunctionInputPara.cus_para_sort, CustomFunctionInputPara.cus_in_para_sid)
        )).all()
        result = cls._to_function_dict(row, nodes, tags.get(row.id, []))
        result['params'] = [cls._to_param_dict(param) for param in params]
        return result

    @staticmethod
    async def _replace_params(db: AsyncSession, function_id: str, params: list) -> None:
        await db.execute(delete(CustomFunctionInputPara).where(CustomFunctionInputPara.cus_fun_sid == function_id))
        for index, param in enumerate(params or []):
            data = param.model_dump() if hasattr(param, 'model_dump') else dict(param)
            db.add(
                CustomFunctionInputPara(
                    cus_in_para_sid=data.get('cus_in_para_sid') or uuid4().hex,
                    cus_fun_sid=function_id,
                    cus_para_name=data.get('cus_para_name'),
                    cus_para_type=data.get('cus_para_type'),
                    cus_para_sort=data.get('cus_para_sort') if data.get('cus_para_sort') is not None else index + 1,
                    cus_para_io_type=(data.get('cus_para_io_type') or 'in').lower(),
                    cus_para_desc=data.get('cus_para_desc'),
                    cus_para_name_zh=data.get('cus_para_name_zh'),
                    cus_para_length=data.get('cus_para_length'),
                    cus_para_enum=data.get('cus_para_enum'),
                    cus_para_default_value=data.get('cus_para_default_value'),
                    cus_para_required=data.get('cus_para_required'),
                    cus_control_type=data.get('cus_control_type'),
                    old_cus_para_id=data.get('old_cus_para_id'),
                )
            )

    @staticmethod
    async def _replace_tags(db: AsyncSession, function_ids: list[str], tags: list[str], user_name: str) -> None:
        if not function_ids:
            return
        await db.execute(delete(CustomFunctionTag).where(CustomFunctionTag.function_id.in_(function_ids)))
        normalized: list[str] = []
        for tag in tags or []:
            name = (tag or '').strip()
            if name and name not in normalized:
                normalized.append(name[:100])
        now = datetime.now()
        for function_id in function_ids:
            for tag_name in normalized:
                db.add(CustomFunctionTag(id=uuid4().hex, function_id=function_id, tag_name=tag_name, create_time=now, create_by=user_name))

    @staticmethod
    async def _validate_function(db: AsyncSession, data: FunctionModel, function_id: str | None = None) -> CustomFunctionTree:
        cus_name = (data.cus_name or '').strip()
        if not cus_name:
            raise ServiceException(message='函数名称不能为空')
        if not (data.cus_name_zh or '').strip():
            raise ServiceException(message='函数中文名称不能为空')
        if not data.cus_node:
            raise ServiceException(message='请选择函数目录')
        if not (data.system_name or '').strip():
            raise ServiceException(message='系统名称不能为空')
        if not data.func_type:
            raise ServiceException(message='请选择功能类型')
        if data.cus_language_type is None:
            raise ServiceException(message='请选择语言')
        node = await db.get(CustomFunctionTree, data.cus_node)
        if not node:
            raise ServiceException(message='函数目录不存在')
        stmt = select(func.count()).select_from(CustomFunction).where(
            CustomFunction.is_delete == 0,
            CustomFunction.cus_name == cus_name,
            CustomFunction.cus_node == data.cus_node,
        )
        if function_id:
            stmt = stmt.where(CustomFunction.id != function_id)
        if (await db.scalar(stmt) or 0) > 0:
            raise ServiceException(message='同一目录下存在同名函数')
        return node

    @staticmethod
    def _normalize_payload(raw: dict) -> dict:
        if raw.get('func_type') == 'common':
            raw['func_type'] = 'normal'
        if raw.get('func_type') in FUNC_TYPE_CUS_TYPE:
            raw['cus_type'] = FUNC_TYPE_CUS_TYPE[raw['func_type']]
        if raw.get('is_step_function') is not None:
            step = 1 if int(raw['is_step_function']) else 0
            raw['is_step_function'] = step
            raw['cus_is_step'] = str(step)
        return raw

    @classmethod
    async def add(cls, db: AsyncSession, data: FunctionModel, user: CurrentUserModel | None) -> dict:
        node = await cls._validate_function(db, data)
        user_name = cls._user_name(user)
        now = datetime.now()
        raw = cls._normalize_payload(data.model_dump(exclude_unset=True))
        function_id = raw.get('id') or uuid4().hex
        record = CustomFunction(
            id=function_id,
            cus_project_id=node.project_id,
            create_by=user_name,
            create_time=now,
            update_by=user_name,
            update_time=now,
            cus_is_sync=0,
            is_delete=0,
        )
        for column in FUNCTION_COLUMNS:
            if column in raw:
                value = raw.get(column)
                if column == 'cus_name' and value is not None:
                    value = value.strip()
                setattr(record, column, value)
        if record.is_step_function is None:
            record.is_step_function = 0
        db.add(record)
        await cls._replace_params(db, function_id, data.params or [])
        if data.tags is not None:
            await cls._replace_tags(db, [function_id], data.tags, user_name)
        try:
            await db.commit()
        except Exception:
            await db.rollback()
            raise
        return {'id': function_id}

    @classmethod
    async def update_function(cls, db: AsyncSession, data: FunctionModel, user: CurrentUserModel | None) -> dict:
        if not data.id:
            raise ServiceException(message='函数ID不能为空')
        record = await db.get(CustomFunction, data.id)
        if not record or record.is_delete == 1:
            raise ServiceException(message='函数不存在')
        node = await cls._validate_function(db, data, data.id)
        user_name = cls._user_name(user)
        raw = cls._normalize_payload(data.model_dump(exclude_unset=True))
        for column in FUNCTION_COLUMNS:
            if column in raw:
                value = raw.get(column)
                if column == 'cus_name' and value is not None:
                    value = value.strip()
                setattr(record, column, value)
        record.cus_project_id = node.project_id
        record.update_by = user_name
        record.update_time = datetime.now()
        if data.params is not None:
            await cls._replace_params(db, record.id, data.params)
        if data.tags is not None:
            await cls._replace_tags(db, [record.id], data.tags, user_name)
        function_id = record.id
        try:
            await db.commit()
        except Exception:
            await db.rollback()
            raise
        return {'id': function_id}

    @classmethod
    async def delete_functions(cls, db: AsyncSession, ids: str, user: CurrentUserModel | None) -> int:
        function_ids = [item.strip() for item in ids.split(',') if item.strip()]
        if not function_ids:
            return 0
        await db.execute(
            update(CustomFunction)
            .where(CustomFunction.id.in_(function_ids))
            .values(is_delete=1, update_by=cls._user_name(user), update_time=datetime.now())
        )
        await db.commit()
        return len(function_ids)

    @classmethod
    async def copy_function(cls, db: AsyncSession, function_id: str, user: CurrentUserModel | None) -> dict:
        source = await db.get(CustomFunction, function_id)
        if not source or source.is_delete == 1:
            raise ServiceException(message='函数不存在')
        user_name = cls._user_name(user)
        now = datetime.now()
        new_id = uuid4().hex
        base_name = f'{source.cus_name}_copy' if source.cus_name else 'copy'
        new_name = base_name[:200]
        suffix = 1
        while (await db.scalar(
            select(func.count()).select_from(CustomFunction).where(
                CustomFunction.is_delete == 0,
                CustomFunction.cus_node == source.cus_node,
                CustomFunction.cus_name == new_name,
            )
        ) or 0) > 0:
            suffix += 1
            new_name = f'{base_name}_{suffix}'[:200]
        record = CustomFunction(
            id=new_id,
            cus_name=new_name,
            cus_name_zh=source.cus_name_zh,
            cus_node=source.cus_node,
            cus_type=source.cus_type,
            cus_desc=source.cus_desc,
            cus_is_step=source.cus_is_step,
            cus_language_type=source.cus_language_type,
            create_by=user_name,
            create_time=now,
            update_by=user_name,
            update_time=now,
            cus_code_block=source.cus_code_block,
            cus_stage=source.cus_stage,
            cus_is_sync=0,
            cus_project_id=source.cus_project_id,
            is_delete=0,
            atf_func_id=None,
            is_step_function=source.is_step_function,
            func_type=source.func_type,
            old_func_id=None,
            system_name=source.system_name,
        )
        db.add(record)
        params = (await db.scalars(
            select(CustomFunctionInputPara).where(CustomFunctionInputPara.cus_fun_sid == function_id)
        )).all()
        for param in params:
            db.add(CustomFunctionInputPara(
                cus_in_para_sid=uuid4().hex,
                cus_fun_sid=new_id,
                cus_para_name=param.cus_para_name,
                cus_para_type=param.cus_para_type,
                cus_para_sort=param.cus_para_sort,
                cus_para_io_type=param.cus_para_io_type,
                cus_para_desc=param.cus_para_desc,
                cus_para_name_zh=param.cus_para_name_zh,
                cus_para_length=param.cus_para_length,
                cus_para_enum=param.cus_para_enum,
                cus_para_default_value=param.cus_para_default_value,
                cus_para_required=param.cus_para_required,
                cus_control_type=param.cus_control_type,
                old_cus_para_id=None,
            ))
        tags = await cls._tags_map(db, [function_id])
        await cls._replace_tags(db, [new_id], tags.get(function_id, []), user_name)
        try:
            await db.commit()
        except Exception:
            await db.rollback()
            raise
        return {'id': new_id, 'cusName': new_name}

    @classmethod
    async def set_tags(cls, db: AsyncSession, ids: list[str], tags: list[str], user: CurrentUserModel | None) -> int:
        function_ids = [item for item in ids if item]
        if not function_ids:
            raise ServiceException(message='请选择函数')
        existing = (await db.scalars(select(CustomFunction.id).where(CustomFunction.id.in_(function_ids)))).all()
        if not existing:
            raise ServiceException(message='函数不存在')
        await cls._replace_tags(db, list(existing), tags, cls._user_name(user))
        await db.commit()
        return len(existing)

    @staticmethod
    def debug_placeholder(data: FunctionModel) -> dict:
        inputs = []
        for param in data.params or []:
            io_type = (param.cus_para_io_type or 'in').lower()
            if io_type == 'in':
                inputs.append(
                    {
                        'name': param.cus_para_name,
                        'type': param.cus_para_type,
                        'value': param.cus_para_default_value,
                    }
                )
        return {
            'placeholder': True,
            'message': '调试接口已占位，未实际执行函数代码',
            'functionId': data.id,
            'functionName': data.cus_name,
            'inputParams': inputs,
            'output': None,
        }

    @staticmethod
    def ai_generate_placeholder(data: AiGenerateModel) -> dict:
        language_type = data.language_type or 1
        comment = '#' if language_type == 1 else '//'
        name = data.cus_name or 'generated_function'
        desc = data.cus_desc or '待补充函数描述'
        code = (
            f'{comment} AI生成占位结果：{name}\n'
            f'{comment} 描述：{desc}\n'
            f'{comment} TODO: 接入模型服务后替换为真实生成代码\n\n'
            f'def {name}(*args, **kwargs):\n'
            f'    """{desc}"""\n'
            f'    raise NotImplementedError("AI生成能力待接入")\n'
        )
        return {
            'placeholder': True,
            'message': 'AI生成接口已占位，暂未接入模型服务',
            'codeBlock': code,
            'params': [],
        }

    @staticmethod
    def smoke_generate_placeholder() -> dict:
        return {
            'placeholder': True,
            'message': '生成冒烟测试任务已创建（占位），待任务调度接入后执行',
        }
