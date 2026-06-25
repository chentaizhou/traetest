"""
电费账单本体模型 (Electricity Bill Ontology)
基于 OWL-inspired 的轻量级本体，描述电费账单领域的知识结构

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
from typing import List, Optional, Dict, Any
from datetime import datetime, date
from enum import Enum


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
    """电费账单本体管理器"""

    def __init__(self):
        self.bills: List[BillEntity] = []
        self.anomalies: List[AnomalyEntity] = []
        self.appliances: List[ApplianceEntity] = []
        self.customers: Dict[str, CustomerEntity] = {}

    def add_bill(self, bill: BillEntity):
        """添加账单到本体"""
        self.bills.append(bill)
        self.customers[bill.customer.customer_id] = bill.customer

    def add_anomaly(self, anomaly: AnomalyEntity):
        """添加异常到本体"""
        self.anomalies.append(anomaly)

    def get_customer_bills(self, customer_id: str) -> List[BillEntity]:
        """获取用户的所有账单"""
        return [b for b in self.bills if b.customer.customer_id == customer_id]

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

    def to_rdf_triples(self) -> List[Dict[str, str]]:
        """导出为RDF三元组"""
        triples = []
        for bill in self.bills:
            kg = bill.to_knowledge_graph()
            triples.extend(kg["triples"])
        return triples
