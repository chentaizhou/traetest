"""
TypeDB 图数据库客户端
用于持久化电费账单本体模型
"""

import os
from typing import List, Dict, Any, Optional
from datetime import datetime, date
from dataclasses import dataclass, asdict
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

    def connect(self) -> bool:
        """连接到 TypeDB"""
        try:
            from typedb.client import TypeDB
            self._client = TypeDB.core(self.config.address)
            self._session = self._client.session(
                self.config.database,
                self._get_session_type()
            )
            self._connected = True
            return True
        except ImportError:
            print("TypeDB SDK 未安装，请运行: pip install typedb")
            return False
        except Exception as e:
            print(f"TypeDB 连接失败: {e}")
            return False

    def _get_session_type(self):
        """获取会话类型"""
        from typedb.api.connection.session import SessionType
        return SessionType.SCHEMA

    def close(self):
        """关闭连接"""
        if self._session:
            self._session.close()
        if self._client:
            self._client.close()
        self._connected = False

    def is_connected(self) -> bool:
        """检查连接状态"""
        return self._connected

    def execute_query(self, query: str) -> List[Dict[str, Any]]:
        """执行 Graql 查询"""
        if not self._connected:
            return []

        try:
            with self._session.transaction().read() as transaction:
                results = transaction.query().fetch(query)
                return self._format_results(results)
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

    def _format_results(self, results: list) -> List[Dict[str, Any]]:
        """格式化查询结果"""
        formatted = []
        for result in results:
            formatted.append(dict(result))
        return formatted


class TypeDBManager:
    """TypeDB Schema 管理器"""

    SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "schema.tql")

    def __init__(self, client: TypeDBClient):
        self.client = client

    def create_database(self) -> bool:
        """创建数据库"""
        try:
            from typedb.client import TypeDB
            driver = TypeDB.core(self.client.config.address)
            if driver.databases().contains(self.client.config.database):
                print(f"数据库 {self.client.config.database} 已存在")
                return True

            driver.databases().create(self.client.config.database)
            print(f"数据库 {self.client.config.database} 创建成功")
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
            with open(self.SCHEMA_PATH, 'r', encoding='utf-8') as f:
                schema = f.read()

            # 切换到 SCHEMA 会话
            with self.client._session.transaction().write() as transaction:
                for statement in schema.split(';'):
                    statement = statement.strip()
                    if statement:
                        transaction.query().define(statement)
                transaction.commit()

            print("Schema 加载成功")
            return True
        except Exception as e:
            print(f"加载 Schema 失败: {e}")
            return False

    def clear_database(self) -> bool:
        """清空数据库"""
        queries = [
            "match $a concept delete $a;",
        ]
        try:
            for query in queries:
                with self.client._session.transaction().write() as transaction:
                    transaction.query().delete(query)
                    transaction.commit()
            return True
        except Exception as e:
            print(f"清空数据库失败: {e}")
            return False
