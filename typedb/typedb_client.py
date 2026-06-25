"""
TypeDB 图数据库客户端
用于持久化电费账单本体模型
"""

import os
from typing import List, Dict, Any, Optional
from datetime import datetime, date
from dataclasses import dataclass, field, asdict
from dotenv import load_dotenv

load_dotenv()


@dataclass
class TypeDBConfig:
    """TypeDB 配置"""
    address: str = "localhost:1729"
    database: str = "electricity_bill_ontology"
    username: str = "admin"
    password: str = "password"
    core: bool = True  # True for TypeDB Core, False for TypeDB Cloud


class TypeDBClient:
    """TypeDB 客户端封装"""

    def __init__(self, config: Optional[TypeDBConfig] = None):
        self.config = config or self._load_config()
        self._client = None
        self._session = None
        self._session_type = None
        self._connected = False

    def _load_config(self) -> TypeDBConfig:
        """从环境变量加载配置"""
        return TypeDBConfig(
            address=os.getenv("TYPEDB_ADDRESS", "localhost:1729"),
            database=os.getenv("TYPEDB_DATABASE", "electricity_bill_ontology"),
            username=os.getenv("TYPEDB_USERNAME", "admin"),
            password=os.getenv("TYPEDB_PASSWORD", "password"),
            core=os.getenv("TYPEDB_CORE", "true").lower() == "true",
        )

    def connect(self, as_schema: bool = False) -> bool:
        """连接到 TypeDB"""
        try:
            from typedb.client import TypeDB

            if self.config.core:
                self._client = TypeDB.core(self.config.address)
            else:
                self._client = TypeDB.cloud(
                    self.config.address,
                    username=self.config.username,
                    password=self.config.password
                )

            # 检查数据库是否存在
            if self._client.databases().contains(self.config.database):
                self._session = self._client.session(
                    self.config.database,
                    self._get_session_type(as_schema)
                )
                self._session_type = "schema" if as_schema else "data"
                self._connected = True
                return True
            else:
                print(f"数据库 {self.config.database} 不存在，请先创建")
                return False

        except ImportError:
            print("TypeDB SDK 未安装，请运行: pip install typedb")
            return False
        except Exception as e:
            print(f"TypeDB 连接失败: {e}")
            return False

    def _get_session_type(self, as_schema: bool = False):
        """获取会话类型"""
        from typedb.api.connection.session import SessionType
        return SessionType.SCHEMA if as_schema else SessionType.DATA

    def reconnect(self, as_schema: bool = False):
        """重新连接"""
        self.close()
        return self.connect(as_schema)

    def close(self):
        """关闭连接"""
        if self._session:
            self._session.close()
            self._session = None
        if self._client:
            self._client.close()
            self._client = None
        self._connected = False

    def is_connected(self) -> bool:
        """检查连接状态"""
        return self._connected

    def execute_query(self, query: str) -> List[Dict[str, Any]]:
        """执行 Graql 查询 (读操作)"""
        if not self._connected:
            return []

        try:
            with self._session.transaction().read() as transaction:
                results = transaction.query().fetch(query)
                return list(results)
        except Exception as e:
            print(f"查询执行失败: {e}")
            return []

    def execute_write(self, query: str) -> bool:
        """执行写操作"""
        if not self._connected:
            return False

        try:
            with self._session.transaction().write() as transaction:
                transaction.query().insert(query)
                transaction.commit()
                return True
        except Exception as e:
            print(f"写操作失败: {e}")
            return False

    def execute_match_delete(self, match_query: str) -> bool:
        """执行匹配删除"""
        if not self._connected:
            return False

        try:
            with self._session.transaction().write() as transaction:
                transaction.query().delete(match_query)
                transaction.commit()
                return True
        except Exception as e:
            print(f"删除失败: {e}")
            return False


class TypeDBManager:
    """TypeDB Schema 管理器"""

    SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "schema.tql")

    def __init__(self, client: TypeDBClient):
        self.client = client

    def create_database(self) -> bool:
        """创建数据库"""
        try:
            from typedb.client import TypeDB

            if self.client.config.core:
                driver = TypeDB.core(self.client.config.address)
            else:
                driver = TypeDB.cloud(
                    self.client.config.address,
                    username=self.client.config.username,
                    password=self.client.config.password
                )

            if driver.databases().contains(self.client.config.database):
                print(f"数据库 {self.client.config.database} 已存在")
                driver.close()
                return True

            driver.databases().create(self.client.config.database)
            print(f"数据库 {self.client.config.database} 创建成功")
            driver.close()
            return True
        except Exception as e:
            print(f"创建数据库失败: {e}")
            return False

    def load_schema(self) -> bool:
        """加载 Schema"""
        if not os.path.exists(self.SCHEMA_PATH):
            print(f"Schema 文件不存在: {self.SCHEMA_PATH}")
            return False

        try:
            # 先连接到 schema 会话
            self.client.close()
            self.client._session_type = "schema"
            if not self.client.connect(as_schema=True):
                return False

            with open(self.SCHEMA_PATH, 'r', encoding='utf-8') as f:
                schema = f.read()

            # 分割并执行每个定义语句
            statements = [s.strip() for s in schema.split(';') if s.strip()]

            with self.client._session.transaction().write() as transaction:
                for statement in statements:
                    if statement:
                        transaction.query().define(statement)
                transaction.commit()

            print("Schema 加载成功")
            return True
        except Exception as e:
            print(f"加载 Schema 失败: {e}")
            return False


