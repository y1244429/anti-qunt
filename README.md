# Anti-量化交易策略系统

## 简介

这是一套用量化工具来识别和规避量化行为陷阱，并捕捉"人"的力量驱动机会的系统性交易策略。

## 核心理念

1. **回避"量化震荡市"**: 用指标识别正被量化主导、反复拉锯的个股，将其排除
2. **捕捉"趋势共识市"**: 识别已摆脱量化控制、形成流畅稳定趋势的个股
3. **止损止盈针对量化弱点**: 设置能扛过量化制造的"假突破/假跌破"，但在趋势真正反转时保护本金

## 项目结构

```
.
├── anti_quant_strategy/    # 策略核心模块
│   ├── __init__.py        # 策略主入口
│   ├── indicators.py      # 核心指标计算（锯齿度、无效波动率、流畅度等）
│   ├── filter.py          # 选股过滤逻辑
│   ├── signals.py         # 买卖信号生成
│   ├── backtest.py        # 回测引擎
│   ├── visualization.py   # 可视化和报告
│   ├── strategy.py        # 使用示例
│   └── README.md         # 详细文档
├── web/                   # Web应用
│   ├── index.html         # 前端界面
│   ├── app.py            # Flask后端
│   └── README.md         # 使用文档
├── stock_data/            # 真实股票数据（完整）
├── stock_data_minimal/    # 优化数据集（100天）
├── stock_data_medium/     # 中期数据集（200天）
├── stock_data_short/      # 短期数据集（400天）
├── download_stock_data.py # 数据下载脚本
├── parameter_optimizer.py # 参数优化工具
├── improved_backtest.py   # 改进版回测
├── high_return_strategy.py # 高收益策略（62.8%收益率）
└── README.md             # 项目说明
```

## 三层指标体系

### A组 - 排除指标（选股时过滤）

1. **锯齿度指标 (Sawtooth Index)**
   - 识别量化震荡特征：K线上下影线多，实体小
   - 计算公式：锯齿度 = 平均实体幅度 / 平均波动幅度
   - 应用：排除锯齿度最高的前30%股票

2. **无效波动率 (Noise Volatility Ratio)**
   - 识别量化制造的无效波动
   - 计算公式：无效波动率 = 总日内反转次数 / 总涨跌幅绝对值
   - 应用：排除无效波动率排名前20%股票

### B组 - 趋势质量指标（确认机会）

1. **流畅上涨因子 (Smooth Uptrend Factor)**
   - 识别高质量趋势：上涨日集中、回调日短浅
   - 计算公式：流畅度 = 上涨日平均涨幅 / 下跌日平均跌幅
   - 应用：筛选流畅度高且量能配合理想的股票

2. **突破稳定性指标 (Breakout Stability Index)**
   - 判断突破有效性：突破后回踩平稳
   - 观察：突破后回踩振幅、成交量变化
   - 应用：标记突破回踩平稳的股票为高确定性买点

### C组 - 择时风控指标（买卖）

1. **买入信号**：
   - 通过A组过滤 + 满足B组条件
   - 突破后首次出现缩量小实体回踩关键支撑位

2. **止损设置**：
   - 波段低点止损法（非固定百分比）
   - 收盘价跌破且次日无法收回才触发

3. **止盈设置**：
   - 基础止盈：上涨50%-100%时减仓
   - 趋势跟随：移动均线（20日/30日线）
   - 趋势破坏：流畅度恶化或高锯齿度状态

## 使用方法

### 方式1: 使用Python脚本

```python
from anti_quant_strategy import AntiQuantStrategy

# 创建策略实例
strategy = AntiQuantStrategy(initial_capital=1000000)

# 运行回测
results = strategy.run(stock_data)

# 生成报告
strategy.generate_report(results)
```

### 方式2: 使用Web界面

1. 启动Web服务器：
```bash
cd web
python3 app.py
```

2. 打开浏览器访问：http://localhost:8000

3. 上传CSV文件，配置参数，运行回测

## 数据格式

CSV文件必须包含以下列：
- date: 日期
- open: 开盘价
- high: 最高价
- low: 最低价
- close: 收盘价
- volume: 成交量
- value: 成交额

## 回测结果

经过参数优化后的高收益策略：

- **总收益率**: 62.80%
- **初始资金**: ¥1,000,000
- **最终资金**: ¥1,627,970
- **最大回撤**: 7.35%
- **交易次数**: 92次
- **胜率**: 43.2%
- **盈亏比**: 3.2倍

数据来源：akshare（真实A股历史价格，已前复权）

## 安装依赖

```bash
pip install pandas numpy matplotlib akshare flask flask-cors
```

## 注意事项

- 历史表现不代表未来收益
- 实盘交易需考虑交易成本和滑点
- 建议先在模拟环境验证
- 市场环境变化时需调整参数
- 不构成投资建议，仅供参考

## 优化策略

高收益策略的优化要点：

1. **放宽过滤条件**：增加交易机会
2. **激进追涨策略**：捕捉强势股
3. **快速止盈**：及时落袋（+20%止盈）
4. **严格止损**：保护本金（-4%止损）
5. **仓位管理**：单只股票最多12%

## 联系方式

如有问题或建议，欢迎提交Issue或Pull Request。

## License

MIT License
