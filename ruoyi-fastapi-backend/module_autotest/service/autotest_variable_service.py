from datetime import datetime
from uuid import uuid4

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_autotest.entity.do.autotest_variable_do import Variable, VariableTree
from module_autotest.entity.vo.autotest_variable_vo import VariableModel, VariableTreeModel


class AutoTestVariableService:
    @staticmethod
    def _user_name(user: CurrentUserModel | None) -> str:
        return user.user.user_name if user and getattr(user, 'user', None) else 'admin'

    @staticmethod
    async def _tree_map(db: AsyncSession, project_id: str | None = None) -> dict[str, VariableTree]:
        stmt = select(VariableTree)
        if project_id:
            stmt = stmt.where(VariableTree.project_id == project_id)
        rows = (await db.scalars(stmt)).all()
        return {row.id: row for row in rows}

    @staticmethod
    def _node_path(node_id: str | None, nodes: dict[str, VariableTree]) -> str:
        names: list[str] = []
        current = nodes.get(node_id or '')
        visited: set[str] = set()
        while current and current.id not in visited:
            visited.add(current.id)
            names.append(current.name or current.id)
            current = nodes.get(current.parent_id or '')
        return ' / '.join(reversed(names)) if names else ''

    @staticmethod
    def _filter_tree(nodes: list[dict], keyword: str | None) -> list[dict]:
        if not keyword:
            return nodes
        lower = keyword.lower()
        result = []
        for node in nodes:
            children = AutoTestVariableService._filter_tree(node.get('children') or [], keyword)
            if lower in (node.get('name') or '').lower() or children:
                copied = {**node, 'children': children}
                result.append(copied)
        return result

    @classmethod
    async def tree(cls, db: AsyncSession, project_id: str | None = None, name: str | None = None) -> list[dict]:
        stmt = select(VariableTree)
        if project_id:
            stmt = stmt.where(VariableTree.project_id == project_id)
        node_rows = (await db.scalars(stmt)).all()
        if not node_rows:
            return []
        count_rows = (await db.execute(
            select(Variable.var_node, func.count())
            .where(Variable.is_delete == 0)
            .group_by(Variable.var_node)
        )).all()
        direct_counts = dict(count_rows)
        node_map: dict[str, dict] = {}
        for row in node_rows:
            node_map[row.id] = {
                'id': row.id,
                'parentId': row.parent_id,
                'name': row.name,
                'projectId': row.project_id,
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
        return cls._filter_tree(roots, name)

    @classmethod
    async def add_tree(cls, db: AsyncSession, data: VariableTreeModel, user: CurrentUserModel | None) -> dict:
        name = (data.name or '').strip()
        if not name:
            raise ServiceException(message='目录名称不能为空')
        project_id = data.project_id
        parent = None
        if data.parent_id:
            parent = await db.get(VariableTree, data.parent_id)
            if not parent:
                raise ServiceException(message='父目录不存在')
            project_id = project_id or parent.project_id
        project_id = project_id or '517'
        duplicate = await db.scalar(
            select(func.count()).select_from(VariableTree).where(
                VariableTree.name == name,
                VariableTree.project_id == project_id,
                VariableTree.parent_id == data.parent_id if data.parent_id else VariableTree.parent_id.is_(None),
            )
        )
        if duplicate:
            raise ServiceException(message='同一层级下存在同名目录')
        user_name = cls._user_name(user)
        now = datetime.now()
        node_id = data.id or uuid4().hex
        db.add(VariableTree(
            id=node_id,
            parent_id=data.parent_id or None,
            name=name,
            project_id=project_id,
            create_time=now,
            update_time=now,
            create_by=user_name,
            update_by=user_name,
        ))
        await db.commit()
        return {'id': node_id}

    @classmethod
    async def update_tree(cls, db: AsyncSession, data: VariableTreeModel, user: CurrentUserModel | None) -> dict:
        if not data.id:
            raise ServiceException(message='目录ID不能为空')
        node = await db.get(VariableTree, data.id)
        if not node:
            raise ServiceException(message='目录不存在')
        name = (data.name or '').strip()
        if not name:
            raise ServiceException(message='目录名称不能为空')
        duplicate = await db.scalar(
            select(func.count()).select_from(VariableTree).where(
                VariableTree.id != node.id,
                VariableTree.name == name,
                VariableTree.project_id == node.project_id,
                VariableTree.parent_id == node.parent_id if node.parent_id else VariableTree.parent_id.is_(None),
            )
        )
        if duplicate:
            raise ServiceException(message='同一层级下存在同名目录')
        node.name = name
        node.update_by = cls._user_name(user)
        node.update_time = datetime.now()
        node_id = node.id
        await db.commit()
        return {'id': node_id}

    @classmethod
    async def delete_tree(cls, db: AsyncSession, node_id: str, user: CurrentUserModel | None) -> None:
        node = await db.get(VariableTree, node_id)
        if not node:
            raise ServiceException(message='目录不存在')
        child_count = await db.scalar(
            select(func.count()).select_from(VariableTree).where(VariableTree.parent_id == node_id)
        )
        if child_count:
            raise ServiceException(message='目录下存在子目录，请先删除子目录')
        variable_count = await db.scalar(
            select(func.count()).select_from(Variable).where(Variable.var_node == node_id, Variable.is_delete == 0)
        )
        if variable_count:
            raise ServiceException(message='目录下存在变量，无法删除')
        await db.execute(delete(VariableTree).where(VariableTree.id == node_id))
        await db.commit()

    @staticmethod
    def _to_variable_dict(row: Variable, nodes: dict[str, VariableTree]) -> dict:
        return {
            'varId': row.var_id,
            'varNode': row.var_node,
            'varName': row.var_name,
            'varValue': row.var_value,
            'varDesc': row.var_desc,
            'varType': row.var_type or 'String',
            'projectId': row.project_id,
            'createBy': row.create_by,
            'createTime': row.create_time,
            'updateBy': row.update_by,
            'updateTime': row.update_time,
            'varPath': AutoTestVariableService._node_path(row.var_node, nodes),
        }

    @classmethod
    async def page_list(
        cls,
        db: AsyncSession,
        page_num: int,
        page_size: int,
        var_node: str | None = None,
        var_name: str | None = None,
        project_id: str | None = None,
    ) -> dict:
        nodes = await cls._tree_map(db, project_id)
        stmt = select(Variable).where(Variable.is_delete == 0)
        if project_id:
            stmt = stmt.where(Variable.project_id == project_id)
        if var_name:
            stmt = stmt.where(Variable.var_name.like(f'%{var_name}%'))
        if var_node:
            all_nodes = (await db.scalars(select(VariableTree))).all()
            node_ids = {var_node}
            changed = True
            while changed:
                changed = False
                for node in all_nodes:
                    if node.parent_id in node_ids and node.id not in node_ids:
                        node_ids.add(node.id)
                        changed = True
            stmt = stmt.where(Variable.var_node.in_(node_ids))
        total = (await db.scalar(select(func.count()).select_from(stmt.subquery()))) or 0
        rows = (await db.scalars(
            stmt.order_by(Variable.update_time.desc(), Variable.var_id.desc())
            .offset((page_num - 1) * page_size)
            .limit(page_size)
        )).all()
        return {
            'rows': [cls._to_variable_dict(row, nodes) for row in rows],
            'total': total,
            'pageNum': page_num,
            'pageSize': page_size,
        }

    @classmethod
    async def detail(cls, db: AsyncSession, var_id: str) -> dict:
        row = await db.get(Variable, var_id)
        if not row or row.is_delete == 1:
            raise ServiceException(message='变量不存在')
        nodes = await cls._tree_map(db)
        return cls._to_variable_dict(row, nodes)

    @staticmethod
    async def _validate_variable(db: AsyncSession, data: VariableModel, var_id: str | None = None) -> VariableTree:
        var_name = (data.var_name or '').strip()
        if not var_name:
            raise ServiceException(message='变量名不能为空')
        if data.var_value is None or str(data.var_value) == '':
            raise ServiceException(message='变量值不能为空')
        if not data.var_node:
            raise ServiceException(message='请选择变量目录')
        node = await db.get(VariableTree, data.var_node)
        if not node:
            raise ServiceException(message='变量目录不存在')
        active_duplicate = await db.scalar(
            select(func.count()).select_from(Variable).where(
                Variable.is_delete == 0,
                Variable.var_node == data.var_node,
                Variable.var_name == var_name,
                Variable.var_id != var_id if var_id else True,
            )
        )
        if active_duplicate:
            raise ServiceException(message='同一目录下存在同名变量')
        return node

    @classmethod
    async def add(cls, db: AsyncSession, data: VariableModel, user: CurrentUserModel | None) -> dict:
        node = await cls._validate_variable(db, data)
        user_name = cls._user_name(user)
        now = datetime.now()
        var_name = (data.var_name or '').strip()
        stale = await db.scalar(
            select(Variable).where(Variable.var_node == data.var_node, Variable.var_name == var_name, Variable.is_delete == 1)
        )
        if stale:
            stale.var_id = stale.var_id
            stale.var_value = data.var_value
            stale.var_desc = data.var_desc
            stale.var_type = data.var_type or 'String'
            stale.project_id = node.project_id
            stale.is_delete = 0
            stale.update_by = user_name
            stale.update_time = now
            stale.create_by = stale.create_by or user_name
            await db.commit()
            return {'varId': stale.var_id}
        var_id = data.var_id or uuid4().hex
        db.add(Variable(
            var_id=var_id,
            var_node=data.var_node,
            var_name=var_name,
            var_value=str(data.var_value),
            var_desc=data.var_desc,
            var_type=data.var_type or 'String',
            project_id=node.project_id,
            is_delete=0,
            create_by=user_name,
            create_time=now,
            update_by=user_name,
            update_time=now,
        ))
        await db.commit()
        return {'varId': var_id}

    @classmethod
    async def update_variable(cls, db: AsyncSession, data: VariableModel, user: CurrentUserModel | None) -> dict:
        if not data.var_id:
            raise ServiceException(message='变量ID不能为空')
        row = await db.get(Variable, data.var_id)
        if not row or row.is_delete == 1:
            raise ServiceException(message='变量不存在')
        node = await cls._validate_variable(db, data, data.var_id)
        var_name = (data.var_name or '').strip()
        stale = await db.scalar(
            select(Variable).where(
                Variable.var_id != row.var_id,
                Variable.var_node == data.var_node,
                Variable.var_name == var_name,
                Variable.is_delete == 1,
            )
        )
        if stale:
            await db.execute(delete(Variable).where(Variable.var_id == stale.var_id))
        row.var_node = data.var_node
        row.var_name = var_name
        row.var_value = str(data.var_value)
        row.var_desc = data.var_desc
        row.var_type = data.var_type or 'String'
        row.project_id = node.project_id
        row.update_by = cls._user_name(user)
        row.update_time = datetime.now()
        var_id = row.var_id
        await db.commit()
        return {'varId': var_id}

    @classmethod
    async def delete_variables(cls, db: AsyncSession, ids: str, user: CurrentUserModel | None) -> int:
        var_ids = [item.strip() for item in ids.split(',') if item.strip()]
        if not var_ids:
            return 0
        await db.execute(
            update(Variable)
            .where(Variable.var_id.in_(var_ids))
            .values(is_delete=1, update_by=cls._user_name(user), update_time=datetime.now())
        )
        await db.commit()
        return len(var_ids)
