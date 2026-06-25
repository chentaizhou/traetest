"""
国网陕西省电力公司电费账单解析器
支持解析文本、CSV、PDF（通过OCR文本）等格式的账单

国网陕西账单典型字段：
- 用户编号
- 用户名称
- 用电地址
- 计费期间
- 总电量
- 总电费
- 峰电量/谷电量
- 阶梯电量（一阶/二阶/三阶）
- 阶梯电费
- 上期余额/本期余额
"""

import re
import csv
import json
from typing import Dict, Any, Optional, List
from datetime import datetime, date
from dataclasses import dataclass

from ontology.bill_ontology import (
    BillEntity, CustomerEntity, UsageEntity, TariffEntity,
    TariffType, TimeOfDay
)


@dataclass
class ParsedBillResult:
    """解析结果"""
    success: bool
    bill: Optional[BillEntity] = None
    raw_data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None


class ShaanxiBillParser:
    """国网陕西电费账单解析器"""

    # 字段映射：多种可能的字段名 -> 标准字段名
    FIELD_ALIASES = {
        "customer_id": ["用户编号", "户号", "客户编号", "用户号", "customer_id"],
        "customer_name": ["用户名称", "户名", "客户名称", "姓名", "customer_name"],
        "address": ["用电地址", "地址", "户址", "address"],
        "meter_id": ["电表编号", "表号", "meter_id"],
        "period_start": ["计费起始日", "起始日期", "开始日期", "period_start"],
        "period_end": ["计费终止日", "终止日期", "结束日期", "period_end"],
        "billing_period": ["计费期间", "用电期间", "结算期间", "billing_period"],
        "total_kwh": ["总电量", "用电量", "本期电量", "total_kwh", "电量合计"],
        "total_cost": ["总电费", "电费合计", "应交电费", "total_cost", "金额合计"],
        "peak_kwh": ["峰电量", "峰时电量", "高峰电量", "peak_kwh"],
        "valley_kwh": ["谷电量", "谷时电量", "低谷电量", "valley_kwh"],
        "flat_kwh": ["平电量", "平时电量", "flat_kwh"],
        "tier1_kwh": ["一阶电量", "第一阶梯", "阶梯一", "tier1_kwh"],
        "tier2_kwh": ["二阶电量", "第二阶梯", "阶梯二", "tier2_kwh"],
        "tier3_kwh": ["三阶电量", "第三阶梯", "阶梯三", "tier3_kwh"],
        "tier1_cost": ["一阶电费", "阶梯一电费", "tier1_cost"],
        "tier2_cost": ["二阶电费", "阶梯二电费", "tier2_cost"],
        "tier3_cost": ["三阶电费", "阶梯三电费", "tier3_cost"],
        "previous_balance": ["上期余额", "上期结转", "previous_balance"],
        "current_balance": ["本期余额", "本期结转", "current_balance"],
        "payment_due": ["缴费截止日期", "截止日期", "payment_due"],
    }

    def __init__(self):
        self.field_patterns = self._compile_patterns()

    def _compile_patterns(self) -> Dict[str, re.Pattern]:
        """编译正则表达式模式"""
        patterns = {}
        # 用电量模式：数字 + kWh/度/千瓦时
        patterns["kwh_value"] = re.compile(r'(\d+\.?\d*)\s*(kWh|度|千瓦时)')
        # 金额模式：¥/元 + 数字
        patterns["money_value"] = re.compile(r'[¥￥]?\s*(\d+\.?\d*)\s*元?')
        # 日期模式：YYYY-MM-DD 或 YYYY年MM月DD日
        patterns["date"] = re.compile(r'(\d{4})[-年/](\d{1,2})[-月/](\d{1,2})')
        # 期间模式：YYYY.MM.DD - YYYY.MM.DD
        patterns["period"] = re.compile(r'(\d{4}[\./]\d{1,2}[\./]\d{1,2})\s*[-~至]\s*(\d{4}[\./]\d{1,2}[\./]\d{1,2})')
        return patterns

    def parse_text(self, text: str) -> ParsedBillResult:
        """解析文本格式的账单"""
        try:
            raw_data = self._extract_from_text(text)
            bill = self._build_bill_entity(raw_data)
            return ParsedBillResult(success=True, bill=bill, raw_data=raw_data)
        except Exception as e:
            return ParsedBillResult(success=False, error_message=str(e))

    def parse_csv(self, csv_text: str) -> ParsedBillResult:
        """解析 CSV 格式的账单"""
        try:
            reader = csv.DictReader(csv_text.strip().split('\n'))
            rows = list(reader)
            if not rows:
                return ParsedBillResult(success=False, error_message="CSV 文件为空")

            raw_data = self._normalize_csv_data(rows[0])
            bill = self._build_bill_entity(raw_data)
            return ParsedBillResult(success=True, bill=bill, raw_data=raw_data)
        except Exception as e:
            return ParsedBillResult(success=False, error_message=str(e))

    def parse_dict(self, data: Dict[str, Any]) -> ParsedBillResult:
        """解析字典格式的账单数据"""
        try:
            raw_data = self._normalize_dict(data)
            bill = self._build_bill_entity(raw_data)
            return ParsedBillResult(success=True, bill=bill, raw_data=raw_data)
        except Exception as e:
            return ParsedBillResult(success=False, error_message=str(e))

    def _extract_from_text(self, text: str) -> Dict[str, Any]:
        """从文本中提取账单字段"""
        data = {}
        lines = text.split('\n')

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # 尝试匹配已知字段
            for standard_field, aliases in self.FIELD_ALIASES.items():
                for alias in aliases:
                    if alias in line:
                        value = self._extract_value(line, standard_field)
                        if value is not None:
                            data[standard_field] = value
                        break

        # 尝试提取期间
        period_match = self.field_patterns["period"].search(text)
        if period_match:
            data["period_start"] = self._parse_date(period_match.group(1))
            data["period_end"] = self._parse_date(period_match.group(2))

        # 尝试提取总电量
        if "total_kwh" not in data:
            kwh_match = self.field_patterns["kwh_value"].search(text)
            if kwh_match:
                data["total_kwh"] = float(kwh_match.group(1))

        # 尝试提取总电费
        if "total_cost" not in data:
            cost_matches = list(self.field_patterns["money_value"].finditer(text))
            if cost_matches:
                # 通常最大的金额是总电费
                data["total_cost"] = max(float(m.group(1)) for m in cost_matches)

        return data

    def _extract_value(self, line: str, field_type: str) -> Any:
        """从行中提取值"""
        # 移除字段名部分
        for aliases in self.FIELD_ALIASES.values():
            for alias in aliases:
                line = line.replace(alias, "")
        line = line.strip(':：\s')

        if field_type in ["total_kwh", "peak_kwh", "valley_kwh", "flat_kwh",
                          "tier1_kwh", "tier2_kwh", "tier3_kwh"]:
            match = self.field_patterns["kwh_value"].search(line)
            return float(match.group(1)) if match else None

        elif field_type in ["total_cost", "tier1_cost", "tier2_cost", "tier3_cost",
                            "previous_balance", "current_balance"]:
            match = self.field_patterns["money_value"].search(line)
            return float(match.group(1)) if match else None

        elif field_type in ["period_start", "period_end", "payment_due"]:
            return self._parse_date(line)

        else:
            return line if line else None

    def _parse_date(self, date_str: str) -> Optional[date]:
        """解析日期字符串"""
        date_str = date_str.strip().replace('/', '-').replace('.', '-')
        patterns = [
            "%Y-%m-%d",
            "%Y-%m",
            "%Y%m%d",
        ]
        for pattern in patterns:
            try:
                return datetime.strptime(date_str, pattern).date()
            except ValueError:
                continue
        return None

    def _normalize_csv_data(self, row: Dict[str, str]) -> Dict[str, Any]:
        """规范化 CSV 数据"""
        data = {}
        for standard_field, aliases in self.FIELD_ALIASES.items():
            for alias in aliases:
                if alias in row:
                    value = row[alias].strip()
                    if value:
                        parsed = self._extract_value(value, standard_field)
                        if parsed is not None:
                            data[standard_field] = parsed
                    break
        return data

    def _normalize_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """规范化字典数据"""
        normalized = {}
        for standard_field, aliases in self.FIELD_ALIASES.items():
            for alias in aliases:
                if alias in data and data[alias] is not None:
                    normalized[standard_field] = data[alias]
                    break
        return normalized

    def _build_bill_entity(self, data: Dict[str, Any]) -> BillEntity:
        """构建账单实体"""
        # 构建用户实体
        customer = CustomerEntity(
            customer_id=str(data.get("customer_id", "unknown")),
            name=str(data.get("customer_name", "未知用户")),
            address=str(data.get("address", "")),
            meter_id=str(data.get("meter_id", "")) if data.get("meter_id") else None,
        )

        # 解析期间
        period_start = data.get("period_start")
        period_end = data.get("period_end")

        if isinstance(period_start, str):
            period_start = self._parse_date(period_start)
        if isinstance(period_end, str):
            period_end = self._parse_date(period_end)

        if not period_start or not period_end:
            # 尝试从 billing_period 解析
            bp = data.get("billing_period", "")
            match = self.field_patterns["period"].search(str(bp))
            if match:
                period_start = self._parse_date(match.group(1))
                period_end = self._parse_date(match.group(2))

        if not period_start:
            period_start = date.today()
        if not period_end:
            period_end = date.today()

        # 构建用电实体
        usage = UsageEntity(
            period_start=period_start,
            period_end=period_end,
            total_kwh=float(data.get("total_kwh", 0)),
            peak_kwh=float(data.get("peak_kwh", 0)) if data.get("peak_kwh") else None,
            valley_kwh=float(data.get("valley_kwh", 0)) if data.get("valley_kwh") else None,
            flat_kwh=float(data.get("flat_kwh", 0)) if data.get("flat_kwh") else None,
        )

        # 构建电价实体（陕西阶梯电价示例）
        tariff = TariffEntity(
            tariff_type=TariffType.STEP,
            tier1_limit=2160,   # 年用电量2160度及以下
            tier1_price=0.4983,
            tier2_limit=4200,   # 年用电量2161-4200度
            tier2_price=0.5483,
            tier3_price=0.7983, # 年用电量4200度以上
        )

        # 构建账单实体
        bill_id = f"BILL_{customer.customer_id}_{period_start.strftime('%Y%m')}"

        return BillEntity(
            bill_id=bill_id,
            customer=customer,
            usage=usage,
            tariff=tariff,
            total_cost=float(data.get("total_cost", 0)),
            tier1_cost=float(data.get("tier1_cost", 0)) if data.get("tier1_cost") else None,
            tier2_cost=float(data.get("tier2_cost", 0)) if data.get("tier2_cost") else None,
            tier3_cost=float(data.get("tier3_cost", 0)) if data.get("tier3_cost") else None,
            previous_balance=float(data.get("previous_balance", 0)),
            current_balance=float(data.get("current_balance", 0)),
            payment_due=data.get("payment_due") if isinstance(data.get("payment_due"), date) else None,
        )


