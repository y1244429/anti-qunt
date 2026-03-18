"""
下载指定股票的历史数据并生成CSV文件
使用 akshare 获取A股数据
"""

import akshare as ak
import pandas as pd
from datetime import datetime, timedelta
import os

# 股票列表
stock_list = {
    '300274': '阳光电源',
    '002202': '金风科技',
    '002371': '北方华创',
    '603929': '亚翔集成',
    '300308': '中际旭创'
}

# 下载参数
period = "daily"  # 日线数据
start_date = "20230101"  # 开始日期
end_date = datetime.now().strftime("%Y%m%d")  # 结束日期（今天）

print("=" * 70)
print("股票数据下载工具")
print("=" * 70)
print(f"下载日期范围: {start_date} ~ {end_date}")
print(f"股票数量: {len(stock_list)}")
print("=" * 70)

# 创建输出目录
output_dir = 'stock_data'
if not os.path.exists(output_dir):
    os.makedirs(output_dir)

# 下载每只股票的数据
for stock_code, stock_name in stock_list.items():
    print(f"\n正在下载: {stock_name} ({stock_code})...")

    try:
        # 使用 akshare 下载A股数据
        # 判断是深市还是沪市
        if stock_code.startswith('6'):
            # 沪市
            df = ak.stock_zh_a_hist(symbol=stock_code, period=period,
                                   start_date=start_date, end_date=end_date,
                                   adjust="qfq")  # 前复权
        else:
            # 深市
            df = ak.stock_zh_a_hist(symbol=stock_code, period=period,
                                   start_date=start_date, end_date=end_date,
                                   adjust="qfq")  # 前复权

        if df.empty:
            print(f"  ❌ {stock_name} 没有数据")
            continue

        # 重命名列以匹配策略要求
        df = df.rename(columns={
            '日期': 'date',
            '开盘': 'open',
            '收盘': 'close',
            '最高': 'high',
            '最低': 'low',
            '成交量': 'volume',
            '成交额': 'value'
        })

        # 选择需要的列
        df = df[['date', 'open', 'high', 'low', 'close', 'volume', 'value']]

        # 确保日期格式正确
        df['date'] = pd.to_datetime(df['date'])

        # 计算成交额（如果缺少）
        if 'value' in df.columns:
            df['value'] = df['value'].astype(float)
        else:
            df['value'] = df['close'] * df['volume']

        # 保存为CSV
        output_file = os.path.join(output_dir, f"{stock_code}_{stock_name}.csv")
        df.to_csv(output_file, index=False, encoding='utf-8-sig')

        print(f"  ✓ 下载成功")
        print(f"  - 文件: {output_file}")
        print(f"  - 数据行数: {len(df)}")
        print(f"  - 日期范围: {df['date'].min()} ~ {df['date'].max()}")
        print(f"  - 最新价格: {df['close'].iloc[-1]:.2f}")

    except Exception as e:
        print(f"  ❌ 下载失败: {str(e)}")
        continue

print("\n" + "=" * 70)
print("下载完成！")
print("=" * 70)

# 生成回测配置文件
config_file = os.path.join(output_dir, 'backtest_config.txt')
with open(config_file, 'w', encoding='utf-8') as f:
    f.write("=" * 70 + "\n")
    f.write("Anti-量化交易策略 - 回测配置\n")
    f.write("=" * 70 + "\n\n")

    f.write("初始资金: 1,000,000 元\n\n")
    f.write("股票列表:\n")
    for stock_code, stock_name in stock_list.items():
        csv_file = os.path.join(output_dir, f"{stock_code}_{stock_name}.csv")
        if os.path.exists(csv_file):
            df = pd.read_csv(csv_file)
            f.write(f"  - {stock_name} ({stock_code}): {len(df)} 条数据\n")
        else:
            f.write(f"  - {stock_name} ({stock_code}): 数据下载失败\n")

    f.write("\n使用说明:\n")
    f.write("1. 在Web界面中上传 stock_data 目录下的CSV文件\n")
    f.write("2. 设置初始资金为 1,000,000\n")
    f.write("3. 点击'运行回测'按钮\n")

print(f"\n配置文件已保存: {config_file}")