class BillGraphRepository:
    """账单图数据仓库"""

    def __init__(self, client: TypeDBClient):
        self.client = client

    def insert_customer(self, customer_id: str, name: str, address: str,
                       phone: str = None) -> bool:
        """插入用户"""
        query = f'''
            insert $c is customer,
                has customer_id "{customer_id}",
                has customer_name "{name}",
                has address "{address}";
        '''
        if phone:
            query = f'''
                insert $c is customer,
                    has customer_id "{customer_id}",
                    has customer_name "{name}",
                    has address "{address}",
                    has phone "{phone}";
            '''
        return self.client.execute_write(query)

    def insert_bill(self, bill_id: str, customer_id: str, total_cost: float,
                    total_kwh: float, period_start: str, period_end: str,
                    avg_daily: float = None, risk_score: float = None,
                    peak_kwh: float = None, valley_kwh: float = None,
                    flat_kwh: float = None) -> bool:
        """插入账单"""
        # 构建账单实体
        bill_attrs = f'''
            insert $b is monthly-bill,
                has bill_id "{bill_id}",
                has total_cost {total_cost},
                has total_kwh {total_kwh},
                has billing_period_start {datetime.fromisoformat(period_start).strftime("%Y-%m-%dT%H:%M:%S")},
                has billing_period_end {datetime.fromisoformat(period_end).strftime("%Y-%m-%dT%H:%M:%S")},
                has days {(datetime.fromisoformat(period_end) - datetime.fromisoformat(period_start)).days + 1},
                has payment_status "pending";
        '''

        if avg_daily:
            bill_attrs += f'\n                has avg_daily_kwh {avg_daily},'
        if risk_score:
            bill_attrs += f'\n                has risk_score {risk_score},'

        # 移除末尾逗号
        bill_attrs = bill_attrs.rstrip(',') + ';'

        # 插入账单
        bill_result = self.client.execute_write(bill_attrs)

        # 建立与用户的关系
        if bill_result:
            relation_query = f'''
                match $c has customer_id "{customer_id}";
                $b has bill_id "{bill_id}";
                insert $r (owner: $c, owned: $b) is bill-ownership;
            '''
            self.client.execute_write(relation_query)

            # 插入峰谷用电记录
            if peak_kwh:
                self._insert_usage(bill_id, "peak", peak_kwh)
            if valley_kwh:
                self._insert_usage(bill_id, "valley", valley_kwh)
            if flat_kwh:
                self._insert_usage(bill_id, "flat", flat_kwh)

        return bill_result

    def _insert_usage(self, bill_id: str, usage_type: str, kwh: float) -> bool:
        """插入用电记录"""
        type_map = {
            "peak": "peak-usage",
            "valley": "valley-usage",
            "flat": "flat-usage"
        }
        entity_type = type_map.get(usage_type, "flat-usage")

        query = f'''
            match $b has bill_id "{bill_id}";
            insert $u is {entity_type},
                has kwh {kwh};
            insert $r (record: $b, {usage_type}: $u) is usage-record;
        '''
        return self.client.execute_write(query)

    def insert_tariff(self, tariff_id: str, tariff_type: str = "step",
                      tier1_limit: float = 2160, tier1_price: float = 0.4983,
                      tier2_limit: float = 4200, tier2_price: float = 0.5483,
                      tier3_price: float = 0.7983) -> bool:
        """插入电价规则"""
        query = f'''
            insert $t is step-tariff,
                has tariff_id "{tariff_id}",
                has tariff_type "{tariff_type}",
                has tier1_limit {tier1_limit},
                has tier1_price {tier1_price},
                has tier2_limit {tier2_limit},
                has tier2_price {tier2_price},
                has tier3_price {tier3_price};
        '''
        return self.client.execute_write(query)

    def insert_anomaly(self, anomaly_id: str, bill_id: str,
                       anomaly_type: str, severity: str, description: str,
                       suggestion: str = None, expected: float = None,
                       actual: float = None) -> bool:
        """插入异常"""
        anomaly_attrs = f'''
            insert $a is anomaly,
                has anomaly_id "{anomaly_id}",
                has anomaly_type "{anomaly_type}",
                has severity "{severity}",
                has description "{description}",
                has detected_at {datetime.now().strftime("%Y-%m-%dT%H:%M:%S")};
        '''

        if suggestion:
            anomaly_attrs = anomaly_attrs.replace('has description', f'has suggestion "{suggestion}",\n                has description')
        if expected:
            anomaly_attrs = anomaly_attrs.replace('has detected_at', f'has expected_value {expected},\n                has detected_at')
        if actual:
            anomaly_attrs = anomaly_attrs.replace('has detected_at', f'has actual_value {actual},\n                has detected_at')

        anomaly_attrs = anomaly_attrs.rstrip(',') + ';'

        result = self.client.execute_write(anomaly_attrs)

        if result:
            relation_query = f'''
                match $b has bill_id "{bill_id}";
                $a has anomaly_id "{anomaly_id}";
                insert $r (detected: $a, bill: $b) is anomaly-detection;
            '''
            self.client.execute_write(relation_query)

        return result

    def insert_insight(self, insight_id: str, bill_id: str,
                       category: str, title: str, description: str,
                       action: str, confidence: float = 0.8) -> bool:
        """插入智能洞察"""
        query = f'''
            match $b has bill_id "{bill_id}";
            insert $i is insight,
                has insight_id "{insight_id}",
                has category "{category}",
                has title "{title}",
                has description "{description}",
                has action "{action}",
                has confidence {confidence};
            insert $r (generated: $i, bill: $b) is insight-generation;
        '''
        return self.client.execute_write(query)

    def query_customer_bills(self, customer_id: str) -> List[Dict[str, Any]]:
        """查询用户的所有账单"""
        query = f'''
            match $c has customer_id "{customer_id}";
            $r (owner: $c, owned: $b) is bill-ownership;
            $b has bill_id $bid, has total_kwh $kwh, has total_cost $cost,
                has billing_period_start $start, has billing_period_end $end;
            fetch $b: bid, kwh, cost, start, end;
        '''
        return self.client.execute_query(query)

    def query_monthly_trend(self, customer_id: str, limit: int = 12) -> List[Dict[str, Any]]:
        """查询月度用电趋势"""
        query = f'''
            match $c has customer_id "{customer_id}";
            $r (owner: $c, owned: $b) is bill-ownership;
            $b has billing_period_start $start, has total_kwh $kwh, has total_cost $cost;
            sort $start asc;
            limit {limit};
            fetch $b: start, kwh, cost;
        '''
        return self.client.execute_query(query)

    def query_anomalies(self, customer_id: str = None, bill_id: str = None) -> List[Dict[str, Any]]:
        """查询异常"""
        if bill_id:
            query = f'''
                match $b has bill_id "{bill_id}";
                $r (detected: $a, bill: $b) is anomaly-detection;
                $a has anomaly_type $type, has severity $sev,
                    has description $desc, has suggestion $sug;
                fetch $a: type, sev, desc, sug;
            '''
        elif customer_id:
            query = f'''
                match $c has customer_id "{customer_id}";
                $r1 (owner: $c, owned: $b) is bill-ownership;
                $r2 (detected: $a, bill: $b) is anomaly-detection;
                $a has anomaly_type $type, has severity $sev,
                    has description $desc;
                fetch $a: type, sev, desc;
            '''
        else:
            query = '''
                match $a is anomaly;
                fetch $a;
            '''
        return self.client.execute_query(query)

    def query_insights(self, customer_id: str = None) -> List[Dict[str, Any]]:
        """查询智能洞察"""
        if customer_id:
            query = f'''
                match $c has customer_id "{customer_id}";
                $r1 (owner: $c, owned: $b) is bill-ownership;
                $r2 (generated: $i, bill: $b) is insight-generation;
                $i has category $cat, has title $title, has description $desc, has action $action;
                fetch $i: cat, title, desc, action;
            '''
        else:
            query = '''
                match $i is insight;
                fetch $i;
            '''
        return self.client.execute_query(query)

    def delete_all_data(self) -> bool:
        """删除所有数据"""
        queries = [
            "match $a isa anomaly delete $a;",
            "match $i isa insight delete $i;",
            "match $u isa usage delete $u;",
            "match $b isa bill delete $b;",
            "match $c isa customer delete $c;",
            "match $t isa tariff delete $t;",
        ]
        for query in queries:
            self.client.execute_write(query)
        return True
