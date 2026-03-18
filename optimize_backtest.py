"""
优化回测性能的脚本
提供多种方式加速回测
"""

import pandas as pd
import numpy as np
import os

print("=" * 70)
print("回测性能优化工具")
print("=" * 70)

# 原始数据目录
input_dir = 'stock_data'
# 优化后的数据目录
output_dirs = {
    'min': 'stock_data_minimal',     # 最小数据（最近100天）
    'short': 'stock_data_short',      # 短期数据（最近200天）
    'medium': 'stock_data_medium',     # 中期数据（最近400天）
    'resampled': 'stock_data_weekly'  # 周线数据（降低采样频率）
}

# 选择优化方案
print("\n请选择优化方案：")
print("1. 最小数据集（最近100天）- 快速测试")
print("2. 短期数据集（最近200天）- 平衡性能")
print("3. 中期数据集（最近400天）- 较完整")
print("4. 周线数据集（降低频率）- 更快")
print("5. 仅选择部分股票（3只）")
print("\n输入选项 (1-5): ", end='')

choice = input().strip()

print("\n" + "=" * 70)

if choice == '1':
    # 最小数据集：最近100天
    print("正在生成最小数据集（最近100天）...")
    output_dir = output_dirs['min']
    days = 100

elif choice == '2':
    # 短期数据集：最近200天
    print("正在生短期数据集（最近200天）...")
    output_dir = output_dirs['short']
    days = 200

elif choice == '3':
    # 中期数据集：最近400天
    print("正在生中期数据集（最近400天）...")
    output_dir = output_dirs['medium']
    days = 400

elif choice == '4':
    # 周线数据：降低采样频率
    print("正在生周线数据集（降低频率）...")
    output_dir = output_dirs['resampled']

elif choice == '5':
    # 部分股票
    print("正在生成部分股票数据集（3只）...")
    output_dir = 'stock_data_selected'
    selected_stocks = [
        '300274_阳光电源.csv',
        '002202_金风科技.csv',
        '002371_北方华创.csv'
    ]

else:
    print("无效选择，使用最小数据集")
    output_dir = output_dirs['min']
    days = 100

# 创建输出目录
if not os.path.exists(output_dir):
    os.makedirs(output_dir)

# 处理数据
csv_files = [f for f in os.listdir(input_dir) if f.endswith('.csv') and f != 'backtest_config.txt']

print(f"\n处理 {len(csv_files)} 个文件...")

for csv_file in csv_files:
    # 如果选择部分股票
    if choice == '5' and csv_file not in selected_stocks:
        continue

    print(f"\n处理: {csv_file}")

    try:
        # 读取数据
        df = pd.read_csv(os.path.join(input_dir, csv_file))

        if choice in ['1', '2', '3']:
            # 截取最近N天
            df = df.tail(days)
            print(f"  - 截取最近 {days} 天: {len(df)} 行")

        elif choice == '4':
            # 转换为周线数据
            df['date'] = pd.to_datetime(df['date'])
            df = df.set_index('date')

            # 按周重采样
            weekly_df = pd.DataFrame()
            weekly_df['open'] = df['open'].resample('W').first()
            weekly_df['high'] = df['high'].resample('W').max()
            weekly_df['low'] = df['low'].resample('W').min()
            weekly_df['close'] = df['close'].resample('W').last()
            weekly_df['volume'] = df['volume'].resample('W').sum()
            weekly_df['value'] = df['value'].resample('W').sum()

            # 重置索引
            weekly_df = weekly_df.reset_index()
            weekly_df['date'] = weekly_df['date'].dt.strftime('%Y-%m-%d')

            df = weekly_df.dropna()
            print(f"  - 转换为周线: {len(df)} 行")

        # 保存优化后的数据
        output_file = os.path.join(output_dir, csv_file)
        df.to_csv(output_file, index=False)

        print(f"  ✓ 保存到: {output_file}")
        print(f"  - 日期范围: {df['date'].iloc[0]} ~ {df['date'].iloc[-1]}")
        print(f"  - 文件大小: {os.path.getsize(output_file) / 1024:.1f} KB")

    except Exception as e:
        print(f"  ❌ 错误: {str(e)}")
        continue

# 复制配置文件
if os.path.exists(os.path.join(input_dir, 'backtest_config.txt')):
    import shutil
    shutil.copy(
        os.path.join(input_dir, 'backtest_config.txt'),
        os.path.join(output_dir, 'backtest_config.txt')
    )

print("\n" + "=" * 70)
print("优化完成！")
print("=" * 70)
print(f"\n优化后的数据保存在: {output_dir}/")
print(f"文件数量: {len([f for f in os.listdir(output_dir) if f.endswith('.csv')])}")

print("\n使用方法:")
print("1. 在Web界面上传优化后的CSV文件")
print("2. 运行回测")
print("\n建议:")
print("  - 测试阶段：使用选项1（最小数据集）")
print("  - 调试阶段：使用选项2（短期数据集）")
print("  - 完整回测：使用选项3（中期数据集）")
print("  - 快速概览：使用选项4（周线数据）")
