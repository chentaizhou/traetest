-- 电费账单智能体 MySQL 数据库表结构
-- Electricity Bill Agent MySQL Schema

-- 创建数据库（如果不存在）
CREATE DATABASE IF NOT EXISTS electricity_bill_agent
DEFAULT CHARACTER SET utf8mb4
DEFAULT COLLATE utf8mb4_unicode_ci;

USE electricity_bill_agent;

-- ============================================
-- 1. 用户表 (customers)
-- ============================================
CREATE TABLE IF NOT EXISTS customers (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    customer_id VARCHAR(50) NOT NULL UNIQUE COMMENT '用户编号',
    customer_name VARCHAR(100) NOT NULL COMMENT '用户名称',
    address VARCHAR(200) COMMENT '用电地址',
    phone VARCHAR(20) COMMENT '联系电话',
    meter_id VARCHAR(50) COMMENT '电表编号',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_customer_id (customer_id)
) ENGINE=InnoDB COMMENT='电力用户表';

-- ============================================
-- 2. 电价规则表 (tariffs)
-- ============================================
CREATE TABLE IF NOT EXISTS tariffs (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    tariff_id VARCHAR(50) NOT NULL UNIQUE COMMENT '电价规则编号',
    tariff_type VARCHAR(20) NOT NULL COMMENT '电价类型: step/time_of_use/flat',
    -- 阶梯电价
    tier1_limit DECIMAL(10,2) COMMENT '第一阶梯上限 kWh',
    tier1_price DECIMAL(10,4) COMMENT '第一阶梯电价 元/kWh',
    tier2_limit DECIMAL(10,2) COMMENT '第二阶梯上限 kWh',
    tier2_price DECIMAL(10,4) COMMENT '第二阶梯电价 元/kWh',
    tier3_price DECIMAL(10,4) COMMENT '第三阶梯电价 元/kWh',
    -- 峰谷电价
    peak_price DECIMAL(10,4) COMMENT '峰时电价',
    valley_price DECIMAL(10,4) COMMENT '谷时电价',
    flat_price DECIMAL(10,4) COMMENT '平时电价',
    effective_date DATE COMMENT '生效日期',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_tariff_type (tariff_type)
) ENGINE=InnoDB COMMENT='电价规则表';

-- ============================================
-- 3. 电费账单表 (bills)
-- ============================================
CREATE TABLE IF NOT EXISTS bills (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    bill_id VARCHAR(100) NOT NULL UNIQUE COMMENT '账单编号',
    customer_id VARCHAR(50) NOT NULL COMMENT '用户编号',
    tariff_id VARCHAR(50) COMMENT '电价规则编号',
    -- 计费期间
    billing_period_start DATE NOT NULL COMMENT '计费起始日期',
    billing_period_end DATE NOT NULL COMMENT '计费终止日期',
    billing_days INT COMMENT '计费天数',
    -- 用电量
    total_kwh DECIMAL(10,2) NOT NULL COMMENT '总用电量 kWh',
    peak_kwh DECIMAL(10,2) COMMENT '峰时用电量',
    valley_kwh DECIMAL(10,2) COMMENT '谷时用电量',
    flat_kwh DECIMAL(10,2) COMMENT '平时用电量',
    avg_daily_kwh DECIMAL(10,4) COMMENT '日均用电量',
    -- 电费
    total_cost DECIMAL(10,2) NOT NULL COMMENT '总电费 元',
    tier1_cost DECIMAL(10,2) COMMENT '第一阶梯电费',
    tier2_cost DECIMAL(10,2) COMMENT '第二阶梯电费',
    tier3_cost DECIMAL(10,2) COMMENT '第三阶梯电费',
    peak_cost DECIMAL(10,2) COMMENT '峰时电费',
    valley_cost DECIMAL(10,2) COMMENT '谷时电费',
    -- 余额
    previous_balance DECIMAL(10,2) DEFAULT 0 COMMENT '上期余额',
    current_balance DECIMAL(10,2) DEFAULT 0 COMMENT '本期余额',
    payment_due_date DATE COMMENT '缴费截止日期',
    payment_status VARCHAR(20) DEFAULT 'pending' COMMENT '缴费状态: pending/paid/overdue',
    -- 其他
    issue_date DATE COMMENT '账单发行日期',
    risk_score DECIMAL(5,2) COMMENT '风险评分 0-100',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_bill_customer (customer_id),
    INDEX idx_bill_period (billing_period_start, billing_period_end),
    INDEX idx_bill_status (payment_status),
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id) ON DELETE RESTRICT
) ENGINE=InnoDB COMMENT='电费账单表';

