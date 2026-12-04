from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from schemas import ResponseOut


class ReportCreateIn(BaseModel):
    target_type: Literal['product', 'user'] = Field(..., description="举报对象类型：商品或用户")
    target_id: int = Field(..., gt=0, description="被举报的商品 id 或用户 id")
    reason: str = Field(..., min_length=1, max_length=50, description="举报理由")
    detail: str | None = Field(default=None, max_length=255, description="补充说明")


class ReportCreateOut(ResponseOut):
    id: int


class ReportHandleIn(BaseModel):
    status: Literal[1, 2] = Field(..., description="处理结果：1 已处理、2 已驳回")


class ReportItem(BaseModel):
    """举报条目；target_name 为被举报商品的标题或用户的昵称。"""
    id: int
    reporter_id: int
    reporter_nickname: str
    target_type: str
    target_id: int
    target_name: str | None = None
    reason: str
    detail: str | None = None
    status: int
    handled_by: int | None = None
    handled_at: datetime | None = None
    created_at: datetime


class ReportListOut(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[ReportItem]
