from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query

from dependencies import get_session, get_current_user, get_admin_user
from models import AsyncSession
from models.user import User
from repository.report_repo import ReportRepository
from schemas import ResponseOut
from schemas.report import (
    ReportCreateIn, ReportCreateOut, ReportHandleIn,
    ReportListOut, ReportItem,
)

router = APIRouter(prefix='/reports', tags=['举报'])


@router.post('', response_model=ReportCreateOut, status_code=201)
async def create_report(
    data: ReportCreateIn,
    user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
):
    """用户举报商品或用户，供管理员在管理端查看并处理。"""
    repo = ReportRepository(session=session)
    try:
        report = await repo.create(reporter_id=user.id, data=data)
    except ValueError as e:
        raise HTTPException(400, detail=str(e))
    return ReportCreateOut(id=report.id)


@router.get('', response_model=ReportListOut)
async def list_reports(
    status: int | None = Query(default=None, ge=0, le=2, description="按状态筛选：0 待处理、1 已处理、2 已驳回"),
    page: int = Query(default=1, gt=0),
    page_size: int = Query(default=20, gt=0, le=100),
    admin: Annotated[User, Depends(get_admin_user)] = None,
    session: Annotated[AsyncSession, Depends(get_session)] = None,
):
    """管理员查看举报列表，默认待处理优先、时间倒序。"""
    total, rows = await ReportRepository(session=session).list_rows(
        status=status, page=page, page_size=page_size
    )
    return ReportListOut(
        total=total, page=page, page_size=page_size,
        items=[ReportItem(**row._mapping) for row in rows],
    )


@router.post('/{report_id}/handle', response_model=ResponseOut)
async def handle_report(
    report_id: int,
    data: ReportHandleIn,
    admin: Annotated[User, Depends(get_admin_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
):
    """管理员处理举报：标记为已处理(1)或驳回(2)。"""
    repo = ReportRepository(session=session)
    report = await repo.get_by_id(report_id)
    if report is None:
        raise HTTPException(404, detail="举报不存在！")
    try:
        await repo.handle(report, admin_id=admin.id, status=data.status)
    except ValueError as e:
        raise HTTPException(400, detail=str(e))
    return ResponseOut()
