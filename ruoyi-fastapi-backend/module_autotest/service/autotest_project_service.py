from datetime import datetime
from uuid import uuid4

from sqlalchemy import func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_autotest.entity.do.autotest_case_do import TestCase, TestCaseTree, TestRunApply, TestSet
from module_autotest.entity.do.autotest_project_do import TestProject
from module_autotest.entity.vo.autotest_project_vo import ProjectModel


class AutoTestProjectService:
    DEV_PROJECTS = [
        {'devName': '智能交易平台', 'devSno': 'DEV-2026-001', 'devInfo': '交易与行情相关研发项目'},
        {'devName': '电子仓单系统', 'devSno': 'DEV-2026-002', 'devInfo': '电子仓单业务研发项目'},
        {'devName': '行情中心', 'devSno': 'DEV-2026-003', 'devInfo': '行情接入与分发研发项目'},
        {'devName': '统一测试平台', 'devSno': 'DEV-2026-004', 'devInfo': '自动化测试平台研发项目'},
    ]

    @staticmethod
    def _user_name(user: CurrentUserModel | None) -> str:
        return user.user.user_name if user and getattr(user, 'user', None) else 'admin'

    @staticmethod
    def _normalize_ids(value: str | list | None) -> str:
        items = value if isinstance(value, list) else str(value or '').split(',')
        result = []
        for raw_item in items:
            item = str(raw_item).strip()
            if item and item not in result:
                result.append(item)
        return ','.join(result)

    @staticmethod
    async def _user_name_map(db: AsyncSession) -> dict[str, str]:
        try:
            rows = (await db.execute(text('SELECT user_id, user_name, nick_name FROM sys_user'))).all()
        except Exception:
            return {}
        return {str(row[0]): (row[2] or row[1] or str(row[0])) for row in rows}

    @classmethod
    async def _project_dict(cls, db_row: TestProject, user_map: dict[str, str]) -> dict:
        manager_ids = [item for item in (db_row.p_manager or '').split(',') if item.strip()]
        manager_names = [user_map.get(item, item) for item in manager_ids]
        return {
            'pSid': db_row.p_sid,
            'pName': db_row.p_name,
            'pSno': db_row.p_sno,
            'pTreeSid': db_row.p_tree_sid,
            'pType': db_row.p_type,
            'pMode': db_row.p_mode,
            'pManager': db_row.p_manager or '',
            'managerIds': manager_ids,
            'managerNames': ','.join(manager_names),
            'pOrg': db_row.p_org,
            'pAim': db_row.p_aim,
            'pDesc': db_row.p_desc,
            'pStatus': db_row.p_status,
            'pStartTime': db_row.p_start_time,
            'pEndTime': db_row.p_end_time,
            'pDevName': db_row.p_dev_name,
            'pDevSno': db_row.p_dev_sno,
            'pDevInfo': db_row.p_dev_info,
            'createBy': db_row.create_by,
            'createTime': db_row.create_time,
            'updateBy': db_row.update_by,
            'updateTime': db_row.update_time,
        }

    @classmethod
    async def page_list(
        cls,
        db: AsyncSession,
        page_num: int,
        page_size: int,
        keyword: str | None = None,
        status: str | None = None,
        project_type: str | None = None,
    ) -> dict:
        stmt = select(TestProject).where(TestProject.p_del == 0)
        if keyword:
            like = f'%{keyword}%'
            stmt = stmt.where(
                or_(TestProject.p_name.like(like), TestProject.p_sno.like(like), TestProject.p_desc.like(like))
            )
        if status:
            stmt = stmt.where(TestProject.p_status == status)
        if project_type:
            stmt = stmt.where(TestProject.p_type == project_type)
        total = (await db.scalar(select(func.count()).select_from(stmt.subquery()))) or 0
        rows = (await db.scalars(
            stmt.order_by(TestProject.update_time.desc(), TestProject.p_sid.desc())
            .offset((page_num - 1) * page_size)
            .limit(page_size)
        )).all()
        user_map = await cls._user_name_map(db)
        return {
            'rows': [await cls._project_dict(row, user_map) for row in rows],
            'total': total,
            'pageNum': page_num,
            'pageSize': page_size,
        }

    @classmethod
    async def detail(cls, db: AsyncSession, p_sid: str) -> dict:
        row = await db.get(TestProject, p_sid)
        if not row or row.p_del == 1:
            raise ServiceException(message='项目不存在')
        user_map = await cls._user_name_map(db)
        return await cls._project_dict(row, user_map)

    @staticmethod
    async def _validate_project(db: AsyncSession, data: ProjectModel, p_sid: str | None = None) -> None:
        name = (data.p_name or '').strip()
        if not name:
            raise ServiceException(message='项目名称不能为空')
        if not data.p_type:
            raise ServiceException(message='请选择项目类型')
        if not AutoTestProjectService._normalize_ids(data.p_manager):
            raise ServiceException(message='请选择项目经理')
        duplicate = await db.scalar(
            select(func.count()).select_from(TestProject).where(
                TestProject.p_del == 0,
                TestProject.p_name == name,
                TestProject.p_sid != p_sid if p_sid else True,
            )
        )
        if duplicate:
            raise ServiceException(message='已存在同名项目')

    @classmethod
    async def add(cls, db: AsyncSession, data: ProjectModel, user: CurrentUserModel | None) -> dict:
        await cls._validate_project(db, data)
        user_name = cls._user_name(user)
        now = datetime.now()
        p_sid = data.p_sid or uuid4().hex
        p_tree_sid = uuid4().hex
        p_sno = (data.p_sno or f'PI-{now.strftime("%Y%m%d")}-{uuid4().hex[:4].upper()}').strip()
        project = TestProject(
            p_sid=p_sid,
            p_name=(data.p_name or '').strip(),
            p_sno=p_sno,
            p_tree_sid=p_tree_sid,
            p_type=data.p_type,
            p_mode=data.p_mode,
            p_manager=cls._normalize_ids(data.p_manager),
            p_org=data.p_org,
            p_aim=data.p_aim,
            p_desc=data.p_desc,
            p_status=data.p_status or '1',
            p_start_time=data.p_start_time,
            p_end_time=data.p_end_time,
            p_dev_name=data.p_dev_name,
            p_dev_sno=data.p_dev_sno,
            p_dev_info=data.p_dev_info,
            p_del=0,
            create_by=user_name,
            create_time=now,
            update_by=user_name,
            update_time=now,
        )
        root_node = TestCaseTree(
            id=p_tree_sid,
            parent_id=None,
            name=project.p_name,
            project_id=p_sid,
            pkname='',
            atfsync=0,
            create_time=now,
            update_time=now,
            create_by=user_name,
            update_by=user_name,
        )
        db.add(project)
        db.add(root_node)
        try:
            await db.commit()
        except Exception:
            await db.rollback()
            raise
        return {'pSid': p_sid, 'pSno': p_sno, 'pTreeSid': p_tree_sid}

    @classmethod
    async def update_project(cls, db: AsyncSession, data: ProjectModel, user: CurrentUserModel | None) -> dict:
        if not data.p_sid:
            raise ServiceException(message='项目ID不能为空')
        row = await db.get(TestProject, data.p_sid)
        if not row or row.p_del == 1:
            raise ServiceException(message='项目不存在')
        await cls._validate_project(db, data, data.p_sid)
        old_name = row.p_name
        row.p_name = (data.p_name or '').strip()
        if data.p_sno is not None:
            row.p_sno = data.p_sno.strip()
        row.p_type = data.p_type
        row.p_mode = data.p_mode
        row.p_manager = cls._normalize_ids(data.p_manager)
        row.p_org = data.p_org
        row.p_aim = data.p_aim
        row.p_desc = data.p_desc
        row.p_status = data.p_status or row.p_status or '1'
        row.p_start_time = data.p_start_time
        row.p_end_time = data.p_end_time
        row.p_dev_name = data.p_dev_name
        row.p_dev_sno = data.p_dev_sno
        row.p_dev_info = data.p_dev_info
        row.update_by = cls._user_name(user)
        row.update_time = datetime.now()
        if row.p_tree_sid and old_name != row.p_name:
            node = await db.get(TestCaseTree, row.p_tree_sid)
            if node:
                node.name = row.p_name
                node.update_by = row.update_by
                node.update_time = row.update_time
        p_sid = row.p_sid
        await db.commit()
        return {'pSid': p_sid}

    @classmethod
    async def delete_projects(cls, db: AsyncSession, ids: str, user: CurrentUserModel | None) -> int:
        p_sids = [item.strip() for item in ids.split(',') if item.strip()]
        if not p_sids:
            return 0
        blocked = []
        for p_sid in p_sids:
            case_count = await db.scalar(
                select(func.count()).select_from(TestCase).where(
                    TestCase.project_id == p_sid,
                    TestCase.is_delete == 0,
                )
            )
            set_count = await db.scalar(
                select(func.count()).select_from(TestSet).where(
                    TestSet.ts_prj_sid == p_sid,
                    TestSet.is_delete == 0,
                )
            )
            run_count = await db.scalar(
                select(func.count()).select_from(TestRunApply).where(
                    TestRunApply.project_id == p_sid,
                    TestRunApply.is_delete == 0,
                )
            )
            if (case_count or 0) + (set_count or 0) + (run_count or 0) > 0:
                blocked.append(p_sid)
        if blocked:
            raise ServiceException(message='该项目下存在测试资产或执行记录，无法删除')
        now = datetime.now()
        user_name = cls._user_name(user)
        for p_sid in p_sids:
            row = await db.get(TestProject, p_sid)
            if not row or row.p_del == 1:
                continue
            row.p_del = 1
            row.update_by = user_name
            row.update_time = now
            if row.p_tree_sid:
                node = await db.get(TestCaseTree, row.p_tree_sid)
                if node:
                    child_count = await db.scalar(
                        select(func.count()).select_from(TestCaseTree).where(TestCaseTree.parent_id == row.p_tree_sid)
                    )
                    case_count = await db.scalar(
                        select(func.count()).select_from(TestCase).where(
                            TestCase.tc_tree_node == row.p_tree_sid,
                            TestCase.is_delete == 0,
                        )
                    )
                    if not child_count and not case_count:
                        await db.delete(node)
        await db.commit()
        return len(p_sids)

    @classmethod
    async def dev_projects(cls, keyword: str | None = None) -> list[dict]:
        if not keyword:
            return cls.DEV_PROJECTS
        lower = keyword.lower()
        return [
            item for item in cls.DEV_PROJECTS
            if lower in item['devName'].lower() or lower in item['devSno'].lower()
        ]

    @classmethod
    async def users(cls, db: AsyncSession) -> list[dict]:
        try:
            rows = (await db.execute(
                text("SELECT user_id, user_name, nick_name FROM sys_user WHERE status = '0' ORDER BY user_id")
            )).all()
        except Exception:
            return []
        return [
            {'value': str(row[0]), 'label': row[2] or row[1] or str(row[0]), 'userName': row[1]}
            for row in rows
        ]
