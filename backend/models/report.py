from datetime import datetime

from . import Base
from sqlalchemy.orm import mapped_column, Mapped
from sqlalchemy import Integer, String, DateTime, SmallInteger, ForeignKey, CheckConstraint, Index, func


class Report(Base):
    """举报表。

    target_type：'product' 举报商品 / 'user' 举报用户，target_id 对应被举报对象 id。
    status：0 待处理 / 1 已处理 / 2 已驳回。
    被举报对象是多态的（商品或用户），故 target_id 不设外键，与 admin_logs 的做法一致。
    """
    __tablename__ = 'reports'
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reporter_id: Mapped[int] = mapped_column(ForeignKey('users.id'))
    target_type: Mapped[str] = mapped_column(String(10))
    target_id: Mapped[int] = mapped_column(Integer)
    reason: Mapped[str] = mapped_column(String(50))
    detail: Mapped[str | None] = mapped_column(String(255), default=None)
    status: Mapped[int] = mapped_column(SmallInteger, default=0, server_default='0')
    handled_by: Mapped[int | None] = mapped_column(ForeignKey('users.id'), default=None)
    handled_at: Mapped[datetime | None] = mapped_column(DateTime, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    __table_args__ = (
        CheckConstraint("target_type IN ('product', 'user')", name='chk_reports_target_type'),
        CheckConstraint('status IN (0, 1, 2)', name='chk_reports_status'),
        Index('idx_reports_status', 'status', 'created_at'),
        Index('idx_reports_reporter', 'reporter_id'),
        Index('idx_reports_target', 'target_type', 'target_id'),
    )
