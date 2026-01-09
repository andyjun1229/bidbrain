"""
数据库模型定义（PostgreSQL版本）

使用SQLAlchemy ORM定义所有数据表
"""

from sqlalchemy import Column, Integer, String, DateTime, Float, JSON, Text, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime

from app.core.database import Base


class User(Base):
    """用户表"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(200))
    phone = Column(String(20))

    # 公司信息
    company_id = Column(Integer, ForeignKey("companies.id"))
    company = relationship("Company", back_populates="users")

    # 角色和状态
    role = Column(String(20), default="member")  # owner/admin/member/guest
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)

    # 用户画像（用于推荐）
    preferences = Column(JSON, default=dict)
    """
    {
        "regions": {"江苏": 0.8, "上海": 0.5},
        "industries": {"医疗信息化": 0.9},
        "budget_range": {"min": 100000, "max": 5000000}
    }
    """

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_login = Column(DateTime(timezone=True))
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # 关系
    user_opportunities = relationship("UserOpportunity", back_populates="user", cascade="all, delete-orphan")
    activities = relationship("UserActivity", back_populates="user", cascade="all, delete-orphan")
    tags = relationship("UserTag", back_populates="user", cascade="all, delete-orphan")


class Company(Base):
    """公司表"""
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    code = Column(String(50), unique=True)

    # 认证信息
    verification_level = Column(Integer, default=1)  # 1:未认证 2:基础 3:完整 4:诚信企业
    business_license = Column(String(100))

    # 统计
    total_opportunities = Column(Integer, default=0)
    won_opportunities = Column(Integer, default=0)
    win_rate = Column(Float, default=0.0)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # 关系
    users = relationship("User", back_populates="company")


class Opportunity(Base):
    """商机表"""
    __tablename__ = "opportunities"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False, index=True)
    source = Column(String(100))
    source_url = Column(String(1000))

    # 地理位置
    region = Column(String(100), index=True)
    province = Column(String(50))
    city = Column(String(50))

    # 行业信息
    industry = Column(String(100), index=True)
    sector = Column(String(100))

    # 预算信息
    budget_amount = Column(Float)
    budget_currency = Column(String(10), default="CNY")
    budget_range_min = Column(Float)
    budget_range_max = Column(Float)

    # 项目信息
    procurement_method = Column(String(50))
    project_type = Column(String(50))
    purchaser = Column(String(200))
    purchaser_type = Column(String(50))

    # 时间信息
    publish_date = Column(DateTime)
    deadline = Column(DateTime, index=True)

    # AI相关
    embedding_id = Column(String(100))
    confidence_score = Column(Float, default=0.0)

    # 验证信息
    verified = Column(Boolean, default=False)
    verified_by = Column(JSON, default=list)
    verification_count = Column(Integer, default=0)

    # 元数据
    metadata = Column(JSON, default=dict)
    content = Column(Text)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # 关系
    user_opportunities = relationship("UserOpportunity", back_populates="opportunity", cascade="all, delete-orphan")


class UserOpportunity(Base):
    """用户-商机关联表（机会池）"""
    __tablename__ = "user_opportunities"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    opportunity_id = Column(Integer, ForeignKey("opportunities.id"), nullable=False)

    # 状态
    status = Column(String(20), default="new")  # new/evaluating/pursuing/won/lost/on_hold/abandoned
    notes = Column(Text)

    # AI相关
    match_score = Column(Float, default=0.0)
    recommendation_reason = Column(Text)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # 关系
    user = relationship("User", back_populates="user_opportunities")
    opportunity = relationship("Opportunity", back_populates="user_opportunities")


class UserActivity(Base):
    """用户行为日志表"""
    __tablename__ = "user_activities"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # 行为类型
    activity_type = Column(String(50), nullable=False)  # search/view/add_pool/update_pool/click
    activity_data = Column(JSON)

    # 上下文信息
    ip_address = Column(String(50))
    user_agent = Column(String(500))

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # 关系
    user = relationship("User", back_populates="activities")


class UserTag(Base):
    """用户标签表"""
    __tablename__ = "user_tags"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # 标签信息
    tag_type = Column(String(50), nullable=False)  # region/industry/purchaser_type
    tag_value = Column(String(100), nullable=False)
    weight = Column(Float, default=1.0)

    # 统计信息
    count = Column(Integer, default=1)
    last_seen = Column(DateTime(timezone=True), server_default=func.now())

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # 关系
    user = relationship("User", back_populates="tags")


class Recommendation(Base):
    """推荐记录表"""
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    opportunity_id = Column(Integer, ForeignKey("opportunities.id"), nullable=False)

    # 推荐信息
    recommendation_type = Column(String(50), nullable=False)  # content_based/collaborative/hybrid
    score = Column(Float, nullable=False)
    reason = Column(Text)

    # 反馈
    clicked = Column(Boolean, default=False)
    added_to_pool = Column(Boolean, default=False)
    feedback = Column(Integer, default=0)  # 1:喜欢 0:中立 -1:不喜欢

    created_at = Column(DateTime(timezone=True), server_default=func.now())


class SystemMetrics(Base):
    """系统指标表"""
    __tablename__ = "system_metrics"

    id = Column(Integer, primary_key=True, index=True)
    metric_date = Column(DateTime(timezone=True), nullable=False, index=True)
    metric_type = Column(String(50), nullable=False)  # daily/weekly/monthly
    metric_data = Column(JSON, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
