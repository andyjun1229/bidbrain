#!/usr/bin/env python3
"""
数据库初始化脚本

功能：
1. 创建数据库（如果不存在）
2. 创建所有表
3. 初始化示例数据
"""

import asyncio
import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.core.config import get_settings
from app.models.database import Base, User, Opportunity, Company

settings = get_settings()


async def create_database():
    """创建数据库"""
    import asyncpg

    try:
        # 连接到PostgreSQL默认数据库
        conn = await asyncpg.connect(
            host=settings.POSTGRES_HOST,
            port=settings.POSTGRES_PORT,
            user=settings.POSTGRES_USER,
            password=settings.POSTGRES_PASSWORD,
            database="postgres"
        )

        # 检查数据库是否存在
        exists = await conn.fetchval(
            "SELECT 1 FROM pg_database WHERE datname = $1",
            settings.POSTGRES_DB
        )

        if not exists:
            print(f"创建数据库: {settings.POSTGRES_DB}")
            await conn.execute(f'CREATE DATABASE "{settings.POSTGRES_DB}" ENCODING \'utf8\'')
            print(f"✓ 数据库 {settings.POSTGRES_DB} 创建成功")
        else:
            print(f"✓ 数据库 {settings.POSTGRES_DB} 已存在")

        await conn.close()

    except Exception as e:
        print(f"创建数据库失败: {e}")
        print("提示: 请确保PostgreSQL正在运行，并且用户权限正确")
        return False

    return True


async def create_tables():
    """创建所有表"""
    from app.core.database import engine

    print("\n创建数据库表...")

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    print("✓ 所有表创建成功")


