# ruff: noqa: PLR2004, PLW2901
from datetime import datetime
from uuid import uuid4

from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_autotest.entity.do.autotest_case_do import (
    TestCase,
    TestCaseInSet,
    TestCaseStepInfo,
    TestCaseStepPara,
    TestCaseTree,
    TestRunApply,
    TestSet,
)
from module_autotest.entity.vo.autotest_case_vo import CaseModel, CaseTagModel, CaseTreeModel, RunModel, TestSetModel


class AutoTestCaseService:
    @staticmethod
    def _user_name(user: CurrentUserModel | None) -> str:
        return user.user.user_name if user and getattr(user, 'user', None) else 'admin'

    @staticmethod
    async def _tree_map(db: AsyncSession, project_id: str | None = None) -> dict[str, TestCaseTree]:
        stmt = select(TestCaseTree)
        if project_id:
            stmt = stmt.where(TestCaseTree.project_id == project_id)
        return {row.id: row for row in (await db.scalars(stmt)).all()}

    @staticmethod
    def _node_path(node_id: str | None, nodes: dict[str, TestCaseTree]) -> tuple[str, str]:
        ids: list[str] = []
        names: list[str] = []
        current = nodes.get(node_id or '')
        visited: set[str] = set()
        while current and current.id not in visited:
            visited.add(current.id)
            ids.append(current.id)
            names.append(current.name or current.id)
            current = nodes.get(current.parent_id or '')
        ids.reverse()
        names.reverse()
        return '/'.join(ids), ' / '.join(names)

    @staticmethod
    def _tags(value: str | None) -> list[str]:
        return [item.strip() for item in (value or '').split(',') if item.strip()]

    @classmethod
    async def case_tree(cls, db: AsyncSession, project_id: str | None = None, name: str | None = None) -> list[dict]:
        stmt = select(TestCaseTree)
        if project_id:
            stmt = stmt.where(TestCaseTree.project_id == project_id)
        node_rows = (await db.scalars(stmt)).all()
        if not node_rows:
            return []
        count_rows = (await db.execute(
            select(TestCase.tc_tree_node, func.count())
            .where(TestCase.is_delete == 0)
            .group_by(TestCase.tc_tree_node)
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
                'atfsync': row.atfsync,
                'count': direct_counts.get(row.id, 0),
                'directCount': direct_counts.get(row.id, 0),
                'children': [],
            }
        roots = []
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
        if name:
            keyword = name.lower()

            def filter_nodes(nodes: list[dict]) -> list[dict]:
                result = []
                for node in nodes:
                    children = filter_nodes(node.get('children') or [])
                    if keyword in (node.get('name') or '').lower() or children:
                        result.append({**node, 'children': children})
                return result

            return filter_nodes(roots)
        return roots

    @classmethod
    async def add_tree(cls, db: AsyncSession, data: CaseTreeModel, user: CurrentUserModel | None) -> dict:
        name = (data.name or '').strip()
        if not name:
            raise ServiceException(message='目录名称不能为空')
        project_id = data.project_id
        if data.parent_id:
            parent = await db.get(TestCaseTree, data.parent_id)
            if not parent:
                raise ServiceException(message='父目录不存在')
            project_id = project_id or parent.project_id
        project_id = project_id or '517'
        duplicate = await db.scalar(
            select(func.count()).select_from(TestCaseTree).where(
                TestCaseTree.name == name,
                TestCaseTree.project_id == project_id,
                TestCaseTree.parent_id == data.parent_id if data.parent_id else TestCaseTree.parent_id.is_(None),
            )
        )
        if duplicate:
            raise ServiceException(message='同一层级下存在同名目录')
        user_name = cls._user_name(user)
        node_id = data.id or uuid4().hex
        now = datetime.now()
        db.add(TestCaseTree(
            id=node_id,
            parent_id=data.parent_id or None,
            name=name,
            project_id=project_id,
            pkname=data.pkname or '',
            atfsync=data.atfsync or 0,
            create_time=now,
            update_time=now,
            create_by=user_name,
            update_by=user_name,
        ))
        await db.commit()
        return {'id': node_id}

    @classmethod
    async def update_tree(cls, db: AsyncSession, data: CaseTreeModel, user: CurrentUserModel | None) -> dict:
        if not data.id:
            raise ServiceException(message='目录ID不能为空')
        node = await db.get(TestCaseTree, data.id)
        if not node:
            raise ServiceException(message='目录不存在')
        name = (data.name or '').strip()
        if not name:
            raise ServiceException(message='目录名称不能为空')
        node.name = name
        node.update_by = cls._user_name(user)
        node.update_time = datetime.now()
        node_id = node.id
        await db.commit()
        return {'id': node_id}

    @classmethod
    async def delete_tree(cls, db: AsyncSession, node_id: str, user: CurrentUserModel | None) -> None:
        node = await db.get(TestCaseTree, node_id)
        if not node:
            raise ServiceException(message='目录不存在')
        child_count = await db.scalar(
            select(func.count()).select_from(TestCaseTree).where(TestCaseTree.parent_id == node_id)
        )
        if child_count:
            raise ServiceException(message='目录下存在子目录，请先删除子目录')
        case_count = await db.scalar(
            select(func.count()).select_from(TestCase).where(TestCase.tc_tree_node == node_id, TestCase.is_delete == 0)
        )
        if case_count:
            raise ServiceException(message='目录下存在用例，无法删除')
        await db.execute(delete(TestCaseTree).where(TestCaseTree.id == node_id))
        await db.commit()

    @classmethod
    def _case_dict(cls, row: TestCase, nodes: dict[str, TestCaseTree]) -> dict:
        _, path_txt = cls._node_path(row.tc_tree_node, nodes)
        return {
            'tcSid': row.tc_sid,
            'tcTreeNode': row.tc_tree_node,
            'tcPath': row.tc_path,
            'tcPathTxt': row.tc_path_txt or path_txt,
            'nodePath': path_txt,
            'tcSno': row.tc_sno,
            'tcName': row.tc_name,
            'tcDesc': row.tc_desc,
            'tcType': row.tc_type,
            'tcStatus': row.tc_status,
            'tcPriorityType': row.tc_priority_type,
            'tcTransactionType': row.tc_transaction_type,
            'groupStatus': row.group_status,
            'execMark': row.exec_mark,
            'systemName': row.system_name,
            'isFunctionChange': row.is_function_change,
            'atfCaseSid': row.atf_case_sid,
            'mcSid': row.mc_sid,
            'mcNo': row.mc_no,
            'tcTags': row.tc_tags or '',
            'tags': cls._tags(row.tc_tags),
            'stepCount': row.step_count or 0,
            'projectId': row.project_id,
            'createBy': row.create_by,
            'createTime': row.create_time,
            'updateBy': row.update_by,
            'updateTime': row.update_time,
        }

    @staticmethod
    def _step_dict(row: TestCaseStepInfo, paras: list[TestCaseStepPara]) -> dict:
        return {
            'id': row.id,
            'tcsCaseSid': row.tcs_case_sid,
            'tcsExtId': row.tcs_ext_id,
            'tcsName': row.tcs_name,
            'tcsRemark': row.tcs_remark,
            'tcsType': row.tcs_type,
            'tcsSort': row.tcs_sort,
            'tcsSortStr': row.tcs_sort_str,
            'tcsIsEnable': row.tcs_is_enable if row.tcs_is_enable is not None else 1,
            'paras': [{
                'tcsSid': para.tcs_sid,
                'tcsCaseInfoId': para.tcs_case_info_id,
                'tcsParaName': para.tcs_para_name,
                'tcsDataReq': para.tcs_data_req,
                'tcsExpectation': para.tcs_expectation,
                'tcsFunctionParaId': para.tcs_function_para_id,
                'tcsIoType': para.tcs_io_type or 'In',
                'tcsOperator': para.tcs_operator,
                'tcsPrecision': para.tcs_precision,
                'tcsControlType': para.tcs_control_type,
                'tcsSync': para.tcs_sync or 0,
            } for para in paras],
        }

    @classmethod
    async def case_list(
        cls,
        db: AsyncSession,
        page_num: int,
        page_size: int,
        tree_node_id: str | None = None,
        name: str | None = None,
        tc_type: int | None = None,
        project_id: str | None = None,
    ) -> dict:
        nodes = await cls._tree_map(db, project_id)
        stmt = select(TestCase).where(TestCase.is_delete == 0)
        if project_id:
            stmt = stmt.where(TestCase.project_id == project_id)
        if name:
            keyword = f'%{name}%'
            stmt = stmt.where(or_(TestCase.tc_name.like(keyword), TestCase.tc_sno.like(keyword)))
        if tc_type is not None:
            stmt = stmt.where(TestCase.tc_type == tc_type)
        if tree_node_id:
            all_nodes = (await db.scalars(select(TestCaseTree))).all()
            node_ids = {tree_node_id}
            changed = True
            while changed:
                changed = False
                for node in all_nodes:
                    if node.parent_id in node_ids and node.id not in node_ids:
                        node_ids.add(node.id)
                        changed = True
            stmt = stmt.where(TestCase.tc_tree_node.in_(node_ids))
        total = (await db.scalar(select(func.count()).select_from(stmt.subquery()))) or 0
        rows = (await db.scalars(
            stmt.order_by(TestCase.update_time.desc(), TestCase.tc_sid.desc())
            .offset((page_num - 1) * page_size)
            .limit(page_size)
        )).all()
        return {
            'rows': [cls._case_dict(row, nodes) for row in rows],
            'total': total,
            'pageNum': page_num,
            'pageSize': page_size,
        }

    @classmethod
    async def case_detail(cls, db: AsyncSession, tc_sid: str) -> dict:
        row = await db.get(TestCase, tc_sid)
        if not row or row.is_delete == 1:
            raise ServiceException(message='用例不存在')
        nodes = await cls._tree_map(db)
        result = cls._case_dict(row, nodes)
        steps = (await db.scalars(
            select(TestCaseStepInfo).where(TestCaseStepInfo.tcs_case_sid == tc_sid).order_by(TestCaseStepInfo.tcs_sort)
        )).all()
        step_ids = [step.id for step in steps]
        paras = []
        if step_ids:
            paras = (await db.scalars(
                select(TestCaseStepPara).where(TestCaseStepPara.tcs_case_info_id.in_(step_ids))
            )).all()
        para_map: dict[str, list[TestCaseStepPara]] = {}
        for para in paras:
            para_map.setdefault(para.tcs_case_info_id, []).append(para)
        result['steps'] = [cls._step_dict(step, para_map.get(step.id, [])) for step in steps]
        return result

    @staticmethod
    async def _replace_steps(db: AsyncSession, tc_sid: str, steps: list | None) -> int:
        old_steps = (await db.scalars(
            select(TestCaseStepInfo).where(TestCaseStepInfo.tcs_case_sid == tc_sid)
        )).all()
        old_ids = [row.id for row in old_steps]
        if old_ids:
            await db.execute(delete(TestCaseStepPara).where(TestCaseStepPara.tcs_case_info_id.in_(old_ids)))
            await db.execute(delete(TestCaseStepInfo).where(TestCaseStepInfo.id.in_(old_ids)))
        step_list = steps or []
        for index, step in enumerate(step_list, start=1):
            step_data = step.model_dump() if hasattr(step, 'model_dump') else dict(step)
            step_id = step_data.get('id') or uuid4().hex
            db.add(TestCaseStepInfo(
                id=step_id,
                tcs_case_sid=tc_sid,
                tcs_ext_id=step_data.get('tcs_ext_id'),
                tcs_name=step_data.get('tcs_name'),
                tcs_remark=step_data.get('tcs_remark'),
                tcs_type=step_data.get('tcs_type') or 1,
                tcs_sort=index,
                tcs_sort_str=f'S{index:02d}',
                tcs_is_enable=step_data.get('tcs_is_enable') if step_data.get('tcs_is_enable') is not None else 1,
            ))
            for para in step_data.get('paras') or []:
                para_data = para.model_dump() if hasattr(para, 'model_dump') else dict(para)
                db.add(TestCaseStepPara(
                    tcs_sid=para_data.get('tcs_sid') or uuid4().hex,
                    tcs_case_info_id=step_id,
                    tcs_para_name=para_data.get('tcs_para_name'),
                    tcs_data_req=para_data.get('tcs_data_req'),
                    tcs_expectation=para_data.get('tcs_expectation'),
                    tcs_function_para_id=para_data.get('tcs_function_para_id'),
                    tcs_io_type=para_data.get('tcs_io_type') or 'In',
                    tcs_operator=para_data.get('tcs_operator'),
                    tcs_precision=para_data.get('tcs_precision'),
                    tcs_control_type=para_data.get('tcs_control_type'),
                    tcs_sync=para_data.get('tcs_sync') or 0,
                ))
        return len(step_list)

    @classmethod
    async def _validate_case(cls, db: AsyncSession, data: CaseModel, tc_sid: str | None = None) -> TestCaseTree:
        name = (data.tc_name or '').strip()
        if not name:
            raise ServiceException(message='用例名称不能为空')
        if not data.tc_tree_node:
            raise ServiceException(message='请选择所属目录')
        node = await db.get(TestCaseTree, data.tc_tree_node)
        if not node:
            raise ServiceException(message='用例目录不存在')
        duplicate = await db.scalar(
            select(func.count()).select_from(TestCase).where(
                TestCase.is_delete == 0,
                TestCase.tc_name == name,
                TestCase.tc_tree_node == data.tc_tree_node,
                TestCase.tc_sid != tc_sid if tc_sid else True,
            )
        )
        if duplicate:
            raise ServiceException(message='同一目录下存在同名用例')
        return node

    @classmethod
    async def add_case(cls, db: AsyncSession, data: CaseModel, user: CurrentUserModel | None) -> dict:
        node = await cls._validate_case(db, data)
        nodes = await cls._tree_map(db)
        path, path_txt = cls._node_path(node.id, nodes)
        user_name = cls._user_name(user)
        now = datetime.now()
        tc_sid = data.tc_sid or uuid4().hex
        tags = data.tc_tags or ''
        record = TestCase(
            tc_sid=tc_sid,
            tc_tree_node=node.id,
            tc_path=path,
            tc_path_txt=path_txt,
            tc_sno=(data.tc_sno or f'TC{uuid4().hex[:8].upper()}').strip(),
            tc_name=(data.tc_name or '').strip(),
            tc_desc=data.tc_desc,
            tc_type=data.tc_type or 1,
            tc_status=data.tc_status or 1,
            tc_priority_type=data.tc_priority_type,
            tc_transaction_type=data.tc_transaction_type,
            group_status=data.group_status,
            exec_mark=data.exec_mark,
            system_name=data.system_name,
            is_function_change=data.is_function_change,
            atf_case_sid=data.atf_case_sid,
            mc_sid=data.mc_sid,
            mc_no=data.mc_no,
            tc_tags=','.join(cls._tags(tags)),
            project_id=node.project_id or data.project_id or '517',
            is_delete=0,
            create_by=user_name,
            create_time=now,
            update_by=user_name,
            update_time=now,
        )
        db.add(record)
        record.step_count = await cls._replace_steps(db, tc_sid, data.steps)
        await db.commit()
        return {'tcSid': tc_sid}

    @classmethod
    async def update_case(cls, db: AsyncSession, data: CaseModel, user: CurrentUserModel | None) -> dict:
        if not data.tc_sid:
            raise ServiceException(message='用例ID不能为空')
        row = await db.get(TestCase, data.tc_sid)
        if not row or row.is_delete == 1:
            raise ServiceException(message='用例不存在')
        node = await cls._validate_case(db, data, data.tc_sid)
        nodes = await cls._tree_map(db)
        path, path_txt = cls._node_path(node.id, nodes)
        row.tc_tree_node = node.id
        row.tc_path = path
        row.tc_path_txt = path_txt
        row.tc_name = (data.tc_name or '').strip()
        row.tc_sno = (data.tc_sno or row.tc_sno or f'TC{uuid4().hex[:8].upper()}').strip()
        row.tc_desc = data.tc_desc
        row.tc_type = data.tc_type or 1
        row.tc_status = data.tc_status or 1
        row.tc_priority_type = data.tc_priority_type
        row.tc_transaction_type = data.tc_transaction_type
        row.group_status = data.group_status
        row.exec_mark = data.exec_mark
        row.system_name = data.system_name
        row.is_function_change = data.is_function_change
        row.atf_case_sid = data.atf_case_sid
        row.mc_sid = data.mc_sid
        row.mc_no = data.mc_no
        if data.tc_tags is not None:
            row.tc_tags = ','.join(cls._tags(data.tc_tags))
        row.project_id = node.project_id or row.project_id or '517'
        row.update_by = cls._user_name(user)
        row.update_time = datetime.now()
        tc_sid = row.tc_sid
        if data.steps is not None:
            row.step_count = await cls._replace_steps(db, tc_sid, data.steps)
        await db.commit()
        return {'tcSid': tc_sid}

    @classmethod
    async def delete_cases(cls, db: AsyncSession, ids: str, user: CurrentUserModel | None) -> int:
        tc_sids = [item.strip() for item in ids.split(',') if item.strip()]
        if not tc_sids:
            return 0
        await db.execute(
            update(TestCase)
            .where(TestCase.tc_sid.in_(tc_sids))
            .values(is_delete=1, update_by=cls._user_name(user), update_time=datetime.now())
        )
        await db.commit()
        return len(tc_sids)

    @classmethod
    async def copy_case(cls, db: AsyncSession, tc_sid: str, user: CurrentUserModel | None) -> dict:
        source = await db.get(TestCase, tc_sid)
        if not source or source.is_delete == 1:
            raise ServiceException(message='用例不存在')
        new_sid = uuid4().hex
        new_name = f'{source.tc_name}_copy'[:500]
        suffix = 1
        while (await db.scalar(
            select(func.count()).select_from(TestCase).where(
                TestCase.is_delete == 0,
                TestCase.tc_tree_node == source.tc_tree_node,
                TestCase.tc_name == new_name,
            )
        ) or 0) > 0:
            suffix += 1
            new_name = f'{source.tc_name}_copy_{suffix}'[:500]
        user_name = cls._user_name(user)
        now = datetime.now()
        record = TestCase(
            tc_sid=new_sid,
            tc_tree_node=source.tc_tree_node,
            tc_path=source.tc_path,
            tc_path_txt=source.tc_path_txt,
            tc_sno=f'TC{uuid4().hex[:8].upper()}',
            tc_name=new_name,
            tc_desc=source.tc_desc,
            tc_type=source.tc_type,
            tc_status=1,
            tc_priority_type=source.tc_priority_type,
            tc_transaction_type=source.tc_transaction_type,
            group_status=source.group_status,
            exec_mark=source.exec_mark,
            system_name=source.system_name,
            is_function_change=source.is_function_change,
            mc_sid=None,
            mc_no=None,
            tc_tags=source.tc_tags,
            step_count=0,
            project_id=source.project_id,
            is_delete=0,
            create_by=user_name,
            create_time=now,
            update_by=user_name,
            update_time=now,
        )
        db.add(record)
        steps = (await db.scalars(
            select(TestCaseStepInfo).where(TestCaseStepInfo.tcs_case_sid == tc_sid).order_by(TestCaseStepInfo.tcs_sort)
        )).all()
        step_ids = [step.id for step in steps]
        paras = []
        if step_ids:
            paras = (await db.scalars(select(TestCaseStepPara).where(TestCaseStepPara.tcs_case_info_id.in_(step_ids)))).all()
        para_map: dict[str, list[TestCaseStepPara]] = {}
        for para in paras:
            para_map.setdefault(para.tcs_case_info_id, []).append(para)
        for step in steps:
            new_step_id = uuid4().hex
            db.add(TestCaseStepInfo(
                id=new_step_id,
                tcs_case_sid=new_sid,
                tcs_ext_id=step.tcs_ext_id,
                tcs_name=step.tcs_name,
                tcs_remark=step.tcs_remark,
                tcs_type=step.tcs_type,
                tcs_sort=step.tcs_sort,
                tcs_sort_str=step.tcs_sort_str,
                tcs_is_enable=step.tcs_is_enable,
            ))
            for para in para_map.get(step.id, []):
                db.add(TestCaseStepPara(
                    tcs_sid=uuid4().hex,
                    tcs_case_info_id=new_step_id,
                    tcs_para_name=para.tcs_para_name,
                    tcs_data_req=para.tcs_data_req,
                    tcs_expectation=para.tcs_expectation,
                    tcs_function_para_id=para.tcs_function_para_id,
                    tcs_io_type=para.tcs_io_type,
                    tcs_operator=para.tcs_operator,
                    tcs_precision=para.tcs_precision,
                    tcs_control_type=para.tcs_control_type,
                    tcs_sync=para.tcs_sync,
                ))
        record.step_count = len(steps)
        await db.commit()
        return {'tcSid': new_sid, 'tcName': new_name}

    @classmethod
    async def set_case_tags(cls, db: AsyncSession, data: CaseTagModel, user: CurrentUserModel | None) -> int:
        ids = [item for item in data.ids if item]
        if not ids:
            raise ServiceException(message='请选择用例')
        tags = []
        for tag in data.tags or []:
            tag = (tag or '').strip()
            if tag and tag not in tags:
                tags.append(tag)
        await db.execute(
            update(TestCase)
            .where(TestCase.tc_sid.in_(ids))
            .values(tc_tags=','.join(tags), update_by=cls._user_name(user), update_time=datetime.now())
        )
        await db.commit()
        return len(ids)

    @staticmethod
    def _testset_dict(row: TestSet) -> dict:
        return {
            'setId': row.ts_sid,
            'setName': row.ts_name,
            'setDesc': row.ts_desc,
            'setLevel': row.ts_level,
            'caseCount': row.ts_case_count or 0,
            'source': row.ts_source,
            'hasUiCase': row.ts_has_ui_case or 0,
            'projectId': row.ts_prj_sid,
            'createBy': row.create_by,
            'createTime': row.create_time,
            'updateBy': row.update_by,
            'updateTime': row.update_time,
        }

    @classmethod
    async def testset_list(
        cls,
        db: AsyncSession,
        page_num: int,
        page_size: int,
        name: str | None = None,
        project_id: str | None = None,
    ) -> dict:
        stmt = select(TestSet).where(TestSet.is_delete == 0)
        if name:
            stmt = stmt.where(TestSet.ts_name.like(f'%{name}%'))
        if project_id:
            stmt = stmt.where(TestSet.ts_prj_sid == project_id)
        total = (await db.scalar(select(func.count()).select_from(stmt.subquery()))) or 0
        rows = (await db.scalars(
            stmt.order_by(TestSet.update_time.desc(), TestSet.ts_sid.desc())
            .offset((page_num - 1) * page_size)
            .limit(page_size)
        )).all()
        return {
            'rows': [cls._testset_dict(row) for row in rows],
            'total': total,
            'pageNum': page_num,
            'pageSize': page_size,
        }

    @classmethod
    async def testset_detail(cls, db: AsyncSession, set_id: str) -> dict:
        row = await db.get(TestSet, set_id)
        if not row or row.is_delete == 1:
            raise ServiceException(message='执行集不存在')
        result = cls._testset_dict(row)
        relations = (await db.scalars(
            select(TestCaseInSet)
            .where(TestCaseInSet.tcis_set_sid == set_id, TestCaseInSet.deleted == 0)
            .order_by(TestCaseInSet.tcis_sort)
        )).all()
        case_ids = [rel.tcis_case_sid for rel in relations]
        cases_map = {}
        if case_ids:
            cases_map = {
                case.tc_sid: case
                for case in (await db.scalars(
                    select(TestCase).where(TestCase.tc_sid.in_(case_ids), TestCase.is_delete == 0)
                )).all()
            }
        nodes = await cls._tree_map(db)
        case_items = []
        for rel in relations:
            case = cases_map.get(rel.tcis_case_sid)
            if not case:
                continue
            item = cls._case_dict(case, nodes)
            item['sort'] = rel.tcis_sort
            case_items.append(item)
        result['cases'] = case_items
        result['caseIds'] = [item['tcSid'] for item in case_items]
        return result

    @classmethod
    async def save_testset(cls, db: AsyncSession, data: TestSetModel, user: CurrentUserModel | None, is_new: bool) -> dict:
        name = (data.set_name or '').strip()
        if not name:
            raise ServiceException(message='执行集名称不能为空')
        user_name = cls._user_name(user)
        now = datetime.now()
        if is_new:
            set_id = data.set_id or uuid4().hex
            duplicate = await db.scalar(
                select(func.count()).select_from(TestSet).where(
                    TestSet.ts_name == name,
                    TestSet.ts_prj_sid == (data.project_id or '517'),
                    TestSet.is_delete == 0,
                )
            )
            row = TestSet(
                ts_sid=set_id,
                ts_prj_sid=data.project_id or '517',
                ts_name=name,
                ts_desc=data.set_desc,
                ts_level=data.set_level,
                ts_case_count=0,
                ts_source='1',
                ts_has_ui_case=0,
                create_by=user_name,
                create_time=now,
                update_by=user_name,
                update_time=now,
                is_delete=0,
            )
            db.add(row)
        else:
            if not data.set_id:
                raise ServiceException(message='执行集ID不能为空')
            row = await db.get(TestSet, data.set_id)
            if not row or row.is_delete == 1:
                raise ServiceException(message='执行集不存在')
            set_id = row.ts_sid
            duplicate = await db.scalar(
                select(func.count()).select_from(TestSet).where(
                    TestSet.ts_name == name,
                    TestSet.ts_prj_sid == (row.ts_prj_sid or '517'),
                    TestSet.ts_sid != set_id,
                    TestSet.is_delete == 0,
                )
            )
            row.ts_name = name
            row.ts_desc = data.set_desc
            row.ts_level = data.set_level
            row.update_by = user_name
            row.update_time = now
        if duplicate:
            raise ServiceException(message='已存在同名执行集')
        case_ids = []
        for case_id in data.case_ids or []:
            case_id = (case_id or '').strip()
            if case_id and case_id not in case_ids:
                case_ids.append(case_id)
        cases = []
        if case_ids:
            cases = (await db.scalars(
                select(TestCase).where(TestCase.tc_sid.in_(case_ids), TestCase.is_delete == 0)
            )).all()
        valid_map = {case.tc_sid: case for case in cases}
        valid_ids = [case_id for case_id in case_ids if case_id in valid_map]
        await db.execute(delete(TestCaseInSet).where(TestCaseInSet.tcis_set_sid == set_id))
        for index, case_id in enumerate(valid_ids, start=1):
            db.add(TestCaseInSet(
                tcis_sid=uuid4().hex,
                tcis_set_sid=set_id,
                tcis_case_sid=case_id,
                tcis_sort=index,
                deleted=0,
                create_time=now,
            ))
        row.ts_case_count = len(valid_ids)
        row.ts_has_ui_case = 1 if any((valid_map[cid].tc_type or 1) == 2 for cid in valid_ids) else 0
        await db.commit()
        return {'setId': set_id}

    @classmethod
    async def delete_testsets(cls, db: AsyncSession, ids: str, user: CurrentUserModel | None) -> int:
        set_ids = [item.strip() for item in ids.split(',') if item.strip()]
        if not set_ids:
            return 0
        await db.execute(
            update(TestSet)
            .where(TestSet.ts_sid.in_(set_ids))
            .values(is_delete=1, update_by=cls._user_name(user), update_time=datetime.now())
        )
        await db.execute(
            update(TestCaseInSet)
            .where(TestCaseInSet.tcis_set_sid.in_(set_ids))
            .values(deleted=1)
        )
        await db.commit()
        return len(set_ids)

    @classmethod
    async def run(cls, db: AsyncSession, data: RunModel, user: CurrentUserModel | None) -> dict:
        target_type = (data.target_type or 'case').lower()
        if not data.target_id:
            raise ServiceException(message='执行目标不能为空')
        cls._user_name(user)
        now = datetime.now()
        if target_type == 'case':
            case = await db.get(TestCase, data.target_id)
            if not case or case.is_delete == 1:
                raise ServiceException(message='用例不存在')
            name = case.tc_name
            case_count = 1
            project_id = case.project_id or data.project_id or '517'
        elif target_type == 'set':
            testset = await db.get(TestSet, data.target_id)
            if not testset or testset.is_delete == 1:
                raise ServiceException(message='执行集不存在')
            name = testset.ts_name
            case_count = await db.scalar(
                select(func.count()).select_from(TestCaseInSet).where(
                    TestCaseInSet.tcis_set_sid == testset.ts_sid,
                    TestCaseInSet.deleted == 0,
                )
            ) or 0
            project_id = testset.ts_prj_sid or data.project_id or '517'
        else:
            raise ServiceException(message='执行目标类型不正确')
        sid = uuid4().hex
        db.add(TestRunApply(
            sid=sid,
            testrunno=f'TR{now.strftime("%Y%m%d%H%M%S")}{uuid4().hex[:4].upper()}',
            name=name,
            status=1,
            starttime=now,
            cost_time=0,
            scenariomum=0,
            processnum=0,
            testcasenum=case_count,
            resourcedemand_minrunner=1,
            resourcedemand_maxrunner=1,
            lock_flag=0,
            tra_lock=0,
            agent=data.agent_ids or '56',
            env_id=data.env_id or 'test',
            project_id=project_id,
            create_time=now,
            is_delete=0,
        ))
        await db.commit()
        return {'recordId': sid, 'testrunno': f'TR{now.strftime("%Y%m%d%H%M%S")}'}

    @classmethod
    async def run_history(cls, db: AsyncSession, page_num: int, page_size: int) -> dict:
        stmt = select(TestRunApply).where(TestRunApply.is_delete == 0)
        total = (await db.scalar(select(func.count()).select_from(stmt.subquery()))) or 0
        rows = (await db.scalars(
            stmt.order_by(TestRunApply.starttime.desc(), TestRunApply.create_time.desc())
            .offset((page_num - 1) * page_size)
            .limit(page_size)
        )).all()
        return {
            'rows': [{
                'recordId': row.sid,
                'testrunno': row.testrunno,
                'name': row.name,
                'status': row.status,
                'starttime': row.starttime,
                'endtime': row.endtime,
                'costTime': row.cost_time or 0,
                'testcasenum': row.testcasenum or 0,
                'scenariomum': row.scenariomum or 0,
                'processnum': row.processnum or 0,
                'agent': row.agent,
                'envId': row.env_id,
                'projectId': row.project_id,
                'createTime': row.create_time,
            } for row in rows],
            'total': total,
            'pageNum': page_num,
            'pageSize': page_size,
        }
