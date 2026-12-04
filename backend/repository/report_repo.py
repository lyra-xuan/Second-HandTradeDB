from datetime import datetime

from sqlalchemy import select, func, case
from sqlalchemy.orm import aliased

from models import AsyncSession
from models.report import Report
from models.product import Product
from models.user import User
from schemas.report import ReportCreateIn


class ReportRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, reporter_id: int, data: ReportCreateIn) -> Report:
        """举报商品或用户；同一举报人对同一对象的待处理举报只允许一条。"""
        if data.target_type == 'product':
            target = await self.session.get(Product, data.target_id)
            if target is None:
                raise ValueError('被举报的商品不存在！')
        else:
            target = await self.session.get(User, data.target_id)
            if target is None:
                raise ValueError('被举报的用户不存在！')
            if data.target_id == reporter_id:
                raise ValueError('不能举报自己！')

        pending = await self.session.scalar(
            select(func.count()).select_from(Report).where(
                Report.reporter_id == reporter_id,
                Report.target_type == data.target_type,
                Report.target_id == data.target_id,
                Report.status == 0,
            )
        )
        if pending:
            raise ValueError('你已举报过该对象，请等待处理！')

        report = Report(
            reporter_id=reporter_id,
            target_type=data.target_type,
            target_id=data.target_id,
            reason=data.reason,
            detail=data.detail,
            status=0,
        )
        self.session.add(report)
        await self.session.flush()
        return report

    async def get_by_id(self, report_id: int) -> Report | None:
        return await self.session.scalar(select(Report).filter(Report.id == report_id))

    def _report_select(self):
        """连出举报人昵称；被举报对象名用标量子查询按类型取商品标题或用户昵称。"""
        reporter = aliased(User)
        product_title = (
            select(Product.title).where(Product.id == Report.target_id).scalar_subquery()
        )
        user_nickname = (
            select(User.nickname).where(User.id == Report.target_id).scalar_subquery()
        )
        target_name = case(
            (Report.target_type == 'product', product_title),
            else_=user_nickname,
        )
        return select(
            Report.id, Report.reporter_id,
            reporter.nickname.label('reporter_nickname'),
            Report.target_type, Report.target_id,
            target_name.label('target_name'),
            Report.reason, Report.detail, Report.status,
            Report.handled_by, Report.handled_at, Report.created_at,
        ).join(reporter, Report.reporter_id == reporter.id)

    async def list_rows(self, status: int | None, page: int, page_size: int) -> tuple[int, list]:
        """举报列表：默认待处理优先，再按时间倒序。"""
        stmt = self._report_select()
        count_stmt = select(func.count()).select_from(Report)
        if status is not None:
            stmt = stmt.where(Report.status == status)
            count_stmt = count_stmt.where(Report.status == status)
        total = await self.session.scalar(count_stmt)
        rows = (await self.session.execute(
            stmt.order_by(Report.status.asc(), Report.created_at.desc(), Report.id.desc())
            .offset((page - 1) * page_size).limit(page_size)
        )).all()
        return total or 0, rows

    async def handle(self, report: Report, admin_id: int, status: int) -> Report:
        """处理举报：1 已处理 / 2 已驳回；仅待处理状态可操作。"""
        if report.status != 0:
            raise ValueError('该举报已处理，请勿重复操作！')
        report.status = status
        report.handled_by = admin_id
        report.handled_at = datetime.now()
        await self.session.flush()
        return report