-- ============================================
-- 4. 用电异常表 (anomalies)
-- ============================================
CREATE TABLE IF NOT EXISTS anomalies (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    anomaly_id VARCHAR(100) NOT NULL UNIQUE COMMENT '异常编号',
    bill_id VARCHAR(100) NOT NULL COMMENT '账单编号',
    anomaly_type VARCHAR(30) NOT NULL COMMENT '异常类型',
    severity VARCHAR(10) NOT NULL COMMENT '严重程度: high/medium/low',
    description TEXT NOT NULL COMMENT '异常描述',
    expected_value DECIMAL(10,2) COMMENT '预期值',
    actual_value DECIMAL(10,2) COMMENT '实际值',
    suggestion TEXT COMMENT '改进建议',
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '检测时间',
    is_resolved BOOLEAN DEFAULT FALSE COMMENT '是否已解决',
    resolved_at TIMESTAMP NULL COMMENT '解决时间',
    INDEX idx_anomaly_bill (bill_id),
    INDEX idx_anomaly_type (anomaly_type),
    INDEX idx_anomaly_severity (severity),
    FOREIGN KEY (bill_id) REFERENCES bills(bill_id) ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='用电异常表';

-- ============================================
-- 5. 智能洞察表 (insights)
-- ============================================
CREATE TABLE IF NOT EXISTS insights (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    insight_id VARCHAR(100) NOT NULL UNIQUE COMMENT '洞察编号',
    customer_id VARCHAR(50) NOT NULL COMMENT '用户编号',
    category VARCHAR(20) NOT NULL COMMENT '类别: trend/warning/alert/saving',
    title VARCHAR(200) NOT NULL COMMENT '标题',
    description TEXT NOT NULL COMMENT '描述',
    action TEXT COMMENT '行动建议',
    confidence DECIMAL(5,2) COMMENT '置信度 0-1',
    potential_saving DECIMAL(10,2) COMMENT '潜在节省金额',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_read BOOLEAN DEFAULT FALSE COMMENT '是否已读',
    INDEX idx_insight_customer (customer_id),
    INDEX idx_insight_category (category)
) ENGINE=InnoDB COMMENT='智能洞察表';

-- ============================================
-- 6. 用电设备表 (appliances)
-- ============================================
CREATE TABLE IF NOT EXISTS appliances (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    appliance_id VARCHAR(50) NOT NULL UNIQUE COMMENT '设备编号',
    customer_id VARCHAR(50) COMMENT '所属用户',
    appliance_name VARCHAR(100) NOT NULL COMMENT '设备名称',
    category VARCHAR(30) NOT NULL COMMENT '设备类别',
    power_rating DECIMAL(10,2) COMMENT '额定功率 W',
    quantity INT DEFAULT 1 COMMENT '数量',
    daily_hours DECIMAL(4,2) COMMENT '日均使用小时',
    room VARCHAR(50) COMMENT '安装房间',
    is_smart BOOLEAN DEFAULT FALSE COMMENT '是否智能设备',
    estimated_monthly_kwh DECIMAL(10,2) COMMENT '预计月用电量',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_appliance_customer (customer_id),
    INDEX idx_appliance_category (category)
) ENGINE=InnoDB COMMENT='用电设备表';

-- ============================================
-- 7. 月度用电统计表 (monthly_statistics)
-- ============================================
CREATE TABLE IF NOT EXISTS monthly_statistics (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    customer_id VARCHAR(50) NOT NULL COMMENT '用户编号',
    stat_month VARCHAR(7) NOT NULL COMMENT '统计月份 YYYY-MM',
    total_kwh DECIMAL(10,2) NOT NULL COMMENT '总用电量',
    total_cost DECIMAL(10,2) NOT NULL COMMENT '总电费',
    avg_daily_kwh DECIMAL(10,4) COMMENT '日均用电',
    peak_ratio DECIMAL(5,2) COMMENT '峰时占比 %',
    valley_ratio DECIMAL(5,2) COMMENT '谷时占比 %',
    year_cumulative_kwh DECIMAL(10,2) COMMENT '年累计用电',
    current_tier INT COMMENT '当前阶梯',
    anomaly_count INT DEFAULT 0 COMMENT '异常数量',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uk_customer_month (customer_id, stat_month),
    INDEX idx_stat_month (stat_month)
) ENGINE=InnoDB COMMENT='月度用电统计表';

-- ============================================
-- 初始化数据: 陕西居民阶梯电价
-- ============================================
INSERT INTO tariffs (tariff_id, tariff_type, tier1_limit, tier1_price, tier2_limit, tier2_price, tier3_price, effective_date)
VALUES ('SHAANXI_STEP_RESIDENTIAL', 'step', 2160, 0.4983, 4200, 0.5483, 0.7983, '2024-01-01')
ON DUPLICATE KEY UPDATE tier1_price = 0.4983;

-- 峰谷电价示例
INSERT INTO tariffs (tariff_id, tariff_type, peak_price, valley_price, flat_price, effective_date)
VALUES ('SHAANXI_TOU_RESIDENTIAL', 'time_of_use', 0.5483, 0.2983, 0.3983, '2024-01-01')
ON DUPLICATE KEY UPDATE peak_price = 0.5483;