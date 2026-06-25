"""
电费账单智能体核心
整合本体、LLM、异常检测，提供自然语言交互能力
支持 TypeDB 图数据库和 MySQL 业务数据库持久化
"""

import os
import json
from typing import List, Dict, Any, Optional, Iterator
from datetime import datetime, date

from ontology.bill_ontology import BillOntology, BillEntity, CustomerEntity, UsageEntity, TariffEntity, TariffType
from ontology.bill_ontology import AnomalyEntity, AnomalyType, Severity
from llm.llm_client import LLMClient, LLMConfig
from anomaly.detector import AnomalyDetector
from parser.shaanxi_parser import ShaanxiBillParser, MockBillGenerator

# MySQL 相关导入（可选）
try:
    from mysql.database import MySQLConfig, MySQLManager, BillRepository
    MYSQL_AVAILABLE = True
except ImportError:
    MYSQL_AVAILABLE = False


class ElectricityBillAgent:
    """
    电费账单智能体

    功能：
    1. 接收并解析国网陕西电费账单
    2. 构建电费账单本体知识库（内存 + TypeDB）
    3. 业务数据持久化到 MySQL
    4. 自然语言问答
    5. 用电异常分析与提示
    6. 基于本体的智能建议
    """

    def __init__(self, llm_config: Optional[LLMConfig] = None,
                 typedb_address: str = None, typedb_database: str = None,
                 mysql_config: Optional[MySQLConfig] = None,
                 use_mysql: bool = None):
        """
        初始化智能体

        Args:
            llm_config: LLM 配置
            typedb_address: TypeDB 服务器地址
            typedb_database: TypeDB 数据库名称
            mysql_config: MySQL 配置
            use_mysql: 是否启用 MySQL（默认从环境变量读取）
        """
        # TypeDB 配置
        self.typedb_address = typedb_address or os.getenv("TYPEDB_ADDRESS")
        self.typedb_database = typedb_database or os.getenv("TYPEDB_DATABASE")

        # MySQL 配置
        self.use_mysql = use_mysql if use_mysql is not None else bool(os.getenv("MYSQL_HOST"))
        self._mysql_manager = None
        self._mysql_repo = None

        if self.use_mysql and MYSQL_AVAILABLE:
            self._init_mysql(mysql_config)

        # 初始化本体（带 TypeDB 支持）
        self.ontology = BillOntology(
            typedb_address=self.typedb_address,
            typedb_database=self.typedb_database
        )

        self.parser = ShaanxiBillParser()
        self.llm = LLMClient(llm_config)
        self.detector = AnomalyDetector(self.ontology)
        self._ontology_context = self._build_ontology_context()

    def _init_mysql(self, config: Optional[MySQLConfig] = None) -> bool:
        """初始化 MySQL 连接"""
        try:
            self._mysql_manager = MySQLManager(config)
            if self._mysql_manager.connect():
                self._mysql_manager.create_tables()
                self._mysql_repo = BillRepository(self._mysql_manager)
                print("MySQL 连接成功，业务数据将持久化到数据库")
                return True
            else:
                self.use_mysql = False
                return False
        except Exception as e:
            print(f"MySQL 初始化失败: {e}")
            self.use_mysql = False
            return False

    def _get_mysql_repo(self) -> Optional[BillRepository]:
        """获取 MySQL 数据仓库"""
        return self._mysql_repo if self.use_mysql else None

    def _build_ontology_context(self) -> str:
        """构建本体上下文描述"""
        return """# 电费账单本体知识

## 核心概念

### 1. 用户 (Customer)
- 用户编号、用户名称、用电地址
- 一个用户对应多份账单

### 2. 账单 (Bill)
- 计费期间、总电量、总电费
- 关联：用户、用电量、电价规则

### 3. 用电量 (ElectricityUsage)
- 总电量(kWh)、峰电量、谷电量、平电量
- 日均用电量、计费天数

### 4. 电价 (Tariff)
- 阶梯电价：一阶(≤2160度, 0.4983元)、二阶(2161-4200度, 0.5483元)、三阶(>4200度, 0.7983元)
- 峰谷电价：峰时(8-11,14-17,19-22)、谷时(23-7)

### 5. 异常 (Anomaly)
- 用电突增/突降、阶梯越级、季节性异常、峰谷比例异常

## 陕西居民电价政策
- 阶梯电价按年累计：
  - 第一阶梯：2160度及以下，0.4983元/度
  - 第二阶梯：2161-4200度，0.5483元/度
  - 第三阶梯：4200度以上，0.7983元/度
- 可选择执行峰谷电价（需单独申请）

## 用电分析维度
- 月度趋势分析
- 季节性对比
- 设备用电占比
- 峰谷用电优化
- 阶梯电价预警
"""

    def load_mock_data(self, customer_id: str = "61010412345678", months: int = 6) -> int:
        """
        加载模拟账单数据

        数据将同时保存到：
        1. 内存本体
        2. TypeDB（如果已连接）
        3. MySQL（如果已连接）

        Args:
            customer_id: 用户ID
            months: 月数

        Returns:
            成功加载的账单数量
        """
        mock_bills = MockBillGenerator.generate_bills(customer_id, months)

        # 保存到内存本体和 TypeDB
        for bill_data in mock_bills:
            result = self.parser.parse_dict(bill_data)
            if result.success and result.bill:
                self.ontology.add_bill(result.bill)

        # 保存到 MySQL（如果启用）
        mysql_count = 0
        if self.use_mysql and self._mysql_repo:
            mysql_count = self._mysql_repo.batch_insert_bills(mock_bills)

        return len(mock_bills)

    def parse_bill(self, bill_text: str, format_type: str = "text") -> Dict[str, Any]:
        """
        解析账单

        Args:
            bill_text: 账单文本内容
            format_type: 格式类型 (text, csv, dict)

        Returns:
            解析结果
        """
        if format_type == "text":
            result = self.parser.parse_text(bill_text)
        elif format_type == "csv":
            result = self.parser.parse_csv(bill_text)
        elif format_type == "dict":
            import ast
            try:
                data = ast.literal_eval(bill_text)
            except:
                data = json.loads(bill_text)
            result = self.parser.parse_dict(data)
        else:
            return {"success": False, "error": f"不支持的格式: {format_type}"}

        if result.success and result.bill:
            self.ontology.add_bill(result.bill)
            return {
                "success": True,
                "bill_id": result.bill.bill_id,
                "customer": result.bill.customer.name,
                "period": f"{result.bill.usage.period_start} ~ {result.bill.usage.period_end}",
                "total_kwh": result.bill.usage.total_kwh,
                "total_cost": result.bill.total_cost,
            }
        else:
            return {
                "success": False,
                "error": result.error_message or "解析失败",
            }

    def chat(self, message: str, customer_id: Optional[str] = None, stream: bool = False) -> str:
        """
        自然语言对话

        Args:
            message: 用户消息
            customer_id: 用户ID（可选，用于关联历史数据）
            stream: 是否流式返回

        Returns:
            回复文本
        """
        # 构建上下文
        context = self._build_chat_context(customer_id)

        # 构建消息
        system_prompt = f"""你是一位专业的电费账单智能助手，精通电力系统、电价政策和用电优化。

{self._ontology_context}

当前用户数据上下文：
{context}

回答要求：
1. 使用中文，语言简洁专业
2. 基于事实和数据进行分析
3. 对异常情况进行明确标注和解释
4. 提供具体、可执行的建议
5. 涉及专业术语时进行通俗解释
6. 如果不确定，诚实说明
"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": message},
        ]

        if stream:
            return self.llm.chat_stream(messages)
        else:
            return self.llm.chat(messages)

    def analyze_bill(self, bill_id: Optional[str] = None, customer_id: Optional[str] = None) -> str:
        """
        分析账单

        Args:
            bill_id: 账单ID（可选，默认最新账单）
            customer_id: 用户ID

        Returns:
            分析报告
        """
        if bill_id:
            bill = self.ontology.get_bill_by_id(bill_id)
        elif customer_id:
            bills = self.ontology.get_customer_bills(customer_id)
            bill = bills[-1] if bills else None
        else:
            return "请提供账单ID或用户ID"

        if not bill:
            return "未找到指定账单"

        # 构建账单数据
        bill_data = bill.to_knowledge_graph()

        # 添加历史趋势
        if customer_id:
            trend = self.ontology.get_monthly_trend(customer_id)
            bill_data["history_trend"] = trend[-6:]  # 近6个月

        # 添加异常检测结果
        detection = self.detector.detect(customer_id or bill.customer.customer_id)
        bill_data["anomalies"] = [
            {
                "type": a.anomaly_type.value,
                "severity": a.severity.value,
                "description": a.description,
                "suggestion": a.suggestion,
            }
            for a in detection.anomalies
        ]
        bill_data["risk_score"] = detection.risk_score

        return self.llm.analyze_bill_with_ontology(
            bill_data=bill_data,
            ontology_context=self._ontology_context,
        )

    def detect_anomalies(self, customer_id: str) -> Dict[str, Any]:
        """
        检测用电异常

        Args:
            customer_id: 用户ID

        Returns:
            异常检测结果
        """
        result = self.detector.detect(customer_id)

        return {
            "risk_score": result.risk_score,
            "summary": result.summary,
            "anomaly_count": len(result.anomalies),
            "anomalies": [
                {
                    "id": a.anomaly_id,
                    "type": a.anomaly_type.value,
                    "severity": a.severity.value,
                    "description": a.description,
                    "suggestion": a.suggestion,
                    "expected": a.expected_value,
                    "actual": a.actual_value,
                }
                for a in result.anomalies
            ],
        }

    def get_insights(self, customer_id: str) -> List[Dict[str, Any]]:
        """
        获取智能洞察

        Args:
            customer_id: 用户ID

        Returns:
            洞察列表
        """
        bills = self.ontology.get_customer_bills(customer_id)
        if not bills:
            return []

        insights = []

        # 1. 趋势洞察
        trend = self.ontology.get_monthly_trend(customer_id)
        if len(trend) >= 2:
            latest = trend[-1]
            previous = trend[-2]
            change = ((latest["kwh"] - previous["kwh"]) / previous["kwh"] * 100) if previous["kwh"] > 0 else 0

            if abs(change) > 10:
                insights.append({
                    "category": "trend",
                    "title": "用电量环比变化明显",
                    "description": f"本月用电 {latest['kwh']:.1f} kWh，较上月{'增长' if change > 0 else '下降'} {abs(change):.1f}%",
                    "action": "查看详细用电明细，确认变化原因" if change > 0 else "保持良好的节电习惯",
                })

        # 2. 阶梯电价预警
        total_yearly = sum(b.usage.total_kwh for b in bills if b.usage.period_start.year == datetime.now().year)
        if total_yearly > 1800:
            remaining = 2160 - total_yearly
            if remaining > 0:
                insights.append({
                    "category": "warning",
                    "title": "阶梯电价预警",
                    "description": f"本年累计用电 {total_yearly:.0f} kWh，距离第二阶梯还剩 {remaining:.0f} kWh",
                    "action": "注意控制用电，避免进入高价阶梯",
                })
            elif total_yearly > 3600:
                remaining = 4200 - total_yearly
                if remaining > 0:
                    insights.append({
                        "category": "warning",
                        "title": "即将进入第三阶梯",
                        "description": f"本年累计用电 {total_yearly:.0f} kWh，距离第三阶梯还剩 {remaining:.0f} kWh",
                        "action": "强烈建议采取节电措施，第三阶梯电价比第一阶梯高60%",
                    })
                else:
                    insights.append({
                        "category": "alert",
                        "title": "已进入第三阶梯电价",
                        "description": f"本年累计用电 {total_yearly:.0f} kWh，当前执行第三阶梯电价 0.7983元/度",
                        "action": "立即采取节电措施，或考虑申请峰谷电价",
                    })

        # 3. 季节性洞察
        seasonal = self.ontology.get_seasonal_comparison(customer_id)
        current_month = datetime.now().month
        current_season = "summer" if current_month in [6, 7, 8] else "winter" if current_month in [12, 1, 2] else "transition"

        if current_season == "summer" and seasonal.get("summer", {}).get("avg", 0) > seasonal.get("spring", {}).get("avg", 0) * 1.5:
            insights.append({
                "category": "saving",
                "title": "夏季空调用电优化",
                "description": "夏季用电显著高于春季，空调是主要耗电设备",
                "action": "建议空调设置26°C，定期清洗滤网，使用风扇辅助降温",
            })

        # 4. 峰谷优化建议
        latest_bill = bills[-1] if bills else None
        if latest_bill and latest_bill.usage.peak_kwh and latest_bill.usage.valley_kwh:
            peak_ratio = latest_bill.usage.peak_kwh / (latest_bill.usage.peak_kwh + latest_bill.usage.valley_kwh)
            if peak_ratio > 0.5:
                insights.append({
                    "category": "saving",
                    "title": "峰谷用电优化空间",
                    "description": f"峰时用电占比 {peak_ratio * 100:.1f}%，有优化空间",
                    "action": "将洗衣机、热水器等调整至谷时段（23:00-7:00）使用",
                })

        return insights

    def _build_chat_context(self, customer_id: Optional[str] = None) -> str:
        """构建对话上下文"""
        if not customer_id:
            return "暂无用户数据"

        bills = self.ontology.get_customer_bills(customer_id)
        if not bills:
            return "该用户暂无账单数据"

        latest = bills[-1]
        trend = self.ontology.get_monthly_trend(customer_id)

        context = f"""用户: {latest.customer.name} ({customer_id})
最新账单: {latest.usage.period_start.strftime('%Y年%m月')}
- 用电量: {latest.usage.total_kwh:.1f} kWh
- 电费: ¥{latest.total_cost:.2f}
- 日均: {latest.usage.avg_daily_kwh:.2f} kWh
- 计费天数: {latest.usage.days} 天

历史数据: {len(bills)} 个月
近6个月趋势: {[f"{t['month']}: {t['kwh']:.0f}kWh" for t in trend[-6:]]}
"""
        return context

    def export_knowledge_graph(self, customer_id: Optional[str] = None) -> List[Dict[str, str]]:
        """
        导出知识图谱

        Args:
            customer_id: 用户ID（可选，导出全部）

        Returns:
            RDF 三元组列表
        """
        if customer_id:
            bills = self.ontology.get_customer_bills(customer_id)
            temp_ontology = BillOntology()
            for bill in bills:
                temp_ontology.add_bill(bill)
            return temp_ontology.to_rdf_triples()
        return self.ontology.to_rdf_triples()
