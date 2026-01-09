"""
机会池API

管理用户的商机池，包括添加、删除、更新状态等
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from enum import Enum

from app.core.security import get_current_active_user

router = APIRouter(prefix="/api/opportunity-pool", tags=["机会池"])


# ==================== 数据模型 ====================

class OpportunityStatus(str, Enum):
    """商机状态"""
    NEW = "new"
    EVALUATING = "evaluating"
    PURSUING = "pursuing"
    ON_HOLD = "on_hold"
    WON = "won"
    LOST = "lost"
    ABANDONED = "abandoned"


class AddToPoolRequest(BaseModel):
    """添加到机会池请求"""
    opportunity_id: int
    notes: Optional[str] = None
    status: OpportunityStatus = OpportunityStatus.NEW


class UpdatePoolItemRequest(BaseModel):
    """更新机会池项请求"""
    status: Optional[OpportunityStatus] = None
    notes: Optional[str] = None


class PoolItem(BaseModel):
    """机会池项"""
    id: int
    opportunity_id: int
    user_id: int
    status: OpportunityStatus
    notes: Optional[str]
    match_score: float
    created_at: datetime
    updated_at: datetime
    opportunity: dict  # 商机详情


class PoolResponse(BaseModel):
    """API响应"""
    success: bool
    message: str
    data: Optional[dict] = None


# ==================== 内存数据存储（演示用）====================

# 用户的机会池
# {user_id: [{pool_item}]}
_user_pools = {}
_pool_id_counter = 1


def get_user_pool(user_id: int) -> List[dict]:
    """获取用户的机会池"""
    return _user_pools.get(user_id, [])


def add_to_user_pool(user_id: int, opportunity_id: int, notes: Optional[str], status: OpportunityStatus) -> dict:
    """添加到用户机会池"""
    global _pool_id_counter

    pool_id = _pool_id_counter
    _pool_id_counter += 1

    pool_item = {
        "id": pool_id,
        "opportunity_id": opportunity_id,
        "user_id": user_id,
        "status": status.value,
        "notes": notes,
        "match_score": 0.0,  # 可以根据AI计算
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }

    if user_id not in _user_pools:
        _user_pools[user_id] = []

    _user_pools[user_id].append(pool_item)
    return pool_item


def update_pool_item(user_id: int, pool_item_id: int, updates: dict) -> Optional[dict]:
    """更新机会池项"""
    user_pool = get_user_pool(user_id)

    for item in user_pool:
        if item["id"] == pool_item_id:
            item.update(updates)
            item["updated_at"] = datetime.utcnow()
            return item

    return None


def remove_from_pool(user_id: int, pool_item_id: int) -> bool:
    """从机会池移除"""
    user_pool = get_user_pool(user_id)

    for i, item in enumerate(user_pool):
        if item["id"] == pool_item_id:
            user_pool.pop(i)
            return True

    return False


# ==================== 全局商机数据（从main.py引入）====================

# 这里应该从主应用导入，简化版直接定义
OPPORTUNITIES_DB = {
    1: {
        "id": 1,
        "title": "北京市智慧城市建设项目（二期）",
        "region": "北京",
        "industry": "智慧城市",
        "budget": 5000000,
        "purchaser": "北京市人民政府",
        "purchaser_type": "政府",
        "deadline": "2026-02-01",
        "source": "中国政府采购网"
    },
    2: {
        "id": 2,
        "title": "上海医疗信息化升级项目",
        "region": "上海",
        "industry": "医疗信息化",
        "budget": 2800000,
        "purchaser": "上海市某公立医院",
        "purchaser_type": "事业单位",
        "deadline": "2026-01-25",
        "source": "中国政府采购网"
    },
    # ... 更多商机
}


def get_opportunity_by_id(opp_id: int) -> Optional[dict]:
    """根据ID获取商机"""
    return OPPORTUNITIES_DB.get(opp_id)


# ==================== API端点 ====================

@router.post("/add", response_model=PoolResponse)
async def add_to_pool(
    request: AddToPoolRequest,
    current_user: dict = Depends(get_current_active_user)
):
    """
    添加商机到机会池

    - **opportunity_id**: 商机ID
    - **notes**: 备注（可选）
    - **status**: 初始状态（默认：new）
    """
    # 验证商机是否存在
    opportunity = get_opportunity_by_id(request.opportunity_id)
    if not opportunity:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="商机不存在"
        )

    # 检查是否已添加
    user_pool = get_user_pool(current_user["user_id"])
    for item in user_pool:
        if item["opportunity_id"] == request.opportunity_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该商机已在机会池中"
            )

    # 添加到机会池
    pool_item = add_to_user_pool(
        user_id=current_user["user_id"],
        opportunity_id=request.opportunity_id,
        notes=request.notes,
        status=request.status
    )

    return PoolResponse(
        success=True,
        message="已添加到机会池",
        data={
            "pool_item": {
                "id": pool_item["id"],
                "status": pool_item["status"],
                "created_at": pool_item["created_at"].isoformat()
            },
            "opportunity": opportunity
        }
    )


@router.get("/", response_model=PoolResponse)
async def get_pool(
    status: Optional[OpportunityStatus] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    current_user: dict = Depends(get_current_active_user)
):
    """
    获取机会池列表

    - **status**: 按状态筛选（可选）
    - **page**: 页码
    - **page_size**: 每页数量
    """
    user_pool = get_user_pool(current_user["user_id"])

    # 状态筛选
    if status:
        user_pool = [item for item in user_pool if item["status"] == status.value]

    # 按创建时间倒序
    user_pool.sort(key=lambda x: x["created_at"], reverse=True)

    # 分页
    total = len(user_pool)
    start_idx = (page - 1) * page_size
    end_idx = start_idx + page_size
    paginated_pool = user_pool[start_idx:end_idx]

    # 获取商机详情
    pool_items = []
    for item in paginated_pool:
        opportunity = get_opportunity_by_id(item["opportunity_id"])
        if opportunity:
            pool_items.append({
                "id": item["id"],
                "opportunity_id": item["opportunity_id"],
                "status": item["status"],
                "notes": item["notes"],
                "match_score": item["match_score"],
                "created_at": item["created_at"].isoformat(),
                "updated_at": item["updated_at"].isoformat(),
                "opportunity": opportunity
            })

    return PoolResponse(
        success=True,
        message="获取机会池成功",
        data={
            "total": total,
            "page": page,
            "page_size": page_size,
            "items": pool_items
        }
    )


@router.put("/{pool_item_id}", response_model=PoolResponse)
async def update_pool_item(
    pool_item_id: int,
    request: UpdatePoolItemRequest,
    current_user: dict = Depends(get_current_active_user)
):
    """
    更新机会池项

    - **status**: 新状态（可选）
    - **notes**: 新备注（可选）
    """
    # 构建更新字典
    updates = {}
    if request.status is not None:
        updates["status"] = request.status.value
    if request.notes is not None:
        updates["notes"] = request.notes

    # 更新
    updated_item = update_pool_item(current_user["user_id"], pool_item_id, updates)

    if not updated_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="机会池项不存在"
        )

    # 获取商机详情
    opportunity = get_opportunity_by_id(updated_item["opportunity_id"])

    return PoolResponse(
        success=True,
        message="更新成功",
        data={
            "pool_item": {
                "id": updated_item["id"],
                "status": updated_item["status"],
                "notes": updated_item["notes"],
                "updated_at": updated_item["updated_at"].isoformat()
            },
            "opportunity": opportunity
        }
    )


@router.delete("/{pool_item_id}", response_model=PoolResponse)
async def remove_from_pool(
    pool_item_id: int,
    current_user: dict = Depends(get_current_active_user)
):
    """
    从机会池移除商机

    - **pool_item_id**: 机会池项ID
    """
    success = remove_from_pool(current_user["user_id"], pool_item_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="机会池项不存在"
        )

    return PoolResponse(
        success=True,
        message="已从机会池移除"
    )


@router.get("/stats", response_model=PoolResponse)
async def get_pool_stats(current_user: dict = Depends(get_current_active_user)):
    """
    获取机会池统计

    返回各状态的商机数量
    """
    user_pool = get_user_pool(current_user["user_id"])

    stats = {
        "total": len(user_pool),
        "by_status": {}
    }

    for item in user_pool:
        status = item["status"]
        stats["by_status"][status] = stats["by_status"].get(status, 0) + 1

    return PoolResponse(
        success=True,
        message="获取统计成功",
        data=stats
    )


@router.post("/batch-add", response_model=PoolResponse)
async def batch_add_to_pool(
    opportunity_ids: List[int],
    current_user: dict = Depends(get_current_active_user)
):
    """
    批量添加商机到机会池

    - **opportunity_ids**: 商机ID列表
    """
    added_count = 0
    failed_items = []

    for opp_id in opportunity_ids:
        # 验证商机是否存在
        opportunity = get_opportunity_by_id(opp_id)
        if not opportunity:
            failed_items.append({"id": opp_id, "reason": "商机不存在"})
            continue

        # 检查是否已添加
        user_pool = get_user_pool(current_user["user_id"])
        already_exists = any(item["opportunity_id"] == opp_id for item in user_pool)

        if already_exists:
            failed_items.append({"id": opp_id, "reason": "已在机会池中"})
            continue

        # 添加
        add_to_user_pool(
            user_id=current_user["user_id"],
            opportunity_id=opp_id,
            notes=None,
            status=OpportunityStatus.NEW
        )
        added_count += 1

    return PoolResponse(
        success=True,
        message=f"批量添加完成：成功{added_count}个，失败{len(failed_items)}个",
        data={
            "added_count": added_count,
            "failed_items": failed_items
        }
    )
