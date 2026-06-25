"""
MySQL 数据库 ORM 模型
使用 SQLAlchemy 定义电费账单数据模型
"""

from datetime import datetime, date
from typing import Optional, List
from decimal import Decimal

from sqlalchemy import create_engine, Column, BigInteger, Integer, String, Text
from sqlalchemy import Date, DateTime, Boolean, DECIMAL, ForeignKey, Index, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship, Session

Base = declarative_base()


class Customer(Base):
    """用户表"""
    __tablename__ = 'customers'

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    customer_id = Column(String(50), nullable=False, unique=True, comment='用户编号')
    customer_name = Column(String(100), nullable=False, comment='用户名称')
    address = Column(String(200), comment='用电地址')
    phone = Column(String(20), comment='联系电话')
    meter_id = Column(String(50), comment='电表编号')
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # 关系
    bills = relationship("Bill", back_populates="customer")

    __table_args__ = (
        Index('idx_customer_id', 'customer_id'),
        {'comment': '电力用户表', 'engine': 'InnoDB'}
    )


class Tariff(Base):
    """电价规则表"""
    __tablename__ = 'tariffs'

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    tariff_id = Column(String(50), nullable=False, unique=True, comment='电价规则编号')
    tariff_type = Column(String(20), nullable=False, comment='电价类型')
    # 阶梯电价
    tier1_limit = Column(DECIMAL(10, 2), comment='第一阶梯上限')
    tier1_price = Column(DECIMAL(10, 4), comment='第一阶梯电价')
    tier2_limit = Column(DECIMAL(10, 2), comment='第二阶梯上限')
    tier2_price = Column(DECIMAL(10, 4), comment='第二阶梯电价')
    tier3_price = Column(DECIMAL(10, 4), comment='第三阶梯电价')
    # 峰谷电价
    peak_price = Column(DECIMAL(10, 4), comment='峰时电价')
    valley_price = Column(DECIMAL(10, 4), comment='谷时电价')
    flat_price = Column(DECIMAL(10, 4), comment='平时电价')
    effective_date = Column(Date, comment='生效日期')
    created_at = Column(DateTime, default=datetime.now)

    __table_args__ = (
        Index('idx_tariff_type', 'tariff_type'),
        {'comment': '电价规则表', 'engine': 'InnoDB'}
    )


class Bill(Base):
    """电费账单表"""
    __tablename__ = 'bills'

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    bill_id = Column(String(100), nullable=False, unique=True, comment='账单编号')
    customer_id = Column(String(50), nullable=False, ForeignKey('customers.customer_id'), comment='用户编号')
    tariff_id = Column(String(50), comment='电价规则编号')
    # 计费期间
    billing_period_start = Column(Date, nullable=False, comment='计费起始日期')
    billing_period_end = Column(Date, nullable=False, comment='计费终止日期')
    billing_days = Column(Integer, comment='计费天数')
    # 用电量
    total_kwh = Column(DECIMAL(10, 2), nullable=False, comment='总用电量')
    peak_kwh = Column(DECIMAL(10, 2), comment='峰时用电量')
    valley_kwh = Column(DECIMAL(10, 2), comment='谷时用电量')
    flat_kwh = Column(DECIMAL(10, 2), comment='平时用电量')
    avg_daily_kwh = Column(DECIMAL(10, 4), comment='日均用电量')
    # 电费
    total_cost = Column(DECIMAL(10, 2), nullable=False, comment='总电费')
    tier1_cost = Column(DECIMAL(10, 2), comment='第一阶梯电费')
    tier2_cost = Column(DECIMAL(10, 2), comment='第二阶梯电费')
    tier3_cost = Column(DECIMAL(10, 2), comment='第三阶梯电费')
    peak_cost = Column(DECIMAL(10, 2), comment='峰时电费')
    valley_cost = Column(DECIMAL(10, 2), comment='谷时电费')
    # 余额
    previous_balance = Column(DECIMAL(10, 2), default=0, comment='上期余额')
    current_balance = Column(DECIMAL(10, 2), default=0, comment='本期余额')
    payment_due_date = Column(Date, comment='缴费截止日期')
    payment_status = Column(String(20), default='pending', comment='缴费状态')
    issue_date = Column(Date, comment='账单发行日期')
    risk_score = Column(DECIMAL(5, 2), comment='风险评分')
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # 关系
    customer = relationship("Customer", back_populates="bills")
    anomalies = relationship("Anomaly", back_populates="bill")

    __table_args__ = (
        Index('idx_bill_customer', 'customer_id'),
        Index('idx_bill_period', 'billing_period_start', 'billing_period_end'),
        Index('idx_bill_status', 'payment_status'),
        {'comment': '电费账单表', 'engine': 'InnoDB'}
    )