class MockBillGenerator:
    """生成模拟的国网陕西电费账单数据（用于演示）"""

    @staticmethod
    def generate_bills(customer_id: str = "61010412345678", months: int = 6) -> List[Dict[str, Any]]:
        """生成近 N 个月的模拟账单数据"""
        import random
        from datetime import timedelta

        bills = []
        base_kwh = 200  # 基础月用电量

        for i in range(months):
            # 计算月份（倒序）
            bill_date = datetime.now().replace(day=1) - timedelta(days=i * 30)
            year, month = bill_date.year, bill_date.month

            # 模拟季节性用电波动
            seasonal_factor = {
                1: 1.5, 2: 1.3, 3: 1.0, 4: 0.8, 5: 0.9, 6: 1.2,
                7: 1.8, 8: 1.9, 9: 1.3, 10: 0.9, 11: 1.1, 12: 1.6,
            }.get(month, 1.0)

            # 随机波动
            random_factor = 0.85 + random.random() * 0.3
            total_kwh = round(base_kwh * seasonal_factor * random_factor, 1)

            # 峰谷分解（假设峰时40%，谷时25%，平时35%）
            peak_kwh = round(total_kwh * 0.4, 1)
            valley_kwh = round(total_kwh * 0.25, 1)
            flat_kwh = round(total_kwh * 0.35, 1)

            # 阶梯电价计算（陕西居民电价示例）
            # 简化计算：假设年累计电量
            year_total = total_kwh * 12  # 简化
            if year_total <= 2160:
                total_cost = round(total_kwh * 0.4983, 2)
                tier1_cost = total_cost
                tier2_cost = 0
                tier3_cost = 0
            elif year_total <= 4200:
                total_cost = round(total_kwh * 0.5483, 2)
                tier1_cost = round(total_kwh * 0.4 * 0.4983, 2)
                tier2_cost = round(total_kwh * 0.6 * 0.5483, 2)
                tier3_cost = 0
            else:
                total_cost = round(total_kwh * 0.65, 2)
                tier1_cost = round(total_kwh * 0.3 * 0.4983, 2)
                tier2_cost = round(total_kwh * 0.3 * 0.5483, 2)
                tier3_cost = round(total_kwh * 0.4 * 0.7983, 2)

            # 生成期间
            period_start = date(year, month, 1)
            if month == 12:
                period_end = date(year + 1, 1, 1) - timedelta(days=1)
            else:
                period_end = date(year, month + 1, 1) - timedelta(days=1)

            bill = {
                "customer_id": customer_id,
                "customer_name": "张三",
                "address": "陕西省西安市雁塔区XX路XX号",
                "billing_period": f"{period_start} ~ {period_end}",
                "period_start": str(period_start),
                "period_end": str(period_end),
                "total_kwh": total_kwh,
                "total_cost": total_cost,
                "peak_kwh": peak_kwh,
                "valley_kwh": valley_kwh,
                "flat_kwh": flat_kwh,
                "tier1_cost": tier1_cost,
                "tier2_cost": tier2_cost,
                "tier3_cost": tier3_cost,
                "previous_balance": round(random.uniform(-50, 100), 2),
                "current_balance": round(random.uniform(-50, 100), 2),
                "payment_due": str(period_end.replace(day=20)),
            }
            bills.append(bill)

        return list(reversed(bills))
