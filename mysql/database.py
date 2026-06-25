"""
MySQL 数据库管理器
提供数据库连接、CRUD 操作
"""

import os
from typing import List, Optional, Dict, Any
from datetime import datetime, date
from decimal import Decimal
from dotenv import load_dotenv

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError

from mysql.models import Base, Customer, Tariff, Bill, Anomaly, Insight, Appliance, MonthlyStatistics

load_dotenv()


class MySQLConfig:
    """MySQL 配置"""
    def __init__(
        self,
        host: str = "localhost",
        port: int = 3306,
        user: str = "root",
        password: str = "",
        database: str = "electricity_bill_agent",
    ):
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database = database

    @classmethod
    def from_env(cls) -> "MySQLConfig":
        """从环境变量加载配置"""
        return cls(
            host=os.getenv("MYSQL_HOST", "localhost"),
            port=int(os.getenv("MYSQL_PORT", "3306")),
            user=os.getenv("MYSQL_USER", "root"),
            password=os.getenv("MYSQL_PASSWORD", ""),
            database=os.getenv("MYSQL_DATABASE", "electricity_bill_agent"),
        )

    def get_connection_url(self) -> str:
        """获取连接 URL"""
        return f"mysql+pymysql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}?charset=utf8mb4"


class MySQLManager:
    """MySQL 数据库管理器"""

    def __init__(self, config: Optional[MySQLConfig] = None):
        self.config = config or MySQLConfig.from_env()
        self._engine = None
        self._session_factory = None
        self._connected = False

    def connect(self) -> bool:
        """连接数据库"""
        try:
            url = self.config.get_connection_url()
            self._engine = create_engine(
                url,
                pool_size=5,
                pool_recycle=3600,
                echo=False,
            )
            self._session_factory = sessionmaker(bind=self._engine)
            self._connected = True
            return True
        except SQLAlchemyError as e:
            print(f"MySQL 连接失败: {e}")
            self._connected = False
            return False

    def create_tables(self) -> bool:
        """创建表"""
        if not self._connected:
            return False

        try:
            Base.metadata.create_all(self._engine)
            print("MySQL 表创建成功")
            return True
        except SQLAlchemyError as e:
            print(f"创建表失败: {e}")
            return False

    def get_session(self) -> Session:
        """获取会话"""
        if not self._session_factory:
            raise RuntimeError("数据库未连接")
        return self._session_factory()

    def close(self):
        """关闭连接"""
        if self._engine:
            self._engine.dispose()
        self._connected = False

    def is_connected(self) -> bool:
        """检查连接状态"""
        return self._connected


