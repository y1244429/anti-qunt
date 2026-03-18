# Anti-量化交易策略系统

## 策略概述

这是一个**"anti-量化"交易策略**，核心思想是：**用量化工具（指标）来识别和规避量化的行为陷阱，并捕捉"人"的力量驱动的机会**。

### 核心理念

1. **回避"量化震荡市"**：用指标识别出正被量化主导、反复拉锯的个股，将其排除
2. **捕捉"趋势共识市"**：识别出已摆脱量化控制、开始形成流畅、稳定趋势的个股
3. **针对量化弱点设置风控**：设置能扛过量化制造的"假突破/假跌破"，在趋势真正反转时保护利润

## 系统架构

### 1. 指标模块 (`indicators.py`)

#### A组：排除指标（用于选股时过滤）

**锯齿度指标 (Sawtooth Index)**
- 计算方法：平均实体幅度 / 平均波动幅度
- 应用：排除锯齿度最低（如<0.3）的前30%股票

**无效波动率 (Noise Volatility Ratio)**
- 计算方法：总日内反转次数 / 总涨跌幅绝对值
- 应用：排除无效波动率最高的前20%股票

#### B组：趋势质量指标（用于确认机会）

**流畅上涨因子 (Smooth Uptrend Factor)**
- 计算方法：上涨日平均涨幅 / 下跌日平均跌幅
- 应用：筛选流畅度>2.0且上涨日量能理想的股票

**突破稳定性指标 (Breakout Stability Index)**
- 计算方法：突破前振幅 / 突破后振幅
- 应用：选择突破后回踩振幅缩小、成交量萎缩的股票

### 2. 过滤模块 (`filter.py`)

**AntiQuantFilter** - 批量选股过滤
- 基于锯齿度和无效波动率过滤量化震荡股

**TrendQualityChecker** - 趋势质量检查
- 基于流畅度、量能、突破性筛选高质量趋势股

### 3. 信号模块 (`signals.py`)

**BuySignalGenerator** - 买入信号生成
- 组合条件：通过A组过滤 + 满足B组趋势质量 + 突破后缩量回踩支撑位

**RiskManager** - 风控管理
- 止损：波段低点止损法，收盘价跌破且次日无法收回才触发
- 止盈：动态跟踪止盈 + 趋势衰竭信号

**PositionManager** - 持仓管理
- 管理开仓、持仓、平仓全流程

### 4. 回测模块 (`backtest.py`)

**BacktestEngine** - 回测引擎
- 完整的历史数据回测
- 考虑手续费、滑点
- 输出详细的回测指标

### 5. 可视化模块 (`visualization.py`)

**StrategyVisualizer** - 策略可视化
- 资金曲线绘制
- 交易分布分析
- 股票走势与信号展示

**ReportGenerator** - 报告生成
- 生成详细的策略报告
- 保存为文本文件

## 快速开始

### 安装依赖

```bash
pip install pandas numpy matplotlib
```

### 基本使用

```python
from anti_quant_strategy import AntiQuantStrategy

# 创建策略实例
strategy = AntiQuantStrategy(initial_capital=100000)

# 准备股票数据
stock_data = {
    'STOCK001': df1,  # pd.DataFrame with columns: open, high, low, close, volume, value
    'STOCK002': df2,
    # ...
}

# 运行回测
results = strategy.run(stock_data, start_date='2023-01-01', end_date='2024-12-31')

# 生成报告
report = strategy.generate_report(results)
print(report)

# 可视化结果
strategy.visualize(results, save_path='results.png')
```

### 单股分析

```python
from anti_quant_strategy.indicators import AntiQuantIndicators

# 计算指标
indicator = AntiQuantIndicators(df)
df_with_indicators = indicator.calculate_all_indicators()

# 获取指标摘要
summary = indicator.get_indicators_summary()
print(summary)
```

### 运行完整演示

```bash
python anti_quant_strategy/strategy.py
```

## 策略逻辑

### 选股流程

