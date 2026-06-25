# ⚡ 电费账单智能体

基于本体驱动的国网陕西电费账单分析与问答系统。

## 功能特性

- **本体建模**：基于 OWL-inspired 的电费领域本体，定义用户、账单、用电量、电价、异常等核心概念
- **图数据库持久化**：支持 TypeDB 图数据库存储本体知识，支持复杂图关系查询
- **账单解析**：支持解析国网陕西省电力公司提供的电费账单（文本/CSV/字典格式）
- **自然语言问答**：通过 LLM 进行自然语言交互，回答用电相关问题
- **异常检测**：基于规则 + 统计方法检测用电异常（突增/突降、阶梯越级、季节性异常）
- **智能洞察**：提供用电趋势分析、阶梯电价预警、峰谷优化建议
- **知识图谱**：支持导出 RDF 三元组，构建用电知识图谱

## 技术架构

```
┌─────────────────────────────────────────────────────────┐
│                    Streamlit Web UI                      │
│              (app.py - 交互界面)                         │
├─────────────────────────────────────────────────────────┤
│              ElectricityBillAgent (智能体核心)           │
│  ┌─────────────┐ ┌─────────────┐ ┌────────────────────┐ │
│  │  Ontology   │ │  LLM Client │ │  AnomalyDetector   │ │
│  │  + TypeDB   │ │ (可配置)     │ │   (异常检测)       │ │
│  └─────────────┘ └─────────────┘ └────────────────────┘ │
├─────────────────────────────────────────────────────────┤
│              ShaanxiBillParser (账单解析器)              │
└─────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────┐
│              TypeDB 图数据库                             │
│    (实体: Customer, Bill, Usage, Tariff, Anomaly)       │
│    (关系: bill-ownership, usage-record, anomaly-detection)│
└─────────────────────────────────────────────────────────┘
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 LLM

复制 `.env.example` 为 `.env`，并填写您的 LLM 配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```env
# OpenAI 示例
LLM_PROVIDER=openai
LLM_API_KEY=sk-your-api-key
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini

# Ollama 本地模型示例
# LLM_PROVIDER=ollama
# LLM_BASE_URL=http://localhost:11434/v1
# LLM_MODEL=llama3.1
# LLM_API_KEY=ollama
```

### 3. (可选) 配置 TypeDB 图数据库

如果需要持久化存储，请安装并启动 TypeDB：

```bash
# 下载 TypeDB: https://typedb.dev/download
# 启动 TypeDB Core
./typedb server
```

编辑 `.env` 文件启用 TypeDB：

```env
TYPEDB_ADDRESS=localhost:1729
TYPEDB_DATABASE=electricity_bill_ontology
TYPEDB_CORE=true
```

首次使用时，需要创建数据库并加载 Schema：

```python
from typedb.client import TypeDB

# 创建数据库
client = TypeDB.core("localhost:1729")
client.databases().create("electricity_bill_ontology")

# 加载 Schema (在 typedb/schema.tql)
# 具体操作请参考 typedb 文档
```

### 4. 运行应用

```bash
streamlit run app.py
```

## 项目结构

```
.
├── app.py                    # Streamlit 主程序
├── requirements.txt          # Python 依赖
├── config.yaml              # 系统配置
├── .env.example             # 环境变量示例
├── typedb/                  # TypeDB 相关
│   ├── __init__.py
│   ├── typedb_client.py    # TypeDB 客户端封装
│   └── schema.tql           # TypeDB Schema 定义
├── ontology/                 # 本体模型
│   ├── __init__.py
│   └── bill_ontology.py    # 电费账单本体定义 + TypeDB 集成
├── parser/                  # 账单解析器
│   ├── __init__.py
│   └── shaanxi_parser.py   # 国网陕西账单解析
├── llm/                     # LLM 客户端
│   ├── __init__.py
│   └── llm_client.py        # 可配置 LLM 对接
├── agent/                   # 智能体核心
│   ├── __init__.py
│   └── bill_agent.py        # 电费账单智能体
└── anomaly/                 # 异常检测
    ├── __init__.py
    └── detector.py          # 用电异常检测引擎