class BillRepository:
    """账单数据仓库"""

    def __init__(self, manager: MySQLManager):
        self.manager = manager

    def _get_session(self) -> Session:
        return self.manager.get_session()

    # ==================== 用户操作 ====================

    def insert_customer(self, customer_id: str, name: str, address: str = None,
                       phone: str = None, meter_id: str = None) -> bool:
        """插入用户"""
        session = self._get_session()
        try:
            customer = Customer(
                customer_id=customer_id,
                customer_name=name,
                address=address,
                phone=phone,
                meter_id=meter_id,
            )
            session.add(customer)
            session.commit()
            return True
        except SQLAlchemyError as e:
            session.rollback()
            print(f"插入用户失败: {e}")
            return False
        finally:
            session.close()

    def get_customer(self, customer_id: str) -> Optional[Customer]:
        """获取用户"""
        session = self._get_session()
        try:
            return session.query(Customer).filter(
                Customer.customer_id == customer_id
            ).first()
        finally:
            session.close()

    def get_or_create_customer(self, customer_id: str, name: str,
                                address: str = None) -> Customer:
        """获取或创建用户"""
        customer = self.get_customer(customer_id)
        if customer:
            return customer

        self.insert_customer(customer_id, name, address)
        return self.get_customer(customer_id)

    # ==================== 账单操作 ====================

    def insert_bill(self, bill_data: Dict[str, Any]) -> Optional[str]:
        """插入账单"""
        session = self._get_session()
        try:
            # 确保 customer_id 存在
            customer_id = bill_data.get('customer_id')
            customer = self.get_customer(customer_id)
            if not customer:
                self.insert_customer(
                    customer_id,
                    bill_data.get('customer_name', '未知'),
                    bill_data.get('address', ''),
                )

            bill = Bill(
                bill_id=bill_data.get('bill_id'),
                customer_id=customer_id,
                tariff_id=bill_data.get('tariff_id'),
                billing_period_start=bill_data.get('billing_period_start'),
                billing_period_end=bill_data.get('billing_period_end'),
                billing_days=bill_data.get('billing_days'),
                total_kwh=bill_data.get('total_kwh'),
                peak_kwh=bill_data.get('peak_kwh'),
                valley_kwh=bill_data.get('valley_kwh'),
                flat_kwh=bill_data.get('flat_kwh'),
                avg_daily_kwh=bill_data.get('avg_daily_kwh'),
                total_cost=bill_data.get('total_cost'),
                tier1_cost=bill_data.get('tier1_cost'),
                tier2_cost=bill_data.get('tier2_cost'),
                tier3_cost=bill_data.get('tier3_cost'),
                previous_balance=bill_data.get('previous_balance', 0),
                current_balance=bill_data.get('current_balance', 0),
                payment_due_date=bill_data.get('payment_due_date'),
                payment_status=bill_data.get('payment_status', 'pending'),
                issue_date=bill_data.get('issue_date'),
                risk_score=bill_data.get('risk_score'),
            )
            session.add(bill)
            session.commit()
            return bill.bill_id
        except SQLAlchemyError as e:
            session.rollback()
            print(f"插入账单失败: {e}")
            return None
        finally:
            session.close()

    def get_bill(self, bill_id: str) -> Optional[Bill]:
        """获取账单"""
        session = self._get_session()
        try:
            return session.query(Bill).filter(Bill.bill_id == bill_id).first()
        finally:
            session.close()

    def get_customer_bills(self, customer_id: str, limit: int = 100) -> List[Bill]:
        """获取用户所有账单"""
        session = self._get_session()
        try:
            return session.query(Bill).filter(
                Bill.customer_id == customer_id
            ).order_by(Bill.billing_period_start.desc()).limit(limit).all()
        finally:
            session.close()

    def get_monthly_trend(self, customer_id: str, months: int = 12) -> List[Dict[str, Any]]:
        """获取月度用电趋势"""
        bills = self.get_customer_bills(customer_id, limit=months)
        return [
            {
                "month": b.billing_period_start.strftime("%Y-%m"),
                "kwh": float(b.total_kwh) if b.total_kwh else 0,
                "cost": float(b.total_cost) if b.total_cost else 0,
                "avg_daily": float(b.avg_daily_kwh) if b.avg_daily_kwh else 0,
            }
            for b in reversed(bills)
        ]

    def count_customer_bills(self, customer_id: str) -> int:
        """统计用户账单数量"""
        session = self._get_session()
        try:
            return session.query(Bill).filter(
                Bill.customer_id == customer_id
            ).count()
        finally:
            session.close()

    # ==================== 异常操作 ====================

    def insert_anomaly(self, anomaly_data: Dict[str, Any]) -> Optional[str]:
        """插入异常"""
        session = self._get_session()
        try:
            anomaly = Anomaly(
                anomaly_id=anomaly_data.get('anomaly_id'),
                bill_id=anomaly_data.get('bill_id'),
                anomaly_type=anomaly_data.get('anomaly_type'),
                severity=anomaly_data.get('severity'),
                description=anomaly_data.get('description'),
                expected_value=anomaly_data.get('expected_value'),
                actual_value=anomaly_data.get('actual_value'),
                suggestion=anomaly_data.get('suggestion'),
                detected_at=anomaly_data.get('detected_at', datetime.now()),
            )
            session.add(anomaly)
            session.commit()
            return anomaly.anomaly_id
        except SQLAlchemyError as e:
            session.rollback()
            print(f"插入异常失败: {e}")
            return None
        finally:
            session.close()

    def get_anomalies(self, customer_id: str = None, bill_id: str = None) -> List[Anomaly]:
        """获取异常列表"""
        session = self._get_session()
        try:
            if bill_id:
                return session.query(Anomaly).filter(
                    Anomaly.bill_id == bill_id
                ).all()
            elif customer_id:
                # 通过账单关联查询
                return session.query(Anomaly).join(Bill).filter(
                    Bill.customer_id == customer_id
                ).all()
            else:
                return session.query(Anomaly).all()
        finally:
            session.close()

    # ==================== 洞察操作 ====================

    def insert_insight(self, insight_data: Dict[str, Any]) -> Optional[str]:
        """插入洞察"""
        session = self._get_session()
        try:
            insight = Insight(
                insight_id=insight_data.get('insight_id'),
                customer_id=insight_data.get('customer_id'),
                category=insight_data.get('category'),
                title=insight_data.get('title'),
                description=insight_data.get('description'),
                action=insight_data.get('action'),
                confidence=insight_data.get('confidence'),
                potential_saving=insight_data.get('potential_saving'),
            )
            session.add(insight)
            session.commit()
            return insight.insight_id
        except SQLAlchemyError as e:
            session.rollback()
            print(f"插入洞察失败: {e}")
            return None
        finally:
            session.close()

    def get_insights(self, customer_id: str) -> List[Insight]:
        """获取用户洞察"""
        session = self._get_session()
        try:
            return session.query(Insight).filter(
                Insight.customer_id == customer_id
            ).order_by(Insight.created_at.desc()).all()
        finally:
            session.close()

    # ==================== 统计操作 ====================

    def get_total_yearly_cost(self, customer_id: str, year: int = None) -> float:
        """获取年度总电费"""
        if not year:
            year = datetime.now().year

        session = self._get_session()
        try:
            bills = session.query(Bill).filter(
                Bill.customer_id == customer_id,
                Bill.billing_period_start >= date(year, 1, 1),
                Bill.billing_period_start <= date(year, 12, 31),
            ).all()
            return sum(float(b.total_cost) if b.total_cost else 0 for b in bills)
        finally:
            session.close()

    def get_total_yearly_kwh(self, customer_id: str, year: int = None) -> float:
        """获取年度总用电量"""
        if not year:
            year = datetime.now().year

        session = self._get_session()
        try:
            bills = session.query(Bill).filter(
                Bill.customer_id == customer_id,
                Bill.billing_period_start >= date(year, 1, 1),
                Bill.billing_period_start <= date(year, 12, 31),
            ).all()
            return sum(float(b.total_kwh) if b.total_kwh else 0 for b in bills)
        finally:
            session.close()

    def update_bill_risk_score(self, bill_id: str, risk_score: float) -> bool:
        """更新账单风险评分"""
        session = self._get_session()
        try:
            bill = session.query(Bill).filter(Bill.bill_id == bill_id).first()
            if bill:
                bill.risk_score = risk_score
                session.commit()
                return True
            return False
        except SQLAlchemyError as e:
            session.rollback()
            print(f"更新风险评分失败: {e}")
            return False
        finally:
            session.close()

    # ==================== 批量操作 ====================

    def batch_insert_bills(self, bills_data: List[Dict[str, Any]]) -> int:
        """批量插入账单"""
        count = 0
        for bill_data in bills_data:
            if self.insert_bill(bill_data):
                count += 1
        return count

    def clear_customer_data(self, customer_id: str) -> bool:
        """清空用户数据"""
        session = self._get_session()
        try:
            # 删除洞察
            session.query(Insight).filter(
                Insight.customer_id == customer_id
            ).delete()
            # 删除异常（通过账单关联）
            bills = session.query(Bill).filter(
                Bill.customer_id == customer_id
            ).all()
            for bill in bills:
                session.query(Anomaly).filter(
                    Anomaly.bill_id == bill.bill_id
                ).delete()
            # 删除账单
            session.query(Bill).filter(
                Bill.customer_id == customer_id
            ).delete()
            session.commit()
            return True
        except SQLAlchemyError as e:
            session.rollback()
            print(f"清空用户数据失败: {e}")
            return False
        finally:
            session.close()