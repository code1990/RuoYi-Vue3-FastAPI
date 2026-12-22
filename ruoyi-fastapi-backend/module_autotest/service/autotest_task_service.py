# ruff: noqa: PLR2004, PLW2901, PERF401
from datetime import datetime
from uuid import uuid4

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_autotest.entity.do.autotest_case_do import TestSet
from module_autotest.entity.do.autotest_task_do import (
    TaskAlarm,
    TaskExecCaseResult,
    TaskExecSetResult,
    TaskExecStepResult,
    TaskRunRecord,
    TestTask,
    TestTaskExecSet,
)
from module_autotest.entity.vo.autotest_task_vo import TaskExecuteModel, TaskModel


class AutoTestTaskService:
    @staticmethod
    def _user_name(user: CurrentUserModel | None) -> str:
        return user.user.user_name if user and getattr(user, 'user', None) else 'admin'

    @staticmethod
    def _format_duration(seconds: int | float | None) -> str:
        total = max(0, int(seconds or 0))
        hours, remainder = divmod(total, 3600)
        minutes, secs = divmod(remainder, 60)
        return f'{hours:02d}时{minutes:02d}分{secs:02d}秒'

    @staticmethod
    def _normalize_agent_ids(value: str | list | None) -> str:
        values = value if isinstance(value, list) else str(value or '').split(',')
        normalized = []
        for item in values:
            item = str(item).strip()
            if item and item not in normalized:
                normalized.append(item)
        return ','.join(normalized)

    @classmethod
    async def _task_exec_sets(cls, db: AsyncSession, task_id: str) -> list[dict]:
        relations = (await db.scalars(
            select(TestTaskExecSet).where(TestTaskExecSet.task_id == task_id).order_by(TestTaskExecSet.sort, TestTaskExecSet.id)
        )).all()
        set_ids = [row.set_id for row in relations]
        if not set_ids:
            return []
        sets = {
            row.ts_sid: row
            for row in (await db.scalars(select(TestSet).where(TestSet.ts_sid.in_(set_ids)))).all()
        }
        result = []
        for relation in relations:
            item = sets.get(relation.set_id)
            if item:
                result.append({
                    'setId': item.ts_sid,
                    'setName': item.ts_name,
                    'setDesc': item.ts_desc,
                    'setLevel': item.ts_level,
                    'caseCount': item.ts_case_count or 0,
                    'sort': relation.sort,
                })
        return result

    @classmethod
    async def _task_dict(cls, db: AsyncSession, row: TestTask, stats: dict | None = None, record_id: str | None = None) -> dict:
        stats = stats or {}
        return {
            'taskId': row.task_id,
            'taskName': row.task_name,
            'taskStatus': row.task_status,
            'taskType': row.task_type,
            'taskDesc': row.task_desc,
            'taskCron': row.task_cron,
            'envId': row.env_id,
            'agentIds': row.agent_ids or '',
            'errorRetryCount': row.error_retry_count,
            'singleExecNumber': row.single_exec_number,
            'createBy': row.create_by,
            'createTime': row.create_time,
            'updateBy': row.update_by,
            'updateTime': row.update_time,
            'projectId': row.project_id,
            'caseCount': row.case_count or 0,
            'taskSource': row.task_source,
            'xxlJobId': row.xxl_job_id,
            'scheduleStatus': row.schedule_status,
            'failReason': row.fail_reason,
            'latestRecordId': record_id,
            'successCount': stats.get('success', 0),
            'failCount': stats.get('fail', 0),
            'errorCount': stats.get('error', 0),
            'pendingCount': stats.get('pending', 0),
            'runningCount': stats.get('running', 0),
            'costTime': stats.get('costTime', 0),
        }

    @classmethod
    async def page_list(
        cls,
        db: AsyncSession,
        page_num: int,
        page_size: int,
        task_name: str | None = None,
        task_status: int | None = None,
        task_type: int | None = None,
        project_id: str | None = None,
    ) -> dict:
        stmt = select(TestTask).where(TestTask.is_delete == 0)
        if task_name:
            stmt = stmt.where(TestTask.task_name.like(f'%{task_name}%'))
        if task_status is not None:
            stmt = stmt.where(TestTask.task_status == task_status)
        if task_type is not None:
            stmt = stmt.where(TestTask.task_type == task_type)
        if project_id:
            stmt = stmt.where(TestTask.project_id == project_id)
        total = (await db.scalar(select(func.count()).select_from(stmt.subquery()))) or 0
        rows = (await db.scalars(
            stmt.order_by(TestTask.update_time.desc(), TestTask.task_id.desc())
            .offset((page_num - 1) * page_size)
            .limit(page_size)
        )).all()
        task_ids = [row.task_id for row in rows]
        latest_records: dict[str, TaskRunRecord] = {}
        if task_ids:
            records = (await db.scalars(
                select(TaskRunRecord)
                .where(TaskRunRecord.task_id.in_(task_ids), TaskRunRecord.is_delete == 0)
                .order_by(TaskRunRecord.create_time.desc(), TaskRunRecord.record_id.desc())
            )).all()
            for record in records:
                latest_records.setdefault(record.task_id, record)
        record_ids = [record.record_id for record in latest_records.values()]
        stats_map: dict[str, dict] = {rid: {'success': 0, 'fail': 0, 'error': 0, 'pending': 0, 'running': 0, 'costTime': 0} for rid in record_ids}
        if record_ids:
            count_rows = (await db.execute(
                select(TaskExecCaseResult.record_id, TaskExecCaseResult.result_status, func.count())
                .where(TaskExecCaseResult.record_id.in_(record_ids))
                .group_by(TaskExecCaseResult.record_id, TaskExecCaseResult.result_status)
            )).all()
            key_map = {1: 'success', 2: 'fail', 3: 'error', 4: 'pending'}
            for record_id, status, count in count_rows:
                if status == 2:
                    stats_map[record_id]['running'] += count
                elif status in key_map:
                    stats_map[record_id][key_map[status]] += count
            for record in latest_records.values():
                stats_map[record.record_id]['costTime'] = record.cost_time or 0
        result_rows = []
        for row in rows:
            record = latest_records.get(row.task_id)
            stats = stats_map.get(record.record_id, {}) if record else {}
            result_rows.append(await cls._task_dict(db, row, stats, record.record_id if record else None))
        return {
            'rows': result_rows,
            'total': total,
            'pageNum': page_num,
            'pageSize': page_size,
        }

    @classmethod
    async def detail(cls, db: AsyncSession, task_id: str) -> dict:
        row = await db.get(TestTask, task_id)
        if not row or row.is_delete == 1:
            raise ServiceException(message='任务不存在')
        result = await cls._task_dict(db, row)
        sets = await cls._task_exec_sets(db, task_id)
        result['execSets'] = sets
        result['execSetIds'] = [item['setId'] for item in sets]
        return result

    @classmethod
    async def _validate_task(cls, db: AsyncSession, data: TaskModel, task_id: str | None = None) -> None:
        task_name = (data.task_name or '').strip()
        if not task_name:
            raise ServiceException(message='任务名称不能为空')
        if len(task_name) > 500:
            raise ServiceException(message='任务名称不能超过500个字符')
        project_id = data.project_id or '517'
        duplicate = await db.scalar(
            select(func.count()).select_from(TestTask).where(
                TestTask.is_delete == 0,
                TestTask.task_name == task_name,
                TestTask.project_id == project_id,
                TestTask.task_id != task_id if task_id else True,
            )
        )
        if duplicate:
            raise ServiceException(message='同一项目下存在同名任务')
        task_type = int(data.task_type or 1)
        if task_type not in (1, 2):
            raise ServiceException(message='任务类型不正确')
        if task_type == 2 and not (data.task_cron or '').strip():
            raise ServiceException(message='定时任务必须填写 cron 表达式')
        if not (data.env_id or '').strip():
            raise ServiceException(message='被测环境不能为空')
        if not cls._normalize_agent_ids(data.agent_ids):
            raise ServiceException(message='请选择执行机')
        single_exec = int(data.single_exec_number if data.single_exec_number is not None else 1)
        if single_exec < 1 or single_exec > 5:
            raise ServiceException(message='单台执行并发数范围 1-5')
        retry_count = int(data.error_retry_count if data.error_retry_count is not None else 0)
        if retry_count < 0 or retry_count > 3:
            raise ServiceException(message='错误重跑次数范围 0-3')

    @classmethod
    async def _replace_task_sets(cls, db: AsyncSession, task_id: str, set_ids: list[str] | None) -> int:
        await db.execute(delete(TestTaskExecSet).where(TestTaskExecSet.task_id == task_id))
        normalized = []
        for set_id in set_ids or []:
            set_id = (set_id or '').strip()
            if set_id and set_id not in normalized:
                normalized.append(set_id)
        case_count = 0
        if normalized:
            sets = {
                row.ts_sid: row
                for row in (await db.scalars(select(TestSet).where(TestSet.ts_sid.in_(normalized), TestSet.is_delete == 0))).all()
            }
            sort_no = 1
            for set_id in normalized:
                if set_id not in sets:
                    continue
                db.add(TestTaskExecSet(id=uuid4().hex, task_id=task_id, set_id=set_id, sort=sort_no, create_time=datetime.now()))
                case_count += sets[set_id].ts_case_count or 0
                sort_no += 1
        return case_count

    @classmethod
    async def add(cls, db: AsyncSession, data: TaskModel, user: CurrentUserModel | None) -> dict:
        await cls._validate_task(db, data)
        task_id = data.task_id or uuid4().hex
        now = datetime.now()
        user_name = cls._user_name(user)
        record = TestTask(
            task_id=task_id,
            task_name=(data.task_name or '').strip(),
            task_status=1,
            task_type=int(data.task_type or 1),
            task_desc=data.task_desc,
            task_cron=data.task_cron,
            env_id=data.env_id,
            agent_ids=cls._normalize_agent_ids(data.agent_ids),
            error_retry_count=int(data.error_retry_count or 0),
            single_exec_number=int(data.single_exec_number or 1),
            create_by=user_name,
            create_time=now,
            update_by=user_name,
            update_time=now,
            project_id=data.project_id or '517',
            is_delete=0,
            task_source=data.task_source or '1',
            schedule_status=0,
        )
        db.add(record)
        record.case_count = await cls._replace_task_sets(db, task_id, data.exec_set_ids)
        await db.commit()
        return {'taskId': task_id}

    @classmethod
    async def update_task(cls, db: AsyncSession, data: TaskModel, user: CurrentUserModel | None) -> dict:
        if not data.task_id:
            raise ServiceException(message='任务ID不能为空')
        row = await db.get(TestTask, data.task_id)
        if not row or row.is_delete == 1:
            raise ServiceException(message='任务不存在')
        await cls._validate_task(db, data, data.task_id)
        row.task_name = (data.task_name or '').strip()
        row.task_type = int(data.task_type or 1)
        row.task_desc = data.task_desc
        row.task_cron = data.task_cron
        row.env_id = data.env_id
        row.agent_ids = cls._normalize_agent_ids(data.agent_ids)
        row.error_retry_count = int(data.error_retry_count or 0)
        row.single_exec_number = int(data.single_exec_number or 1)
        row.update_by = cls._user_name(user)
        row.update_time = datetime.now()
        if data.exec_set_ids is not None:
            row.case_count = await cls._replace_task_sets(db, row.task_id, data.exec_set_ids)
        task_id = row.task_id
        await db.commit()
        return {'taskId': task_id}

    @classmethod
    async def delete_tasks(cls, db: AsyncSession, ids: str, user: CurrentUserModel | None) -> int:
        task_ids = [item.strip() for item in ids.split(',') if item.strip()]
        if not task_ids:
            return 0
        await db.execute(
            update(TestTask)
            .where(TestTask.task_id.in_(task_ids))
            .values(is_delete=1, update_by=cls._user_name(user), update_time=datetime.now())
        )
        await db.commit()
        return len(task_ids)

    @classmethod
    async def reset_tasks(cls, db: AsyncSession, ids: str, user: CurrentUserModel | None) -> int:
        task_ids = [item.strip() for item in ids.split(',') if item.strip()]
        if not task_ids:
            return 0
        await db.execute(
            update(TestTask)
            .where(TestTask.task_id.in_(task_ids))
            .values(task_status=1, fail_reason=None, update_by=cls._user_name(user), update_time=datetime.now())
        )
        await db.commit()
        return len(task_ids)

    @classmethod
    async def update_status(cls, db: AsyncSession, task_id: str, task_status: int, user: CurrentUserModel | None) -> None:
        if task_status not in (1, 2, 3, 4):
            raise ServiceException(message='任务状态不正确')
        row = await db.get(TestTask, task_id)
        if not row or row.is_delete == 1:
            raise ServiceException(message='任务不存在')
        row.task_status = task_status
        row.update_by = cls._user_name(user)
        row.update_time = datetime.now()
        latest = await db.scalar(
            select(TaskRunRecord)
            .where(TaskRunRecord.task_id == task_id, TaskRunRecord.is_delete == 0)
            .order_by(TaskRunRecord.create_time.desc())
            .limit(1)
        )
        now = datetime.now()
        if latest:
            if task_status == 4:
                latest.task_status = 4
                latest.paused_time = now
            elif task_status == 2:
                latest.task_status = 2
                latest.recover_time = now
            elif task_status == 3:
                latest.task_status = 3
                latest.end_time = now
                if latest.start_time:
                    latest.cost_time = int((now - latest.start_time).total_seconds())
        await db.commit()

    @classmethod
    async def execute(cls, db: AsyncSession, task_id: str, data: TaskExecuteModel, user: CurrentUserModel | None) -> dict:
        task = await db.get(TestTask, task_id)
        if not task or task.is_delete == 1:
            raise ServiceException(message='任务不存在')
        env_id = (data.env_id or task.env_id or '').strip()
        agent_ids = cls._normalize_agent_ids(data.agent_ids or task.agent_ids)
        retry_count = int(data.error_retry_count if data.error_retry_count is not None else (task.error_retry_count or 0))
        single_exec = int(data.single_exec_number if data.single_exec_number is not None else (task.single_exec_number or 1))
        if not env_id:
            raise ServiceException(message='请选择被测环境')
        if not agent_ids:
            raise ServiceException(message='请选择执行机')
        if single_exec < 1 or single_exec > 5:
            raise ServiceException(message='单台执行并发数范围 1-5')
        if retry_count < 0 or retry_count > 3:
            raise ServiceException(message='错误重跑次数范围 0-3')
        now = datetime.now()
        record_id = uuid4().hex
        record = TaskRunRecord(
            record_id=record_id,
            task_id=task.task_id,
            project_id=task.project_id or '517',
            env_id=env_id,
            error_retry_count=retry_count,
            agent_ids=agent_ids,
            single_exec_number=single_exec,
            start_time=now,
            task_source=int(task.task_source or 1),
            task_status=2,
            time_out=3600,
            create_time=now,
            create_by=cls._user_name(user),
            case_count=task.case_count or 0,
            run_type='manual',
            is_delete=0,
        )
        db.add(record)
        sets = await cls._task_exec_sets(db, task.task_id)
        for index, item in enumerate(sets, start=1):
            db.add(TaskExecSetResult(
                tsr_id=uuid4().hex,
                record_id=record_id,
                sort=index,
                time_out=3600,
                status=1,
                case_num=item.get('caseCount') or 0,
                set_id=item['setId'],
                task_id=task.task_id,
                has_ui_case=0,
            ))
        task.task_status = 2
        task.update_by = cls._user_name(user)
        task.update_time = now
        try:
            await db.commit()
        except Exception:
            await db.rollback()
            raise
        return {'recordId': record_id}

    @classmethod
    async def copy_task(cls, db: AsyncSession, task_id: str, user: CurrentUserModel | None) -> dict:
        source = await db.get(TestTask, task_id)
        if not source or source.is_delete == 1:
            raise ServiceException(message='任务不存在')
        user_name = cls._user_name(user)
        now = datetime.now()
        base_name = f'{source.task_name}_copy'
        new_name = base_name[:500]
        suffix = 1
        while (await db.scalar(
            select(func.count()).select_from(TestTask).where(
                TestTask.is_delete == 0,
                TestTask.project_id == source.project_id,
                TestTask.task_name == new_name,
            )
        ) or 0) > 0:
            suffix += 1
            new_name = f'{base_name}_{suffix}'[:500]
        new_task_id = uuid4().hex
        record = TestTask(
            task_id=new_task_id,
            task_name=new_name,
            task_status=1,
            task_type=source.task_type,
            task_desc=source.task_desc,
            task_cron=source.task_cron,
            env_id=source.env_id,
            agent_ids=source.agent_ids,
            error_retry_count=source.error_retry_count,
            single_exec_number=source.single_exec_number,
            create_by=user_name,
            create_time=now,
            update_by=user_name,
            update_time=now,
            project_id=source.project_id,
            is_delete=0,
            case_count=source.case_count,
            task_source=source.task_source,
            xxl_job_id=None,
            schedule_status=0,
            fail_reason=None,
        )
        db.add(record)
        relations = (await db.scalars(
            select(TestTaskExecSet).where(TestTaskExecSet.task_id == task_id).order_by(TestTaskExecSet.sort)
        )).all()
        for relation in relations:
            db.add(TestTaskExecSet(
                id=uuid4().hex,
                task_id=new_task_id,
                set_id=relation.set_id,
                sort=relation.sort,
                create_time=now,
            ))
        try:
            await db.commit()
        except Exception:
            await db.rollback()
            raise
        return {'taskId': new_task_id, 'taskName': new_name}

    @classmethod
    async def records(cls, db: AsyncSession, task_id: str) -> list[dict]:
        rows = (await db.scalars(
            select(TaskRunRecord)
            .where(TaskRunRecord.task_id == task_id, TaskRunRecord.is_delete == 0)
            .order_by(TaskRunRecord.create_time.desc())
            .limit(50)
        )).all()
        return [{
            'recordId': row.record_id,
            'taskId': row.task_id,
            'envId': row.env_id,
            'agentIds': row.agent_ids,
            'taskStatus': row.task_status,
            'startTime': row.start_time,
            'endTime': row.end_time,
            'costTime': row.cost_time or 0,
            'caseCount': row.case_count or 0,
            'errorRetryCount': row.error_retry_count,
            'singleExecNumber': row.single_exec_number,
            'createBy': row.create_by,
            'createTime': row.create_time,
            'failReason': row.fail_reason,
        } for row in rows]

    @classmethod
    async def exec_set_list(
        cls,
        db: AsyncSession,
        page_num: int,
        page_size: int,
        set_name: str | None = None,
        project_id: str | None = None,
    ) -> dict:
        stmt = select(TestSet).where(TestSet.is_delete == 0)
        if set_name:
            stmt = stmt.where(TestSet.ts_name.like(f'%{set_name}%'))
        if project_id:
            stmt = stmt.where(TestSet.ts_prj_sid == project_id)
        total = (await db.scalar(select(func.count()).select_from(stmt.subquery()))) or 0
        rows = (await db.scalars(
            stmt.order_by(TestSet.create_time.desc()).offset((page_num - 1) * page_size).limit(page_size)
        )).all()
        return {
            'rows': [{
                'setId': row.ts_sid,
                'setName': row.ts_name,
                'setDesc': row.ts_desc,
                'setLevel': row.ts_level,
                'caseCount': row.ts_case_count or 0,
                'createBy': row.create_by,
                'createTime': row.create_time,
                'updateTime': row.update_time,
                'projectId': row.ts_prj_sid,
            } for row in rows],
            'total': total,
            'pageNum': page_num,
            'pageSize': page_size,
        }

    @staticmethod
    async def _resolve_record(db: AsyncSession, record_id: str | None = None, task_id: str | None = None) -> TaskRunRecord | None:
        if record_id:
            return await db.get(TaskRunRecord, record_id)
        if task_id:
            return await db.scalar(
                select(TaskRunRecord)
                .where(TaskRunRecord.task_id == task_id, TaskRunRecord.is_delete == 0)
                .order_by(TaskRunRecord.create_time.desc())
                .limit(1)
            )
        return None

    @staticmethod
    async def _result_counts(db: AsyncSession, record_id: str) -> dict:
        rows = (await db.execute(
            select(TaskExecCaseResult.result_status, func.count())
            .where(TaskExecCaseResult.record_id == record_id, TaskExecCaseResult.is_delete == 0)
            .group_by(TaskExecCaseResult.result_status)
        )).all()
        counts = {1: 0, 2: 0, 3: 0, 4: 0}
        for status, count in rows:
            counts[int(status)] = count
        counts['total'] = sum(counts.values())
        return counts

    @classmethod
    async def monitor_overview(cls, db: AsyncSession, record_id: str | None = None, task_id: str | None = None) -> dict:
        record = await cls._resolve_record(db, record_id, task_id)
        task = None
        if record:
            task = await db.get(TestTask, record.task_id)
        elif task_id:
            task = await db.get(TestTask, task_id)
        if not record:
            return {
                'recordId': None,
                'taskId': task.task_id if task else task_id,
                'taskName': task.task_name if task else '',
                'taskStatus': task.task_status if task else 1,
                'totalCase': task.case_count if task else 0,
                'runningCount': 0,
                'pendingCount': 0,
                'successCount': 0,
                'failCount': 0,
                'errorCount': 0,
                'avgStepCost': 0,
                'avgCaseCost': 0,
                'elapsedSeconds': 0,
                'elapsedText': cls._format_duration(0),
                'remainingSeconds': 0,
                'remainingText': cls._format_duration(0),
                'finishRate': 0,
            }
        counts = await cls._result_counts(db, record.record_id)
        avg_step = (await db.scalar(
            select(func.avg(TaskExecStepResult.cost_time)).where(TaskExecStepResult.record_id == record.record_id)
        )) or 0
        avg_case = (await db.scalar(
            select(func.avg(TaskExecCaseResult.cost_time)).where(TaskExecCaseResult.record_id == record.record_id)
        )) or 0
        start_time = record.start_time or record.create_time or datetime.now()
        end_time = record.end_time or datetime.now()
        elapsed = int(max(0, (end_time - start_time).total_seconds()))
        if record.task_status == 3 and record.cost_time:
            elapsed = record.cost_time
        total_case = counts['total'] or (record.case_count or 0)
        pending = counts[4] if counts['total'] else 0
        remaining = 0 if record.task_status == 3 else int(pending * avg_case)
        finished = counts[1] + counts[2] + counts[3]
        finish_rate = round(finished * 100 / total_case, 1) if total_case else 0
        return {
            'recordId': record.record_id,
            'taskId': record.task_id,
            'taskName': task.task_name if task else '',
            'taskStatus': record.task_status,
            'totalCase': total_case,
            'runningCount': 0,
            'pendingCount': pending,
            'successCount': counts[1],
            'failCount': counts[2],
            'errorCount': counts[3],
            'avgStepCost': round(float(avg_step), 1),
            'avgCaseCost': round(float(avg_case), 1),
            'elapsedSeconds': elapsed,
            'elapsedText': cls._format_duration(elapsed),
            'remainingSeconds': remaining,
            'remainingText': cls._format_duration(remaining),
            'finishRate': finish_rate,
        }

    @classmethod
    async def monitor_efficiency(cls, db: AsyncSession, record_id: str) -> list[dict]:
        rows = (await db.scalars(
            select(TaskExecCaseResult.end_time)
            .where(TaskExecCaseResult.record_id == record_id, TaskExecCaseResult.is_delete == 0, TaskExecCaseResult.end_time.is_not(None))
            .order_by(TaskExecCaseResult.end_time)
        )).all()
        buckets: dict[str, int] = {}
        for end_time in rows:
            key = end_time.strftime('%H:%M')
            buckets[key] = buckets.get(key, 0) + 1
        return [{'time': key, 'count': count} for key, count in sorted(buckets.items())]

    @classmethod
    async def monitor_result_distribution(cls, db: AsyncSession, record_id: str) -> dict:
        counts = await cls._result_counts(db, record_id)
        total = counts['total']
        return {
            'success': counts[1],
            'fail': counts[2],
            'error': counts[3],
            'pending': counts[4],
            'total': total,
            'successRate': round(counts[1] * 100 / total, 1) if total else 0,
        }

    @classmethod
    async def monitor_agent_resources(cls, db: AsyncSession, record_id: str | None = None, task_id: str | None = None) -> dict:
        record = await cls._resolve_record(db, record_id, task_id)
        if not record:
            return {'agents': [], 'placeholder': True}
        agents = []
        for agent_id in [item for item in (record.agent_ids or '').split(',') if item]:
            agents.append({
                'agentId': agent_id,
                'name': f'{agent_id}执行机',
                'online': True,
                'cpuPercent': 0,
                'memoryPercent': 0,
                'placeholder': True,
            })
        return {'agents': agents, 'placeholder': True}

    @classmethod
    async def monitor_set_distribution(cls, db: AsyncSession, record_id: str) -> list[dict]:
        set_results = (await db.scalars(
            select(TaskExecSetResult).where(TaskExecSetResult.record_id == record_id, TaskExecSetResult.is_delete == 0).order_by(TaskExecSetResult.sort)
        )).all()
        set_ids = [row.set_id for row in set_results if row.set_id]
        names = {}
        if set_ids:
            names = {
                row.ts_sid: row.ts_name
                for row in (await db.scalars(select(TestSet).where(TestSet.ts_sid.in_(set_ids)))).all()
            }
        result = []
        for set_result in set_results:
            counts = {1: 0, 2: 0, 3: 0, 4: 0}
            rows = (await db.execute(
                select(TaskExecCaseResult.result_status, func.count())
                .where(TaskExecCaseResult.record_id == record_id, TaskExecCaseResult.set_id == set_result.set_id, TaskExecCaseResult.is_delete == 0)
                .group_by(TaskExecCaseResult.result_status)
            )).all()
            for status, count in rows:
                counts[int(status)] = count
            result.append({
                'setId': set_result.set_id,
                'setName': names.get(set_result.set_id, set_result.set_id),
                'caseNum': set_result.case_num or 0,
                'status': set_result.status,
                'success': counts[1],
                'fail': counts[2],
                'error': counts[3],
                'pending': counts[4],
            })
        return result

    @classmethod
    async def monitor_alarms(cls, db: AsyncSession, record_id: str) -> list[dict]:
        rows = (await db.scalars(
            select(TaskAlarm).where(TaskAlarm.record_id == record_id, TaskAlarm.is_delete == 0).order_by(TaskAlarm.create_time.desc())
        )).all()
        return [
            {'id': row.id, 'recordId': row.record_id, 'alarmInfo': row.alarm_info, 'createTime': row.create_time}
            for row in rows
        ]

    @classmethod
    async def monitor_case_results(
        cls,
        db: AsyncSession,
        record_id: str,
        result_status: int | None,
        page_num: int,
        page_size: int,
    ) -> dict:
        stmt = select(TaskExecCaseResult).where(TaskExecCaseResult.record_id == record_id, TaskExecCaseResult.is_delete == 0)
        if result_status is not None:
            stmt = stmt.where(TaskExecCaseResult.result_status == result_status)
        total = (await db.scalar(select(func.count()).select_from(stmt.subquery()))) or 0
        rows = (await db.scalars(
            stmt.order_by(TaskExecCaseResult.end_time.desc(), TaskExecCaseResult.id.desc())
            .offset((page_num - 1) * page_size)
            .limit(page_size)
        )).all()
        return {
            'rows': [{
                'id': row.id,
                'recordId': row.record_id,
                'setId': row.set_id,
                'caseId': row.case_id,
                'caseName': row.case_name,
                'resultStatus': row.result_status,
                'startTime': row.start_time,
                'endTime': row.end_time,
                'costTime': row.cost_time or 0,
                'agentId': row.agent_id,
                'agentAddress': row.agent_address,
                'resultMessage': row.result_message,
            } for row in rows],
            'total': total,
            'pageNum': page_num,
            'pageSize': page_size,
        }

    @classmethod
    async def monitor_logs(cls, db: AsyncSession, record_id: str) -> list[dict]:
        rows = (await db.scalars(
            select(TaskExecCaseResult)
            .where(TaskExecCaseResult.record_id == record_id, TaskExecCaseResult.is_delete == 0, TaskExecCaseResult.result_message.is_not(None))
            .order_by(TaskExecCaseResult.update_time.desc())
            .limit(200)
        )).all()
        return [
            {
                'time': row.update_time or row.end_time or row.create_time,
                'caseId': row.case_id,
                'caseName': row.case_name,
                'message': row.result_message,
            }
            for row in rows
            if row.result_message
        ]

    @classmethod
    async def execution_detail(cls, db: AsyncSession, record_id: str) -> dict:
        record = await db.get(TaskRunRecord, record_id)
        if not record or record.is_delete == 1:
            raise ServiceException(message='执行记录不存在')
        task = await db.get(TestTask, record.task_id)
        counts = await cls._result_counts(db, record_id)
        total_case = counts['total'] or (record.case_count or 0)
        executed = counts[1] + counts[2] + counts[3]
        pending = counts[4] if counts['total'] else max(0, total_case - executed)
        start_time = record.start_time or record.create_time
        end_time = record.end_time
        elapsed = record.cost_time or 0
        if not elapsed and start_time:
            elapsed = int(max(0, ((end_time or datetime.now()) - start_time).total_seconds()))
        progress = round(executed * 100 / total_case, 0) if total_case else 0
        return {
            'recordId': record.record_id,
            'taskId': record.task_id,
            'taskName': task.task_name if task else '',
            'taskStatus': record.task_status,
            'envId': record.env_id,
            'agentIds': record.agent_ids or '',
            'errorRetryCount': record.error_retry_count,
            'singleExecNumber': record.single_exec_number,
            'startTime': start_time,
            'endTime': end_time,
            'costTime': elapsed,
            'costTimeText': cls._format_duration(elapsed),
            'totalCase': total_case,
            'executedCount': executed,
            'pendingCount': pending,
            'successCount': counts[1],
            'failCount': counts[2],
            'errorCount': counts[3],
            'progress': int(progress),
            'createBy': record.create_by,
            'createTime': record.create_time,
        }

    @classmethod
    async def execution_case_list(
        cls,
        db: AsyncSession,
        record_id: str,
        case_name: str | None = None,
        set_id: str | None = None,
        result_status: int | None = None,
        agent: str | None = None,
        page_num: int = 1,
        page_size: int = 15,
    ) -> dict:
        stmt = select(TaskExecCaseResult).where(
            TaskExecCaseResult.record_id == record_id,
            TaskExecCaseResult.is_delete == 0,
        )
        if case_name:
            stmt = stmt.where(TaskExecCaseResult.case_name.like(f'%{case_name}%'))
        if set_id:
            stmt = stmt.where(TaskExecCaseResult.set_id == set_id)
        if result_status is not None:
            stmt = stmt.where(TaskExecCaseResult.result_status == result_status)
        if agent:
            stmt = stmt.where(
                TaskExecCaseResult.agent_address.like(f'%{agent}%')
                | TaskExecCaseResult.agent_id.like(f'%{agent}%')
            )
        total = (await db.scalar(select(func.count()).select_from(stmt.subquery()))) or 0
        rows = (await db.scalars(
            stmt.order_by(TaskExecCaseResult.end_time.desc(), TaskExecCaseResult.id.desc())
            .offset((page_num - 1) * page_size)
            .limit(page_size)
        )).all()
        set_ids = {row.set_id for row in rows if row.set_id}
        set_names: dict[str, str] = {}
        if set_ids:
            set_names = {
                row.ts_sid: row.ts_name
                for row in (await db.scalars(select(TestSet).where(TestSet.ts_sid.in_(set_ids)))).all()
            }
        case_ids = [row.case_id for row in rows if row.case_id]
        step_stats: dict[str, tuple[int, int]] = {}
        if case_ids:
            step_rows = (await db.execute(
                select(TaskExecStepResult.case_id, TaskExecStepResult.result_status, func.count())
                .where(
                    TaskExecStepResult.record_id == record_id,
                    TaskExecStepResult.case_id.in_(case_ids),
                    TaskExecStepResult.is_delete == 0,
                )
                .group_by(TaskExecStepResult.case_id, TaskExecStepResult.result_status)
            )).all()
            for case_id, status, count in step_rows:
                total_steps, done_steps = step_stats.get(case_id, (0, 0))
                total_steps += count
                if int(status) in (1, 2, 3):
                    done_steps += count
                step_stats[case_id] = (total_steps, done_steps)
        result_rows = []
        for row in rows:
            total_steps, done_steps = step_stats.get(row.case_id, (0, 0))
            result_rows.append({
                'id': row.id,
                'recordId': row.record_id,
                'taskId': row.task_id,
                'setId': row.set_id,
                'setName': set_names.get(row.set_id, row.set_id or ''),
                'caseId': row.case_id,
                'caseName': row.case_name,
                'agentId': row.agent_id,
                'agentAddress': row.agent_address,
                'resultStatus': row.result_status,
                'startTime': row.start_time,
                'endTime': row.end_time,
                'costTime': row.cost_time or 0,
                'resultMessage': row.result_message,
                'stepTotal': total_steps,
                'stepDone': done_steps,
                'stepProgress': round(done_steps * 100 / total_steps) if total_steps else 0,
            })
        return {
            'rows': result_rows,
            'total': total,
            'pageNum': page_num,
            'pageSize': page_size,
        }

    @classmethod
    async def execution_case_steps(cls, db: AsyncSession, record_id: str, case_id: str | None) -> dict:
        case_query = select(TaskExecCaseResult).where(
            TaskExecCaseResult.record_id == record_id,
            TaskExecCaseResult.is_delete == 0,
        )
        if case_id:
            case_query = case_query.where(TaskExecCaseResult.case_id == case_id)
        case_row = await db.scalar(case_query.order_by(TaskExecCaseResult.id.desc()).limit(1))
        if not case_row:
            raise ServiceException(message='用例执行结果不存在')
        steps = (await db.scalars(
            select(TaskExecStepResult)
            .where(
                TaskExecStepResult.record_id == record_id,
                TaskExecStepResult.case_id == case_row.case_id,
                TaskExecStepResult.is_delete == 0,
            )
            .order_by(TaskExecStepResult.step_sort, TaskExecStepResult.action_sort, TaskExecStepResult.id)
        )).all()
        step_type_labels = {210901: '函数', 210902: '条件', 210903: '循环', 210904: '断言'}
        return {
            'caseId': case_row.case_id,
            'caseName': case_row.case_name,
            'resultMessage': case_row.result_message,
            'steps': [{
                'id': row.id,
                'stepId': row.step_id,
                'stepSort': row.step_sort,
                'stepNo': f'S{int(row.step_sort or 0):02d}' if row.step_sort else '',
                'stepName': row.step_name,
                'stepType': row.step_type,
                'stepTypeLabel': step_type_labels.get(int(row.step_type or 0), '步骤'),
                'resultStatus': row.result_status,
                'costTime': row.cost_time or 0,
                'agentAddress': row.agent_address,
                'resultMessage': row.result_message,
                'failPageData': row.fail_page_data,
                'startTime': row.start_time,
                'endTime': row.end_time,
                'paramIn': '',
                'paramOut': '',
                'assertion': '',
                'expectResult': '',
                'actualResult': '',
            } for row in steps],
        }

    @classmethod
    async def execution_step_log(cls, db: AsyncSession, step_id: str) -> dict:
        row = await db.get(TaskExecStepResult, step_id)
        if not row:
            row = await db.scalar(select(TaskExecStepResult).where(TaskExecStepResult.step_id == step_id).limit(1))
        if not row or row.is_delete == 1:
            raise ServiceException(message='步骤不存在')
        return {
            'id': row.id,
            'stepId': row.step_id,
            'stepName': row.step_name,
            'resultStatus': row.result_status,
            'resultMessage': row.result_message or '',
            'failPageData': row.fail_page_data or '',
            'agentAddress': row.agent_address,
            'startTime': row.start_time,
            'endTime': row.end_time,
        }

    @classmethod
    async def execution_config(cls, db: AsyncSession, record_id: str) -> dict:
        record = await db.get(TaskRunRecord, record_id)
        if not record or record.is_delete == 1:
            raise ServiceException(message='执行记录不存在')
        task = await db.get(TestTask, record.task_id)
        return {
            'recordId': record.record_id,
            'taskId': record.task_id,
            'taskName': task.task_name if task else '',
            'envId': record.env_id,
            'agentIds': record.agent_ids or '',
            'singleExecNumber': record.single_exec_number,
            'errorRetryCount': record.error_retry_count,
            'timeOut': record.time_out,
            'taskSource': record.task_source,
            'runType': record.run_type,
            'createBy': record.create_by,
            'createTime': record.create_time,
        }

    @classmethod
    async def rerun_execution(cls, db: AsyncSession, record_id: str, user: CurrentUserModel | None) -> dict:
        source = await db.get(TaskRunRecord, record_id)
        if not source or source.is_delete == 1:
            raise ServiceException(message='执行记录不存在')
        task = await db.get(TestTask, source.task_id)
        if not task or task.is_delete == 1:
            raise ServiceException(message='任务不存在')
        new_record_id = uuid4().hex
        now = datetime.now()
        new_record = TaskRunRecord(
            record_id=new_record_id,
            task_id=source.task_id,
            project_id=source.project_id,
            env_id=source.env_id,
            error_retry_count=source.error_retry_count,
            agent_ids=source.agent_ids,
            single_exec_number=source.single_exec_number,
            task_source=source.task_source,
            task_status=1,
            time_out=source.time_out,
            create_time=now,
            create_by=cls._user_name(user),
            case_count=source.case_count,
            run_type='rerun',
            is_delete=0,
        )
        db.add(new_record)
        set_results = (await db.scalars(
            select(TaskExecSetResult).where(TaskExecSetResult.record_id == record_id, TaskExecSetResult.is_delete == 0)
        )).all()
        for index, item in enumerate(set_results, start=1):
            db.add(TaskExecSetResult(
                tsr_id=uuid4().hex,
                record_id=new_record_id,
                sort=item.sort or index,
                time_out=item.time_out,
                status=1,
                case_num=item.case_num,
                set_id=item.set_id,
                task_id=item.task_id or source.task_id,
                has_ui_case=item.has_ui_case,
                is_delete=0,
            ))
        task.task_status = 1
        task.update_by = cls._user_name(user)
        task.update_time = now
        await db.commit()
        return {'recordId': new_record_id}

    @classmethod
    async def update_execution_status(cls, db: AsyncSession, record_id: str, task_status: int, user: CurrentUserModel | None) -> None:
        if task_status not in (1, 2, 3, 4):
            raise ServiceException(message='任务状态不正确')
        record = await db.get(TaskRunRecord, record_id)
        if not record or record.is_delete == 1:
            raise ServiceException(message='执行记录不存在')
        now = datetime.now()
        record.task_status = task_status
        if task_status == 4:
            record.paused_time = now
        elif task_status == 2:
            record.recover_time = now
            if not record.start_time:
                record.start_time = now
        elif task_status == 3:
            record.end_time = now
            if record.start_time:
                record.cost_time = int((now - record.start_time).total_seconds())
        task = await db.get(TestTask, record.task_id)
        if task:
            task.task_status = task_status
            task.update_by = cls._user_name(user)
            task.update_time = now
        await db.commit()

    @classmethod
    async def history_list(
        cls,
        db: AsyncSession,
        env_id: str | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
        page_num: int = 1,
        page_size: int = 15,
    ) -> dict:
        stmt = select(TaskRunRecord).where(TaskRunRecord.is_delete == 0)
        if env_id:
            stmt = stmt.where(TaskRunRecord.env_id.like(f'%{env_id}%'))
        if start_time:
            try:
                stmt = stmt.where(TaskRunRecord.start_time >= datetime.strptime(start_time[:10], '%Y-%m-%d'))
            except ValueError:
                pass
        if end_time:
            try:
                end_dt = datetime.strptime(end_time[:10], '%Y-%m-%d')
                if len(end_time) <= 10:
                    end_dt = end_dt.replace(hour=23, minute=59, second=59)
                stmt = stmt.where(TaskRunRecord.start_time <= end_dt)
            except ValueError:
                pass
        total = (await db.scalar(select(func.count()).select_from(stmt.subquery()))) or 0
        records = (await db.scalars(
            stmt.order_by(TaskRunRecord.start_time.desc(), TaskRunRecord.create_time.desc())
            .offset((page_num - 1) * page_size)
            .limit(page_size)
        )).all()
        task_ids = list({row.task_id for row in records})
        task_names = {}
        if task_ids:
            task_names = {
                row.task_id: row.task_name
                for row in (await db.scalars(select(TestTask).where(TestTask.task_id.in_(task_ids)))).all()
            }
        record_ids = [row.record_id for row in records]
        set_counts: dict[str, int] = {}
        case_stats: dict[str, dict] = {
            rid: {'total': 0, 'success': 0, 'fail': 0, 'error': 0} for rid in record_ids
        }
        if record_ids:
            set_rows = (await db.execute(
                select(TaskExecSetResult.record_id, func.count())
                .where(TaskExecSetResult.record_id.in_(record_ids), TaskExecSetResult.is_delete == 0)
                .group_by(TaskExecSetResult.record_id)
            )).all()
            set_counts = dict(set_rows)
            case_rows = (await db.execute(
                select(TaskExecCaseResult.record_id, TaskExecCaseResult.result_status, func.count())
                .where(TaskExecCaseResult.record_id.in_(record_ids), TaskExecCaseResult.is_delete == 0)
                .group_by(TaskExecCaseResult.record_id, TaskExecCaseResult.result_status)
            )).all()
            key_map = {1: 'success', 2: 'fail', 3: 'error'}
            for rid, status, count in case_rows:
                case_stats[rid]['total'] += count
                if int(status) in key_map:
                    case_stats[rid][key_map[int(status)]] += count
        result_rows = []
        for row in records:
            stats = case_stats.get(row.record_id, {'total': 0, 'success': 0, 'fail': 0, 'error': 0})
            agent_count = len([item for item in (row.agent_ids or '').split(',') if item.strip()])
            result_rows.append({
                'recordId': row.record_id,
                'taskId': row.task_id,
                'taskName': task_names.get(row.task_id, row.task_id),
                'startTime': row.start_time,
                'endTime': row.end_time,
                'envId': row.env_id,
                'agentIds': row.agent_ids or '',
                'agentCount': agent_count,
                'costTime': row.cost_time or 0,
                'taskStatus': row.task_status,
                'setCount': set_counts.get(row.record_id, 0),
                'caseCount': row.case_count or stats['total'],
                'successCount': stats['success'],
                'failCount': stats['fail'],
                'errorCount': stats['error'],
                'createTime': row.create_time,
                'createBy': row.create_by,
            })
        return {
            'rows': result_rows,
            'total': total,
            'pageNum': page_num,
            'pageSize': page_size,
        }

    @classmethod
    async def delete_history(cls, db: AsyncSession, record_ids: list[str], user: CurrentUserModel | None) -> int:
        ids = [item.strip() for item in record_ids if item and item.strip()]
        if not ids:
            return 0
        await db.execute(update(TaskRunRecord).where(TaskRunRecord.record_id.in_(ids)).values(is_delete=1))
        await db.execute(update(TaskExecSetResult).where(TaskExecSetResult.record_id.in_(ids)).values(is_delete=1))
        await db.execute(update(TaskExecCaseResult).where(TaskExecCaseResult.record_id.in_(ids)).values(is_delete=1))
        await db.execute(update(TaskExecStepResult).where(TaskExecStepResult.record_id.in_(ids)).values(is_delete=1))
        await db.execute(update(TaskAlarm).where(TaskAlarm.record_id.in_(ids)).values(is_delete=1))
        await db.commit()
        return len(ids)