1. **A组过滤**：筛掉正被量化"反复拉锯"的股票
   - 锯齿度 < 0.3（K线实体小、影线长）
   - 无效波动率 > 5.0（波动多但没方向）

2. **B组确认**：识别高质量趋势
   - 流畅度 > 2.0（上涨有力、下跌温和）
   - 上涨日量能占比 > 60%（放量上涨、缩量回调）
   - 突破稳定性 > 1.5（突破后回踩平稳）

### 买入条件

同时满足：
1. 通过A组过滤（非量化震荡）
2. 通过B组趋势质量检查（高质量趋势）
3. 突破后首次出现缩量小实体回踩关键支撑位（MA20或突破位）

### 止损策略

- **初始止损**：波段低点止损法
- **移动止损**：盈利后上移止损位至新波段低点
- **触发条件**：收盘价跌破止损位且次日无法收回

### 止盈策略

- **基础止盈**：涨幅达50%时了结1/3仓位
- **趋势跟随止盈**：用20日/30日线作为移动止盈线
- **趋势破坏信号止盈**：
  - 流畅度持续恶化（连续3日<1）
  - 单日巨量长阴
  - 股价再次进入高锯齿度状态

## 参数说明

### 排除指标参数
- `sawtooth_period`: 锯齿度计算周期，默认20日
- `noise_period`: 无效波动率计算周期，默认10日
- `sawtooth_threshold`: 锯齿度阈值，默认0.3
- `noise_threshold`: 无效波动率阈值，默认5.0

### 趋势质量参数
- `smooth_period`: 流畅度计算周期，默认15日
- `smooth_threshold`: 流畅度阈值，默认2.0
- `up_volume_ratio_threshold`: 上涨日量能占比阈值，默认60%
- `stability_threshold`: 突破稳定性阈值，默认1.5

### 买卖信号参数
- `ma_short`: 短期均线，默认20日
- `ma_long`: 长期均线，默认30日
- `small_body_threshold`: 小实体K线阈值，默认1%

### 风控参数
- `initial_stop_loss_percent`: 初始止损百分比，默认8%
- `trailing_stop_percent`: 移动止损百分比，默认5%
- `take_profit_percent`: 目标止盈百分比，默认50%
- `partial_profit_percent`: 部分止盈触发百分比，默认10%
- `partial_exit_ratio`: 部分止盈仓位比例，默认1/3

## 回测指标

系统输出的主要回测指标：

- **总收益率**：最终资金相对于初始资金的增长率
- **最大回撤**：资金曲线的最大回撤幅度
- **夏普比率**：风险调整后的收益指标
- **胜率**：盈利交易占比
- **平均盈亏**：平均盈利和平均亏损金额
- **盈亏比**：平均盈利与平均亏损的比值

## 优化建议

1. **参数优化**：根据不同市场环境调整参数阈值
2. **板块轮动**：针对不同板块设置不同参数
3. **市场情绪**：结合VIX等情绪指标辅助判断
4. **基本面过滤**：增加基本面筛选条件
5. **多周期确认**：结合不同时间周期信号

## 风险提示

⚠️ **重要提示**：

1. 本策略仅供研究和学习使用，不构成投资建议
2. 历史表现不代表未来收益
3. 策略参数需要根据实际市场环境优化
4. 无法完全规避系统性风险和黑天鹅事件
5. 建议结合基本面分析和资金管理

## 文件结构

```
anti_quant_strategy/
├── __init__.py          # 策略主入口
├── indicators.py        # 核心指标计算
├── filter.py            # 选股过滤逻辑
├── signals.py           # 买卖信号生成
├── backtest.py          # 回测引擎
├── visualization.py     # 可视化和报告
├── strategy.py          # 完整使用示例
└── README.md            # 本文档
```

## 作者与版本

- **版本**: 1.0.0
- **核心理念**: 用量化工具对抗量化行为
- **适用场景**: 股票趋势交易，适合中长线持有

## 许可证

仅供学习和研究使用。

---

**用纪律和规则，对抗量化所激发的人性弱点，在由机器主导的市场中开辟一条基于概率优势的生存与发展之路。**
