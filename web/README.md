# Anti-量化交易策略系统 - Web版

## 快速启动

### 1. 安装依赖

```bash
cd web
pip install -r requirements.txt
```

### 2. 启动服务器

```bash
python app.py
```

服务器将在 `http://localhost:5000` 启动

### 3. 访问应用

在浏览器中打开: `http://localhost:5000`

## 功能说明

### 📊 数据上传
- 支持拖拽上传CSV格式的股票数据
- 支持批量上传多个文件
- 自动验证数据格式

### ⚙️ 参数配置
- **初始资金**: 回测的起始资金
- **手续费率**: 每次交易的手续费比例
- **滑点**: 每次交易的滑点比例
- **锯齿度阈值**: 用于过滤量化震荡股
- **无效波动率阈值**: 用于过滤无效波动
- **流畅度阈值**: 用于确认趋势质量
- **初始止损比例**: 开仓后的止损比例
- **移动止损比例**: 盈利后的移动止损比例

### 🚀 回测功能
- 一键运行回测
- 实时显示回测进度
- 详细的日志输出

### 📈 结果展示
- **资金曲线**: 展示资产净值变化和回撤
- **交易记录**: 完整的买卖记录
- **详细报告**: 策略表现分析和建议

## API接口

### POST /api/backtest
运行回测

**请求体:**
```json
{
  "initial_capital": 100000,
  "commission_rate": 0.001,
  "slippage": 0.001,
  "sawtooth_threshold": 0.3,
  "noise_threshold": 5.0,
  "smooth_threshold": 2.0,
  "initial_stop_loss": 0.08,
  "trailing_stop": 0.05,
  "stocks": ["STOCK001", "STOCK002"]
}
```

**响应:**
```json
{
  "success": true,
  "data": {
    "total_return": 0.1523,
    "max_drawdown": 0.0856,
    "sharpe_ratio": 1.45,
    "win_rate": 0.65,
    "total_trades": 15,
    "profit_factor": 1.8,
    "final_capital": 115230.0,
    "equity_curve": [...],
    "trades": [...]
  }
}
```

### POST /api/analyze
分析单只股票

### POST /api/generate_sample
生成示例数据

### POST /api/upload_csv
上传CSV文件

### GET /api/health
健康检查

## CSV数据格式要求

上传的CSV文件需要包含以下列:

- `open`: 开盘价
- `high`: 最高价
- `low`: 最低价
- `close`: 收盘价
- `volume`: 成交量
- `value`: 成交额

示例:
```csv
date,open,high,low,close,volume,value
2024-01-01,10.5,11.2,10.3,10.8,1000000,10800000
2024-01-02,10.8,11.5,10.6,11.2,1200000,13440000
...
```

## 技术栈

- **后端**: Flask + Python
- **前端**: HTML5 + CSS3 + JavaScript
- **可视化**: Chart.js
- **数据处理**: Pandas + NumPy

## 注意事项

1. 首次使用建议先点击"生成示例数据"测试系统
2. 上传的CSV文件必须包含所有必需列
3. 参数调整会影响回测结果，建议多次测试
4. 回测结果仅供参考，不构成投资建议

## 系统特色

- ✅ 现代化的UI设计
- ✅ 实时进度反馈
- ✅ 交互式图表
- ✅ 响应式布局
- ✅ 完整的回测框架
- ✅ 详细的分析报告

## 问题反馈

如遇到问题，请检查:
1. 是否安装了所有依赖
2. 服务器是否正常启动
3. 上传的数据格式是否正确
4. 浏览器控制台是否有错误信息