class Anomaly(Base):
    """用电异常表"""
    __tablename__ = 'anomalies'

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    anomaly_id = Column(String(100), nullable=False, unique=True, comment='异常编号')
    bill_id = Column(String(100), nullable=False, ForeignKey('bills.bill_id', ondelete='CASCADE'), comment='账单编号')
    anomaly_type = Column(String(30), nullable=False, comment='异常类型')
    severity = Column(String(10), nullable=False, comment='严重程度')
    description = Column(Text, nullable=False, comment='异常描述')
    expected_value = Column(DECIMAL(10, 2), comment='预期值')
    actual_value = Column(DECIMAL(10, 2), comment='实际值')
    suggestion = Column(Text, comment='改进建议')
    detected_at = Column(DateTime, default=datetime.now, comment='检测时间')
    is_resolved = Column(Boolean, default=False, comment='是否已解决')
    resolved_at = Column(DateTime, comment='解决时间')

    # 关系
    bill = relationship("Bill", back_populates="anomalies")

    __table_args__ = (
        Index('idx_anomaly_bill', 'bill_id'),
        Index('idx_anomaly_type', 'anomaly_type'),
        Index('idx_anomaly_severity', 'severity'),
        {'comment': '用电异常表', 'engine': 'InnoDB'}
    )


class Insight(Base):
    """智能洞察表"""
    __tablename__ = 'insights'

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    insight_id = Column(String(100), nullable=False, unique=True, comment='洞察编号')
    customer_id = Column(String(50), nullable=False, comment='用户编号')
    category = Column(String(20), nullable=False, comment='类别')
    title = Column(String(200), nullable=False, comment='标题')
    description = Column(Text, nullable=False, comment='描述')
    action = Column(Text, comment='行动建议')
    confidence = Column(DECIMAL(5, 2), comment='置信度')
    potential_saving = Column(DECIMAL(10, 2), comment='潜在节省金额')
    created_at = Column(DateTime, default=datetime.now)
    is_read = Column(Boolean, default=False, comment='是否已读')

    __table_args__ = (
        Index('idx_insight_customer', 'customer_id'),
        Index('idx_insight_category', 'category'),
        {'comment': '智能洞察表', 'engine': 'InnoDB'}
    )


class Appliance(Base):
    """用电设备表"""
    __tablename__ = 'appliances'

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    appliance_id = Column(String(50), nullable=False, unique=True, comment='设备编号')
    customer_id = Column(String(50), comment='所属用户')
    appliance_name = Column(String(100), nullable=False, comment='设备名称')
    category = Column(String(30), nullable=False, comment='设备类别')
    power_rating = Column(DECIMAL(10, 2), comment='额定功率')
    quantity = Column(Integer, default=1, comment='数量')
    daily_hours = Column(DECIMAL(4, 2), comment='日均使用小时')
    room = Column(String(50), comment='安装房间')
    is_smart = Column(Boolean, default=False, comment='是否智能设备')
    estimated_monthly_kwh = Column(DECIMAL(10, 2), comment='预计月用电量')
    created_at = Column(DateTime, default=datetime.now)

    __table_args__ = (
        Index('idx_appliance_customer', 'customer_id'),
        Index('idx_appliance_category', 'category'),
        {'comment': '用电设备表', 'engine': 'InnoDB'}
    )


class MonthlyStatistics(Base):
    """月度用电统计表"""
    __tablename__ = 'monthly_statistics'

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    customer_id = Column(String(50), nullable=False, comment='用户编号')
    stat_month = Column(String(7), nullable=False, comment='统计月份')
    total_kwh = Column(DECIMAL(10, 2), nullable=False, comment='总用电量')
    total_cost = Column(DECIMAL(10, 2), nullable=False, comment='总电费')
    avg_daily_kwh = Column(DECIMAL(10, 4), comment='日均用电')
    peak_ratio = Column(DECIMAL(5, 2), comment='峰时占比')
    valley_ratio = Column(DECIMAL(5, 2), comment='谷时占比')
    year_cumulative_kwh = Column(DECIMAL(10, 2), comment='年累计用电')
    current_tier = Column(Integer, comment='当前阶梯')
    anomaly_count = Column(Integer, default=0, comment='异常数量')
    created_at = Column(DateTime, default=datetime.now)

    __table_args__ = (
        UniqueConstraint('customer_id', 'stat_month', name='uk_customer_month'),
        Index('idx_stat_month', 'stat_month'),
        {'comment': '月度用电统计表', 'engine': 'InnoDB'}
    )