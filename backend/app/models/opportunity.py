from sqlalchemy import Column, Integer, String, DateTime, Float, JSON, Text, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class Opportunity(Base):
    __tablename__ = "opportunities"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False, index=True)
    source = Column(String(100))  # 数据来源网站
    source_url = Column(String(1000))  # 原始链接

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
    procurement_method = Column(String(50))  # 采购方式：公开招标、邀请招标等
    project_type = Column(String(50))  # 项目类型：工程、服务、货物
    purchaser = Column(String(200))  # 采购方
    purchaser_type = Column(String(50))  # 采购方类型：政府、企业、事业单位

    # 时间信息
    publish_date = Column(DateTime)
    deadline = Column(DateTime, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # AI相关
    embedding_id = Column(String(100))  # 向量数据库中的ID
    confidence_score = Column(Float, default=0.0)  # 匹配度分数

    # 状态
    status = Column(String(20), default="new", index=True)  # new/evaluating/pursuing/won/lost

    # 元数据（JSON格式存储其他信息）
    metadata = Column(JSON, default={})

    # 验证信息
    verified = Column(Boolean, default=False)
    verified_by = Column(JSON, default=[])  # 验证用户ID列表
    verification_count = Column(Integer, default=0)

    # 关系
    tasks = relationship("Task", back_populates="opportunity", cascade="all, delete-orphan")
    comments = relationship("Comment", back_populates="opportunity", cascade="all, delete-orphan")
    tags = relationship("OpportunityTag", back_populates="opportunity", cascade="all, delete-orphan")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(200))

    # 用户信息
    phone = Column(String(20))
    company_id = Column(Integer, ForeignKey("companies.id"))
    role = Column(String(20), default="member")  # owner/admin/member/guest

    # 用户画像（用于推荐）
    preferences = Column(JSON, default={})  # {regions: [], industries: [], budget_range: {}}

    # 认证信息
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_login = Column(DateTime(timezone=True))

    # 关系
    company = relationship("Company", back_populates="users")
    opportunities = relationship("Opportunity", secondary="user_opportunities", back_populates="assignees")
    assigned_tasks = relationship("Task", back_populates="assignee")


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    code = Column(String(50), unique=True)  # 企业代码

    # 认证信息
    verification_level = Column(Integer, default=1)  # 1:未认证 2:基础认证 3:完整认证 4:诚信企业
    business_license = Column(String(100))  # 营业执照

    # 统计
    total_opportunities = Column(Integer, default=0)
    won_opportunities = Column(Integer, default=0)
    win_rate = Column(Float, default=0.0)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # 关系
    users = relationship("User", back_populates="company")


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    opportunity_id = Column(Integer, ForeignKey("opportunities.id"), nullable=False)
    assignee_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    title = Column(String(200), nullable=False)
    description = Column(Text)
    task_type = Column(String(50))  # contact/research/prepare/submit/other
    priority = Column(String(20), default="medium")  # high/medium/low
    status = Column(String(20), default="pending")  # pending/in_progress/completed/cancelled

    due_date = Column(DateTime)
    completed_at = Column(DateTime)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # 关系
    opportunity = relationship("Opportunity", back_populates="tasks")
    assignee = relationship("User", back_populates="assigned_tasks")


class Comment(Base):
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True, index=True)
    opportunity_id = Column(Integer, ForeignKey("opportunities.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    content = Column(Text, nullable=False)
    mentions = Column(JSON, default=[])  # @的用户ID列表

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # 关系
    opportunity = relationship("Opportunity", back_populates="comments")


class Tag(Base):
    __tablename__ = "tags"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False)
    color = Column(String(20), default="#3b82f6")
    icon = Column(String(20))
    description = Column(String(200))

    # 系统标签或用户自定义
    is_system = Column(Boolean, default=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # 关系
    opportunities = relationship("OpportunityTag", back_populates="tag")


class OpportunityTag(Base):
    __tablename__ = "opportunity_tags"

    id = Column(Integer, primary_key=True, index=True)
    opportunity_id = Column(Integer, ForeignKey("opportunities.id"), nullable=False)
    tag_id = Column(Integer, ForeignKey("tags.id"), nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # 关系
    opportunity = relationship("Opportunity", back_populates="tags")
    tag = relationship("Tag", back_populates="opportunities")


class UserOpportunity(Base):
    """用户和商机的关系（分配）"""
    __tablename__ = "user_opportunities"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    opportunity_id = Column(Integer, ForeignKey("opportunities.id"), nullable=False)

    # 用户对这个商机的状态
    status = Column(String(20), default="new")  # new/evaluating/pursuing/won/lost
    notes = Column(Text)

    # 匹配度（AI计算）
    match_score = Column(Float, default=0.0)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
