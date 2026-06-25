"""
电费账单本体模型 (Electricity Bill Ontology)
基于 OWL-inspired 的轻量级本体，描述电费账单领域的知识结构

支持两种存储模式：
1. 内存模式 (默认) - 用于开发测试
2. TypeDB 图数据库模式 - 用于生产环境持久化

核心概念：
- Customer: 电力用户
- Bill: 电费账单
- ElectricityUsage: 用电量记录
- Tariff: 电价规则
- TimePeriod: 时间周期
- Appliance: 用电设备
- Anomaly: 用电异常
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any, Union
from datetime import datetime, date
from enum import Enum
import os

# TypeDB 相关导入（可选）
try:
    from typedb.typedb_client import TypeDB
    from typedb.api.connection.session import SessionType
    TYPEDB_AVAILABLE = True
except ImportError:
    TYPEDB_AVAILABLE = False


class TimeOfDay(str, Enum):
    """用电时段"""
    PEAK = "peak"       # 峰时
    SHOULDER = "shoulder"  # 平时
    VALLEY = "valley"   # 谷时
    FLAT = "flat"       # 尖时


class TariffType(str, Enum):
    """电价类型"""
    STEP = "step"           # 阶梯电价
    TIME_OF_USE = "time_of_use"  # 峰谷电价
    FLAT = "flat"           # 统一电价


class AnomalyType(str, Enum):
    """异常类型"""
    SUDDEN_SPIKE = "sudden_spike"
    SUDDEN_DROP = "sudden_drop"
    TIER_EXCEEDED = "tier_exceeded"
    SEASONAL_ANOMALY = "seasonal_anomaly"
    UNUSUAL_PATTERN = "unusual_pattern"


class Severity(str, Enum):
    """严重程度"""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class CustomerEntity:
    """用户实体"""
    customer_id: str
    name: str
    address: str
    meter_id: Optional[str] = None
    phone: Optional[str] = None
    # 本体属性
    ontology_class: str = "http://electricity-bill-ontology.org/Customer"


@dataclass
class UsageEntity:
    """用电量实体"""
    period_start: date
    period_end: date
    total_kwh: float
    peak_kwh: Optional[float] = None
    valley_kwh: Optional[float] = None
    flat_kwh: Optional[float] = None
    shoulder_kwh: Optional[float] = None
    # 本体属性
    time_of_day_breakdown: Dict[TimeOfDay, float] = field(default_factory=dict)
    ontology_class: str = "http://electricity-bill-ontology.org/ElectricityUsage"

    @property
    def days(self) -> int:
        """计费天数"""
        return (self.period_end - self.period_start).days + 1

    @property
    def avg_daily_kwh(self) -> float:
        """日均用电量"""
        return self.total_kwh / max(self.days, 1)


@dataclass
class TariffEntity:
    """电价实体"""
    tariff_type: TariffType
    tier1_limit: Optional[float] = None   # 阶梯1上限(kWh)
    tier1_price: Optional[float] = None
    tier2_limit: Optional[float] = None
    tier2_price: Optional[float] = None
    tier3_price: Optional[float] = None
    peak_price: Optional[float] = None
    valley_price: Optional[float] = None
    flat_price: Optional[float] = None
    shoulder_price: Optional[float] = None
    # 本体属性
    ontology_class: str = "http://electricity-bill-ontology.org/Tariff"


@dataclass
class BillEntity:
    """账单实体"""
    bill_id: str
    customer: CustomerEntity
    usage: UsageEntity
    tariff: TariffEntity
    total_cost: float
    tier1_cost: Optional[float] = None
    tier2_cost: Optional[float] = None
    tier3_cost: Optional[float] = None
    previous_balance: float = 0.0
    current_balance: float = 0.0
    payment_due: Optional[date] = None
    issue_date: Optional[date] = None
    # 本体属性
    ontology_class: str = "http://electricity-bill-ontology.org/Bill"
    relations: List[Dict[str, str]] = field(default_factory=list)

    def to_knowledge_graph(self) -> Dict[str, Any]:
        """转换为知识图谱三元组"""
        triples = [
            {"subject": self.bill_id, "predicate": "rdf:type", "object": "Bill"},
            {"subject": self.bill_id, "predicate": "belongsTo", "object": self.customer.customer_id},
            {"subject": self.bill_id, "predicate": "hasUsage", "object": f"{self.bill_id}_usage"},
            {"subject": self.bill_id, "predicate": "appliesTariff", "object": f"{self.bill_id}_tariff"},
            {"subject": self.bill_id, "predicate": "totalCost", "object": str(self.total_cost)},
        ]
        return {
            "bill_id": self.bill_id,
            "triples": triples,
            "customer": {
                "id": self.customer.customer_id,
                "name": self.customer.name,
                "address": self.customer.address,
            },
            "usage": {
                "period": f"{self.usage.period_start} ~ {self.usage.period_end}",
                "total_kwh": self.usage.total_kwh,
                "avg_daily": round(self.usage.avg_daily_kwh, 2),
            },
            "cost": {
                "total": self.total_cost,
                "tier1": self.tier1_cost,
                "tier2": self.tier2_cost,
                "tier3": self.tier3_cost,
            }
        }


@dataclass
class AnomalyEntity:
    """异常实体"""
    anomaly_id: str
    anomaly_type: AnomalyType
    severity: Severity
    description: str
    bill_id: str
    detected_at: datetime
    expected_value: Optional[float] = None
    actual_value: Optional[float] = None
    suggestion: Optional[str] = None
    # 本体属性
    ontology_class: str = "http://electricity-bill-ontology.org/Anomaly"


@dataclass
class ApplianceEntity:
    """用电设备实体"""
    appliance_id: str
    name: str
    category: str
    power_rating: float  # W
    estimated_monthly_kwh: float
    # 本体属性
    ontology_class: str = "http://electricity-bill-ontology.org/Appliance"


class BillOntology:
    """
    电费账单本体管理器

    支持两种存储模式：
    1. 内存模式 (typedb_client=None)
    2. TypeDB 图数据库模式 (typedb_client=TypeDBClient)

    Attributes:
        use_typedb: 是否使用 TypeDB
        typedb_address: TypeDB 服务器地址
        typedb_database: 数据库名称
    """

    # 默认配置
    DEFAULT_TYPEDB_ADDRESS = "localhost:1729"
    DEFAULT_TYPEDB_DATABASE = "electricity_bill_ontology"

    def __init__(self, typedb_address: str = None, typedb_database: str = None):
        """
        初始化本体管理器

        Args:
            typedb_address: TypeDB 服务器地址，默认为 localhost:1729
            typedb_database: 数据库名称，默认为 electricity_bill_ontology
        """
        self.bills: List[BillEntity] = []
        self.anomalies: List[AnomalyEntity] = []
        self.appliances: List[ApplianceEntity] = []
        self.customers: Dict[str, CustomerEntity] = {}

        # TypeDB 配置
        self.typedb_address = typedb_address or os.getenv("TYPEDB_ADDRESS", self.DEFAULT_TYPEDB_ADDRESS)
        self.typedb_database = typedb_database or os.getenv("TYPEDB_DATABASE", self.DEFAULT_TYPEDB_DATABASE)
        self._typedb_client = None
        self._typedb_session = None
        self.use_typedb = False

        # 尝试连接 TypeDB
        self._init_typedb()

    def _init_typedb(self) -> bool:
        """
        初始化 TypeDB 连接

        Returns:
            是否成功连接
        """
        if not TYPEDB_AVAILABLE:
            print("TypeDB SDK 未安装，将使用内存模式")
            return False

        try:
            # 创建 TypeDB Core 客户端
            self._typedb_client = TypeDB.core(self.typedb_address)

            # 检查数据库是否存在
            if self._typedb_client.databases().contains(self.typedb_database):
                # 创建数据会话
                self._typedb_session = self._typedb_client.session(
                    self.typedb_database,
                    SessionType.DATA
                )
                self.use_typedb = True
                print(f"已连接到 TypeDB: {self.typedb_address}/{self.typedb_database}")
                return True
            else:
                print(f"TypeDB 数据库 {self.typedb_database} 不存在，请先创建")
                return False

        except Exception as e:
            print(f"TypeDB 连接失败: {e}，将使用内存模式")
            self.use_typedb = False
            return False

    def _typedb_write(self, query: str) -> bool:
        """
        执行 TypeDB 写操作

        Args:
            query: Graql 插入/更新查询

        Returns:
            是否成功
        """
        if not self.use_typedb or not self._typedb_session:
            return False

        try:
            with self._typedb_session.transaction().write() as transaction:
                transaction.query().insert(query)
                transaction.commit()
                return True
        except Exception as e:
            print(f"TypeDB 写操作失败: {e}")
            return False

    def _typedb_read(self, query: str) -> List[Dict[str, Any]]:
        """
        执行 TypeDB 读操作

        Args:
            query: Graql 查询

        Returns:
            查询结果列表
        """
        if not self.use_typedb or not self._typedb_session:
            return []

        try:
            with self._typedb_session.transaction().read() as transaction:
                return list(transaction.query().fetch(query))
        except Exception as e:
            print(f"TypeDB 读操作失败: {e}")
            return []

    def _build_bill_insert_query(self, bill: BillEntity) -> str:
        """构建账单插入 Graql 查询"""
        period_start = bill.usage.period_start.isoformat()
        period_end = bill.usage.period_end.isoformat()

        # 基础账单属性
        attrs = [
            f'has bill_id "{bill.bill_id}"',
            f'has total_cost {bill.total_cost}',
            f'has total_kwh {bill.usage.total_kwh}',
            f'has billing_period_start {period_start}',
            f'has billing_period_end {period_end}',
            f'has days {bill.usage.days}',
            f'has avg_daily_kwh {bill.usage.avg_daily_kwh:.2f}',
            f'has payment_status "pending"',
        ]

        # 峰谷用电（如果有）
        peak_query = ""
        valley_query = ""
        flat_query = ""

        if bill.usage.peak_kwh:
            peak_query = f'''
                $pu isa peak-usage, has kwh {bill.usage.peak_kwh};
                (record: $b, peak: $pu) isa usage-record;'''
            attrs.append(f'has peak_kwh {bill.usage.peak_kwh}')

        if bill.usage.valley_kwh:
            valley_query = f'''
                $vu isa valley-usage, has kwh {bill.usage.valley_kwh};
                (record: $b, valley: $vu) isa usage-record;'''
            attrs.append(f'has valley_kwh {bill.usage.valley_kwh}')

        if bill.usage.flat_kwh:
            flat_query = f'''
                $fu isa flat-usage, has kwh {bill.usage.flat_kwh};
                (record: $b, flat: $fu) isa usage-record;'''
            attrs.append(f'has flat_kwh {bill.usage.flat_kwh}')

        # 构建查询
        attrs_str = ',\n                '.join(attrs)
        query = f'''
            insert $c isa customer, has customer_id "{bill.customer.customer_id}",
                has customer_name "{bill.customer.name}",
                has address "{bill.customer.address}";

            $b isa monthly-bill,
                {attrs_str};{peak_query}{valley_query}{flat_query}

            (owner: $c, owned: $b) isa bill-ownership;
        '''

        return query

    def _build_anomaly_insert_query(self, anomaly: AnomalyEntity) -> str:
        """构建异常插入 Graql 查询"""
        attrs = [
            f'has anomaly_id "{anomaly.anomaly_id}"',
            f'has anomaly_type "{anomaly.anomaly_type.value}"',
            f'has severity "{anomaly.severity.value}"',
            f'has description "{anomaly.description}"',
            f'has detected_at "{anomaly.detected_at.isoformat()}"',
        ]

        if anomaly.suggestion:
            attrs.append(f'has suggestion "{anomaly.suggestion}"')
        if anomaly.expected_value:
            attrs.append(f'has expected_value {anomaly.expected_value}')
        if anomaly.actual_value:
            attrs.append(f'has actual_value {anomaly.actual_value}')

        attrs_str = ',\n                '.join(attrs)

        query = f'''
            $a isa anomaly,
                {attrs_str};

            $b has bill_id "{anomaly.bill_id}";

            (detected: $a, bill: $b) isa anomaly-detection;
        '''

        return query

    def add_bill(self, bill: BillEntity):
        """
        添加账单到本体

        Args:
            bill: 账单实体

        同时保存到内存和 TypeDB（如果已连接）
        """
        self.bills.append(bill)
        self.customers[bill.customer.customer_id] = bill.customer

        # 如果使用 TypeDB，同步保存
        if self.use_typedb:
            query = self._build_bill_insert_query(bill)
            self._typedb_write(query)

    def add_anomaly(self, anomaly: AnomalyEntity):
        """
        添加异常到本体

        Args:
            anomaly: 异常实体

        同时保存到内存和 TypeDB（如果已连接）
        """
        self.anomalies.append(anomaly)

        # 如果使用 TypeDB，同步保存
        if self.use_typedb:
            query = self._build_anomaly_insert_query(anomaly)
            self._typedb_write(query)

    def get_customer_bills(self, customer_id: str) -> List[BillEntity]:
        """
        获取用户的所有账单

        优先从内存获取，如果内存为空且使用 TypeDB，则从图数据库查询
        """
        # 优先从内存获取
        memory_bills = [b for b in self.bills if b.customer.customer_id == customer_id]

        if memory_bills or not self.use_typedb:
            return memory_bills

        # 从 TypeDB 查询
        query = f'''
            match $c has customer_id "{customer_id}";
            $r (owner: $c, owned: $b) is bill-ownership;
            $b has bill_id $bid, has total_kwh $kwh, has total_cost $cost,
                has billing_period_start $start, has billing_period_end $end;
            fetch $b: bid, kwh, cost, start, end;
        '''

        results = self._typedb_read(query)

        # 转换结果为 BillEntity（简化版）
        from ontology.bill_ontology import CustomerEntity, UsageEntity, TariffEntity, TariffType

        bills = []
        for r in results:
            b = r.get("b", {})
            bill_data = b.get("bill_id", {})

            usage = UsageEntity(
                period_start=date.fromisoformat(str(b.get("billing_period_start", date.today()))),
                period_end=date.fromisoformat(str(b.get("billing_period_end", date.today()))),
                total_kwh=float(b.get("total_kwh", 0)),
            )

            customer = CustomerEntity(
                customer_id=customer_id,
                name="",
                address="",
            )

            tariff = TariffEntity(tariff_type=TariffType.STEP)

            bill = BillEntity(
                bill_id=str(bill_data),
                customer=customer,
                usage=usage,
                tariff=tariff,
                total_cost=float(b.get("total_cost", 0)),
            )
            bills.append(bill)

        return bills

    def get_bill_by_id(self, bill_id: str) -> Optional[BillEntity]:
        """根据ID获取账单"""
        for bill in self.bills:
            if bill.bill_id == bill_id:
                return bill
        return None

    def get_monthly_trend(self, customer_id: str) -> List[Dict[str, Any]]:
        """获取用户月度用电趋势"""
        bills = self.get_customer_bills(customer_id)
        bills.sort(key=lambda b: b.usage.period_start)
        return [
            {
                "month": b.usage.period_start.strftime("%Y-%m"),
                "kwh": b.usage.total_kwh,
                "cost": b.total_cost,
                "avg_daily": b.usage.avg_daily_kwh,
            }
            for b in bills
        ]

    def get_seasonal_comparison(self, customer_id: str) -> Dict[str, Any]:
        """获取季节性对比数据"""
        bills = self.get_customer_bills(customer_id)
        seasons = {"spring": [], "summer": [], "autumn": [], "winter": []}
        for bill in bills:
            month = bill.usage.period_start.month
            if month in [3, 4, 5]:
                seasons["spring"].append(bill.usage.total_kwh)
            elif month in [6, 7, 8]:
                seasons["summer"].append(bill.usage.total_kwh)
            elif month in [9, 10, 11]:
                seasons["autumn"].append(bill.usage.total_kwh)
            else:
                seasons["winter"].append(bill.usage.total_kwh)

        import numpy as np
        return {
            season: {
                "avg": round(np.mean(vals), 2) if vals else 0,
                "max": round(max(vals), 2) if vals else 0,
                "min": round(min(vals), 2) if vals else 0,
            }
            for season, vals in seasons.items()
        }

    def query(self, query_type: str, params: Dict[str, Any] = None) -> Any:
        """本体查询接口"""
        params = params or {}
        customer_id = params.get("customer_id")

        if query_type == "monthly_trend":
            return self.get_monthly_trend(customer_id)
        elif query_type == "seasonal_comparison":
            return self.get_seasonal_comparison(customer_id)
        elif query_type == "latest_bill":
            bills = self.get_customer_bills(customer_id)
            return bills[-1] if bills else None
        elif query_type == "all_bills":
            return self.get_customer_bills(customer_id)
        elif query_type == "anomalies":
            return [a for a in self.anomalies if a.bill_id.startswith(customer_id)]
        elif query_type == "total_cost_year":
            bills = self.get_customer_bills(customer_id)
            year = params.get("year", datetime.now().year)
            return sum(b.total_cost for b in bills if b.usage.period_start.year == year)
        else:
            return None

    def query_graph(self, graql: str) -> List[Dict[str, Any]]:
        """
        直接执行 Graql 查询

        Args:
            graql: Graql 查询语句

        Returns:
            查询结果
        """
        return self._typedb_read(graql)

    def to_rdf_triples(self) -> List[Dict[str, str]]:
        """导出为RDF三元组"""
        triples = []
        for bill in self.bills:
            kg = bill.to_knowledge_graph()
            triples.extend(kg["triples"])
        return triples

    def close(self):
        """关闭 TypeDB 连接"""
        if self._typedb_session:
            self._typedb_session.close()
        if self._typedb_client:
            self._typedb_client.close()

    def __del__(self):
        """析构时关闭连接"""
        try:
            self.close()
        except:
            pass
