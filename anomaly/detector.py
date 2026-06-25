"""
用电异常检测引擎
基于规则 + 统计方法检测用电异常
"""

import numpy as np
from typing import List, Dict, Any, Optional
from datetime import datetime
from dataclasses import dataclass

from ontology.bill_ontology import (
    BillEntity, AnomalyEntity, AnomalyType, Severity, BillOntology
)


@dataclass
class DetectionResult:
    """检测结果"""
    anomalies: List[AnomalyEntity]
    summary: str
    risk_score: float  # 0-100


class AnomalyDetector:
    """异常检测器"""

    def __init__(self, ontology: BillOntology):
        self.ontology = ontology

    def detect(self, customer_id: str) -> DetectionResult:
        """
        对指定用户进行全面异常检测

        Args:
            customer_id: 用户ID

        Returns:
            检测结果
        """
        bills = self.ontology.get_customer_bills(customer_id)
        if len(bills) < 2:
            return DetectionResult(
                anomalies=[],
                summary="历史数据不足，无法进行异常检测（至少需要2个月的数据）",
                risk_score=0.0,
            )

        anomalies = []

        # 1. 检测用电量突增/突降
        anomalies.extend(self._detect_sudden_changes(bills))

        # 2. 检测阶梯电价越级
        anomalies.extend(self._detect_tier_exceeded(bills))

        # 3. 检测季节性异常
        anomalies.extend(self._detect_seasonal_anomaly(bills))

        # 4. 检测峰谷比例异常
        anomalies.extend(self._detect_peak_valley_ratio(bills))

        # 计算风险分数
        risk_score = self._calculate_risk_score(anomalies)

        # 生成总结
        summary = self._generate_summary(anomalies, bills)

        return DetectionResult(
            anomalies=anomalies,
            summary=summary,
            risk_score=risk_score,
        )

    def _detect_sudden_changes(self, bills: List[BillEntity]) -> List[AnomalyEntity]:
        """检测用电量突变"""
        anomalies = []
        usages = [b.usage.total_kwh for b in bills]

        for i in range(1, len(usages)):
            prev = usages[i - 1]
            curr = usages[i]
            if prev <= 0:
                continue

            change_ratio = curr / prev

            # 突增 > 50%
            if change_ratio > 1.5:
                anomalies.append(AnomalyEntity(
                    anomaly_id=f"ANOMALY_SPIKE_{i}",
                    anomaly_type=AnomalyType.SUDDEN_SPIKE,
                    severity=Severity.HIGH if change_ratio > 2.0 else Severity.MEDIUM,
                    description=(
                        f"{bills[i].usage.period_start.strftime('%Y年%m月')} "
                        f"用电量突增 {((change_ratio - 1) * 100):.1f}%，"
                        f"从 {prev:.1f} kWh 增至 {curr:.1f} kWh，"
                        f"建议检查是否有新增大功率设备或电器故障"
                    ),
                    bill_id=bills[i].bill_id,
                    detected_at=datetime.now(),
                    expected_value=prev,
                    actual_value=curr,
                    suggestion="检查空调、电暖器等大功率设备的使用情况，确认是否存在设备故障或漏电",
                ))

            # 突降 > 40%
            elif change_ratio < 0.6:
                anomalies.append(AnomalyEntity(
                    anomaly_id=f"ANOMALY_DROP_{i}",
                    anomaly_type=AnomalyType.SUDDEN_DROP,
                    severity=Severity.MEDIUM,
                    description=(
                        f"{bills[i].usage.period_start.strftime('%Y年%m月')} "
                        f"用电量突降 {((1 - change_ratio) * 100):.1f}%，"
                        f"从 {prev:.1f} kWh 降至 {curr:.1f} kWh"
                    ),
                    bill_id=bills[i].bill_id,
                    detected_at=datetime.now(),
                    expected_value=prev,
                    actual_value=curr,
                    suggestion="如非刻意节电，建议检查电表或电路是否存在问题",
                ))

        return anomalies

    def _detect_tier_exceeded(self, bills: List[BillEntity]) -> List[AnomalyEntity]:
        """检测阶梯电价越级"""
        anomalies = []

        for bill in bills:
            # 计算累计年用电量（简化：基于当前月份估算）
            month = bill.usage.period_start.month
            year_total_estimate = bill.usage.total_kwh * (12 / month) if month > 0 else bill.usage.total_kwh

            if year_total_estimate > 4200:
                anomalies.append(AnomalyEntity(
                    anomaly_id=f"ANOMALY_TIER3_{bill.bill_id}",
                    anomaly_type=AnomalyType.TIER_EXCEEDED,
                    severity=Severity.HIGH,
                    description=(
                        f"{bill.usage.period_start.strftime('%Y年%m月')} "
                        f"预计年用电量 {year_total_estimate:.0f} kWh，"
                        f"已进入第三阶梯电价（0.7983元/度），"
                        f"电费成本显著增加"
                    ),
                    bill_id=bill.bill_id,
                    detected_at=datetime.now(),
                    suggestion="第三阶梯电价比第一阶梯高60%，建议采取节电措施或考虑峰谷电价",
                ))
            elif year_total_estimate > 2160:
                anomalies.append(AnomalyEntity(
                    anomaly_id=f"ANOMALY_TIER2_{bill.bill_id}",
                    anomaly_type=AnomalyType.TIER_EXCEEDED,
                    severity=Severity.MEDIUM,
                    description=(
                        f"{bill.usage.period_start.strftime('%Y年%m月')} "
                        f"预计年用电量 {year_total_estimate:.0f} kWh，"
                        f"已进入第二阶梯电价（0.5483元/度）"
                    ),
                    bill_id=bill.bill_id,
                    detected_at=datetime.now(),
                    suggestion="注意控制总用电量，避免进入更贵的第三阶梯",
                ))

        return anomalies

    def _detect_seasonal_anomaly(self, bills: List[BillEntity]) -> List[AnomalyEntity]:
        """检测季节性异常"""
        anomalies = []

        # 按月份分组
        month_groups: Dict[int, List[float]] = {}
        for bill in bills:
            month = bill.usage.period_start.month
            if month not in month_groups:
                month_groups[month] = []
            month_groups[month].append(bill.usage.total_kwh)

        for bill in bills:
            month = bill.usage.period_start.month
            same_month_usages = month_groups.get(month, [])
            if len(same_month_usages) < 2:
                continue

            mean = np.mean(same_month_usages)
            std = np.std(same_month_usages)

            if std <= 0:
                continue

            z_score = abs(bill.usage.total_kwh - mean) / std
            if z_score > 2.0:
                anomalies.append(AnomalyEntity(
                    anomaly_id=f"ANOMALY_SEASONAL_{bill.bill_id}",
                    anomaly_type=AnomalyType.SEASONAL_ANOMALY,
                    severity=Severity.LOW if z_score < 2.5 else Severity.MEDIUM,
                    description=(
                        f"{bill.usage.period_start.strftime('%Y年%m月')} "
                        f"用电量 {bill.usage.total_kwh:.1f} kWh，"
                        f"与历史同期均值 {mean:.1f} kWh 偏差较大（Z值: {z_score:.2f}）"
                    ),
                    bill_id=bill.bill_id,
                    detected_at=datetime.now(),
                    expected_value=mean,
                    actual_value=bill.usage.total_kwh,
                    suggestion="对比同期用电习惯，检查是否有异常用电行为",
                ))

        return anomalies

    def _detect_peak_valley_ratio(self, bills: List[BillEntity]) -> List[AnomalyEntity]:
        """检测峰谷比例异常"""
        anomalies = []

        for bill in bills:
            if bill.usage.peak_kwh is None or bill.usage.valley_kwh is None:
                continue

            total = bill.usage.peak_kwh + bill.usage.valley_kwh
            if total <= 0:
                continue

            peak_ratio = bill.usage.peak_kwh / total

            # 如果峰时用电占比过高（> 60%），提示优化
            if peak_ratio > 0.6:
                anomalies.append(AnomalyEntity(
                    anomaly_id=f"ANOMALY_PEAK_{bill.bill_id}",
                    anomaly_type=AnomalyType.UNUSUAL_PATTERN,
                    severity=Severity.LOW,
                    description=(
                        f"{bill.usage.period_start.strftime('%Y年%m月')} "
                        f"峰时用电占比 {peak_ratio * 100:.1f}%，偏高"
                    ),
                    bill_id=bill.bill_id,
                    detected_at=datetime.now(),
                    suggestion="峰时电价较高，建议将洗衣机、热水器等设备使用调整至谷时段（23:00-7:00）",
                ))

        return anomalies

    def _calculate_risk_score(self, anomalies: List[AnomalyEntity]) -> float:
        """计算风险分数"""
        if not anomalies:
            return 0.0

        severity_weights = {
            Severity.HIGH: 40,
            Severity.MEDIUM: 20,
            Severity.LOW: 10,
        }

        total_score = sum(severity_weights[a.severity] for a in anomalies)
        return min(total_score, 100)

    def _generate_summary(self, anomalies: List[AnomalyEntity], bills: List[BillEntity]) -> str:
        """生成检测总结"""
        if not anomalies:
            return "未检测到用电异常，用电模式正常。"

        high_count = sum(1 for a in anomalies if a.severity == Severity.HIGH)
        medium_count = sum(1 for a in anomalies if a.severity == Severity.MEDIUM)
        low_count = sum(1 for a in anomalies if a.severity == Severity.LOW)

        parts = [f"检测到 {len(anomalies)} 项异常："]
        if high_count:
            parts.append(f"高危 {high_count} 项")
        if medium_count:
            parts.append(f"中危 {medium_count} 项")
        if low_count:
            parts.append(f"低危 {low_count} 项")

        parts.append("建议关注用电突变和阶梯电价越级情况，及时采取节电措施。")
        return "，".join(parts)