```

## 本体模型

### 核心概念 (TypeDB Schema)

| 实体类型 | 说明 | 属性 |
|----------|------|------|
| customer | 电力用户 | customer_id, name, address |
| monthly-bill | 月度账单 | bill_id, total_kwh, total_cost, period |
| usage | 用电量 | peak/valley/flat-usage |
| tariff | 电价规则 | step-tariff, time-of-use-tariff |
| anomaly | 用电异常 | anomaly_id, type, severity |
| insight | 智能洞察 | category, title, action |

### 关系类型

| 关系类型 | 说明 |
|----------|------|
| bill-ownership | 账单归属 (用户 → 账单) |
| usage-record | 用电记录 (账单 → 用电量) |
| tariff-application | 电价应用 (账单 → 电价) |
| anomaly-detection | 异常检测 (异常 → 账单) |
| insight-generation | 洞察生成 (洞察 → 账单) |

### 陕西居民阶梯电价

| 阶梯 | 年用电量 | 电价（元/度） |
|------|----------|--------------|
| 第一阶梯 | ≤ 2160 度 | 0.4983 |
| 第二阶梯 | 2161 - 4200 度 | 0.5483 |
| 第三阶梯 | > 4200 度 | 0.7983 |

## 异常检测规则

1. **用电突增**：环比增幅 > 50%
2. **用电突降**：环比降幅 > 40%
3. **阶梯越级**：年累计用电量接近或超过阶梯阈值
4. **季节性异常**：与历史同期相比偏差 > 2 个标准差
5. **峰谷比例异常**：峰时用电占比 > 60%

## LLM 可配置性

支持以下 LLM 提供商：

- **OpenAI**：GPT-4, GPT-4o, GPT-4o-mini 等
- **Ollama**：本地部署的 Llama、Mistral 等开源模型
- **Azure OpenAI**：企业级 OpenAI 服务
- **其他兼容 OpenAI API 的提供商**

通过环境变量或 `LLMConfig` 类进行配置。

## TypeDB 图数据库

### 特点

- **强类型图数据库**：基于 TypeQL 的类型系统
- **复杂关系查询**：支持多跳关系推理
- **高性能**：适合大规模本体知识存储
- **RDF 兼容**：支持知识图谱导出

### 使用方式

```python
from agent.bill_agent import ElectricityBillAgent

# 不连接 TypeDB（内存模式）
agent = ElectricityBillAgent()

# 连接 TypeDB
agent = ElectricityBillAgent(
    typedb_address="localhost:1729",
    typedb_database="electricity_bill_ontology"
)

# 直接执行 Graql 查询
results = agent.ontology.query_graph('''
    match $c has customer_id "61010412345678";
    $r (owner: $c, owned: $b) is bill-ownership;
    fetch $b: bill_id, total_kwh, total_cost;
''')
```

## 示例用法

```python
from agent.bill_agent import ElectricityBillAgent

# 初始化智能体
agent = ElectricityBillAgent()

# 加载模拟数据
agent.load_mock_data("61010412345678", months=12)

# 自然语言问答
response = agent.chat("我这个月电费为什么比平时高？", customer_id="61010412345678")
print(response)

# 异常检测
anomalies = agent.detect_anomalies("61010412345678")
print(anomalies)

# 获取智能洞察
insights = agent.get_insights("61010412345678")
print(insights)

# 导出知识图谱
triples = agent.ontology.to_rdf_triples()
print(triples)
```

## 数据来源

本项目设计用于处理 **国网陕西省电力公司** 提供给用户的电费账单数据。支持以下输入格式：

- 账单文本（复制粘贴）
- CSV 文件
- Python 字典

## 许可证

MIT License