async def init_sample_data():
    """初始化示例数据"""
    from app.core.database import AsyncSessionLocal
    from datetime import datetime
    import hashlib

    print("\n初始化示例数据...")

    async with AsyncSessionLocal() as session:
        # 1. 创建公司
        company = Company(
            name="示例公司",
            code="DEMO001",
            verification_level=2
        )
        session.add(company)
        await session.flush()

        # 2. 创建用户
        def get_password_hash(password: str) -> str:
            return hashlib.sha256(password.encode()).hexdigest()

        user = User(
            email="admin@bidbrain.com",
            username="admin",
            hashed_password=get_password_hash("admin123"),
            full_name="系统管理员",
            company_id=company.id,
            role="admin",
            is_active=True,
            is_verified=True,
            preferences={
                "regions": {},
                "industries": {},
                "purchaser_types": {}
            }
        )
        session.add(user)
        await session.flush()

        # 3. 创建示例商机
        opportunities_data = [
            {
                "id": 1,
                "title": "北京市智慧城市建设项目（二期）",
                "region": "北京",
                "province": "北京",
                "city": "北京",
                "industry": "智慧城市",
                "sector": "政府信息化",
                "budget_amount": 5000000,
                "budget_range_min": 4000000,
                "budget_range_max": 6000000,
                "procurement_method": "公开招标",
                "project_type": "服务类",
                "purchaser": "北京市人民政府",
                "purchaser_type": "政府",
                "publish_date": datetime(2026, 1, 5),
                "deadline": datetime(2026, 2, 1),
                "source": "中国政府采购网",
                "source_url": "http://www.ccgp.gov.cn/cggg/zygg/gkzb20260105_01.htm"
            },
            {
                "id": 2,
                "title": "上海医疗信息化升级项目",
                "region": "上海",
                "province": "上海",
                "city": "上海",
                "industry": "医疗信息化",
                "sector": "医疗卫生",
                "budget_amount": 2800000,
                "budget_range_min": 2000000,
                "budget_range_max": 3500000,
                "procurement_method": "公开招标",
                "project_type": "服务类",
                "purchaser": "上海市某公立医院",
                "purchaser_type": "事业单位",
                "publish_date": datetime(2026, 1, 6),
                "deadline": datetime(2026, 1, 25),
                "source": "中国政府采购网",
                "source_url": "http://www.ccgp.gov.cn/cggg/zygg/gkzb20260106_02.htm"
            },
            {
                "id": 3,
                "title": "广东省智慧交通系统采购项目",
                "region": "广东",
                "province": "广东",
                "city": "广州",
                "industry": "智慧交通",
                "sector": "交通信息化",
                "budget_amount": 3500000,
                "budget_range_min": 3000000,
                "budget_range_max": 4000000,
                "procurement_method": "公开招标",
                "project_type": "工程类",
                "purchaser": "广东省交通运输厅",
                "purchaser_type": "政府",
                "publish_date": datetime(2026, 1, 7),
                "deadline": datetime(2026, 2, 5),
                "source": "中国政府采购网",
                "source_url": "http://www.ccgp.gov.cn/cggg/zygg/gkzb20260107_03.htm"
            },
            {
                "id": 4,
                "title": "江苏省智慧医疗平台建设",
                "region": "江苏",
                "province": "江苏",
                "city": "南京",
                "industry": "医疗信息化",
                "sector": "医疗卫生",
                "budget_amount": 3500000,
                "budget_range_min": 3000000,
                "budget_range_max": 4000000,
                "procurement_method": "邀请招标",
                "project_type": "服务类",
                "purchaser": "江苏省卫生健康委员会",
                "purchaser_type": "政府",
                "publish_date": datetime(2026, 1, 8),
                "deadline": datetime(2026, 2, 8),
                "source": "中国政府采购网",
                "source_url": "http://www.ccgp.gov.cn/cggg/zygg/gkzb20260108_04.htm"
            },
            {
                "id": 5,
                "title": "浙江省医院管理系统采购",
                "region": "浙江",
                "province": "浙江",
                "city": "杭州",
                "industry": "医疗信息化",
                "sector": "医疗卫生",
                "budget_amount": 1800000,
                "budget_range_min": 1500000,
                "budget_range_max": 2000000,
                "procurement_method": "公开招标",
                "project_type": "货物类",
                "purchaser": "杭州市某人民医院",
                "purchaser_type": "事业单位",
                "publish_date": datetime(2026, 1, 9),
                "deadline": datetime(2026, 1, 29),
                "source": "中国政府采购网",
                "source_url": "http://www.ccgp.gov.cn/cggg/zygg/gkzb20260109_05.htm"
            },
            {
                "id": 6,
                "title": "深圳市智慧社区建设项目",
                "region": "广东",
                "province": "广东",
                "city": "深圳",
                "industry": "智慧社区",
                "sector": "政府信息化",
                "budget_amount": 1800000,
                "budget_range_min": 1500000,
                "budget_range_max": 2000000,
                "procurement_method": "公开招标",
                "project_type": "服务类",
                "purchaser": "深圳市福田区政府",
                "purchaser_type": "政府",
                "publish_date": datetime(2026, 1, 10),
                "deadline": datetime(2026, 1, 30),
                "source": "中国政府采购网",
                "source_url": "http://www.ccgp.gov.cn/cggg/zygg/gkzb20260110_06.htm"
            },
            {
                "id": 7,
                "title": "成都市数据中心建设项目",
                "region": "四川",
                "province": "四川",
                "city": "成都",
                "industry": "数据中心",
                "sector": "IT基础设施",
                "budget_amount": 6000000,
                "budget_range_min": 5500000,
                "budget_range_max": 6500000,
                "procurement_method": "竞争性谈判",
                "project_type": "工程类",
                "purchaser": "成都市政府办公厅",
                "purchaser_type": "政府",
                "publish_date": datetime(2026, 1, 11),
                "deadline": datetime(2026, 2, 10),
                "source": "中国政府采购网",
                "source_url": "http://www.ccgp.gov.cn/cggg/zygg/gkzb20260111_07.htm"
            },
            {
                "id": 8,
                "title": "南京市智慧教育云平台",
                "region": "江苏",
                "province": "江苏",
                "city": "南京",
                "industry": "智慧教育",
                "sector": "教育信息化",
                "budget_amount": 3200000,
                "budget_range_min": 2800000,
                "budget_range_max": 3500000,
                "procurement_method": "公开招标",
                "project_type": "服务类",
                "purchaser": "南京市教育局",
                "purchaser_type": "政府",
                "publish_date": datetime(2026, 1, 12),
                "deadline": datetime(2026, 2, 12),
                "source": "中国政府采购网",
                "source_url": "http://www.ccgp.gov.cn/cggg/zygg/gkzb20260112_08.htm"
            },
            {
                "id": 9,
                "title": "广州市数字化办公平台",
                "region": "广东",
                "province": "广东",
                "city": "广州",
                "industry": "数字化办公",
                "sector": "政府信息化",
                "budget_amount": 1500000,
                "budget_range_min": 1200000,
                "budget_range_max": 1800000,
                "procurement_method": "单一来源",
                "project_type": "服务类",
                "purchaser": "广州市政务服务中心",
                "purchaser_type": "政府",
                "publish_date": datetime(2026, 1, 13),
                "deadline": datetime(2026, 2, 13),
                "source": "中国政府采购网",
                "source_url": "http://www.ccgp.gov.cn/cggg/zygg/gkzb20260113_09.htm"
            },
            {
                "id": 10,
                "title": "江苏省安防监控系统采购",
                "region": "江苏",
                "province": "江苏",
                "city": "苏州",
                "industry": "安防监控",
                "sector": "公共安全",
                "budget_amount": 2000000,
                "budget_range_min": 1800000,
                "budget_range_max": 2200000,
                "procurement_method": "公开招标",
                "project_type": "货物类",
                "purchaser": "苏州市公安局",
                "purchaser_type": "政府",
                "publish_date": datetime(2026, 1, 14),
                "deadline": datetime(2026, 1, 24),
                "source": "中国政府采购网",
                "source_url": "http://www.ccgp.gov.cn/cggg/zygg/gkzb20260114_10.htm"
            }
        ]

        for opp_data in opportunities_data:
            opportunity = Opportunity(**opp_data)
            session.add(opportunity)

        await session.commit()

        print(f"✓ 创建了 {len(opportunities_data)} 个商机")
        print(f"✓ 创建了管理员账户: admin@bidbrain.com / admin123")

    return True


async def main():
    """主函数"""
    print("=" * 60)
    print("   🗄️  BidBrain 数据库初始化")
    print("=" * 60)
    print(f"\n数据库配置:")
    print(f"  主机: {settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}")
    print(f"  用户: {settings.POSTGRES_USER}")
    print(f"  数据库: {settings.POSTGRES_DB}")
    print()

    # 1. 创建数据库
    if not await create_database():
        print("\n❌ 初始化失败")
        return

    # 2. 创建表
    await create_tables()

    # 3. 初始化数据
    await init_sample_data()

    print("\n" + "=" * 60)
    print("   ✅ 数据库初始化完成")
    print("=" * 60)
    print()
    print("默认管理员账户:")
    print("  邮箱: admin@bidbrain.com")
    print("  密码: admin123")
    print()


if __name__ == "__main__":
    asyncio.run(main())
