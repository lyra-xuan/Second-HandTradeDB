from sqlalchemy import select, func, or_

from models import AsyncSession
from models.user import User
from models.admin_log import AdminLog


class AdminRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_user(self, user_id: int) -> User | None:
        return await self.session.scalar(select(User).filter(User.id == user_id))

    async def update_user_status(self, user: User, status: int) -> User:
        """封禁/解封：只改 status，审计日志由 trg_users_au_log 触发器自动写入。"""
        user.status = status
        await self.session.flush()
        return user

    async def list_logs(self, page: int, page_size: int) -> tuple[int, list]:
        """管理员操作日志，按时间倒序分页。"""
        total = await self.session.scalar(select(func.count()).select_from(AdminLog))
        rows = (await self.session.execute(
            select(AdminLog)
            .order_by(AdminLog.created_at.desc(), AdminLog.id.desc())
            .offset((page - 1) * page_size).limit(page_size)
        )).scalars().all()
        return total or 0, list(rows)

    @staticmethod
    def _escape_keyword(keyword: str) -> str:
        """转义 LIKE 通配符，避免用户输入的 % / _ 改变检索语义。"""
        return keyword.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')

    async def search_users(self, keyword: str | None, page: int, page_size: int) -> tuple[int, list]:
        """管理员按学号或昵称模糊搜索用户，供封禁/解封前定位用户 ID。"""
        stmt = select(User)
        if keyword:
            pattern = f'%{self._escape_keyword(keyword)}%'
            stmt = stmt.where(or_(
                User.student_no.like(pattern, escape='\\'),
                User.nickname.like(pattern, escape='\\'),
            ))
        total = await self.session.scalar(
            select(func.count()).select_from(stmt.order_by(None).subquery())
        )
        rows = (await self.session.execute(
            stmt.order_by(User.id.asc()).offset((page - 1) * page_size).limit(page_size)
        )).scalars().all()
        return total or 0, list(rows)
