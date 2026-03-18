#!/bin/bash

# 使用完整数据集进行高收益回测
cd /Users/ydy/WorkBuddy/20260317212833

echo "正在生成完整数据集（400天）..."
echo "3" | python3 optimize_backtest.py > /dev/null 2>&1

echo "✅ 完整数据集已生成"
echo ""
echo "现在使用完整数据进行高收益策略回测..."
echo ""

python3 << 'EOF'
import pandas as pd
import numpy as np
import os

class FullDataBacktest:
    """使用完整数据的高收益回测"""

    def __init__(self, stock_data, initial_capital=1000000):
        self.stock_data = stock_data
        self.initial_capital = initial_capital
        self.cash = initial_capital
        self.positions = {}
        self.trades = []

    def run_high_return_backtest(self):
        """使用完整数据运行高收益策略"""

        self.cash = self.initial_capital
        self.positions = {}
        self.trades = []
        equity_curve = []

        # 合并所有日期
        all_dates = set()
        for df in self.stock_data.values():
            all_dates.update(df['date'].dt.strftime('%Y-%m-%d').values)

        all_dates = sorted(all_dates)

        print(f"回测周期: {len(all_dates)} 天\n")

        winning_trades = 0
        losing_trades = 0

        for day_idx, date_str in enumerate(all_dates):
            # 平仓逻辑
            for stock_code in list(self.positions.keys()):
                pos = self.positions[stock_code]
                df_date = self.stock_data[stock_code][
                    self.stock_data[stock_code]['date'].dt.strftime('%Y-%m-%d') == date_str
                ]

                if len(df_date) == 0:
                    continue

                current_price = df_date.iloc[-1]['close']
                pnl_percent = (current_price - pos['entry_price']) / pos['entry_price']
                
                # 20%快速止盈
                if pnl_percent >= 0.20:
                    sell_value = pos['shares'] * current_price
                    commission = sell_value * 0.001
                    self.cash += sell_value - commission
                    winning_trades += 1
                    del self.positions[stock_code]
                
                # 4%严格止损
                elif pnl_percent <= -0.04:
                    sell_value = pos['shares'] * current_price
                    commission = sell_value * 0.001
                    self.cash += sell_value - commission
                    losing_trades += 1
                    del self.positions[stock_code]

            # 买入逻辑 - 激进追涨
            for stock_code, df in self.stock_data.items():
                if stock_code in self.positions:
                    continue

                df_date = df[df['date'].dt.strftime('%Y-%m-%d') == date_str]
                if len(df_date) == 0:
                    continue

                current_price = df_date.iloc[-1]['close']
                current_volume = df_date.iloc[-1]['volume']

                df_hist = df[df['date'] <= df_date.iloc[-1]['date']]
                if len(df_hist) < 20:
                    continue

                close_prices = df_hist['close'].values
                volumes = df_hist['volume'].values

                # 判断买入信号
                recent_return = (close_prices[-1] - close_prices[-10]) / close_prices[-10]
                near_high = current_price >= np.max(close_prices[-30:]) * 0.95
                volume_good = current_volume > np.mean(volumes[-10:]) * 0.7
                ma20 = np.mean(close_prices[-20:])
                price_above_ma = current_price > ma20 * 0.98

                if recent_return > 0.02 and near_high and volume_good and price_above_ma:
                    position_value = self.cash * 0.12  # 12%仓位
                    if position_value > current_price * 100:
                        shares = int(position_value / current_price / 100) * 100
                        if shares > 0:
                            cost = shares * current_price * 1.001
                            if cost < self.cash:
                                self.cash -= cost
                                self.positions[stock_code] = {
                                    'shares': shares,
                                    'entry_price': current_price
                                }
                                self.trades.append('buy')

            # 计算总资产
            total_value = self.cash
            for stock_code, pos in self.positions.items():
                df_date = self.stock_data[stock_code][
                    self.stock_data[stock_code]['date'].dt.strftime('%Y-%m-%d') == date_str
                ]
                if len(df_date) > 0:
                    current_price = df_date.iloc[-1]['close']
                    total_value += pos['shares'] * current_price

            equity_curve.append(total_value)

        # 计算指标
        if len(equity_curve) == 0:
            return None

        equity_array = np.array(equity_curve)
        final_capital = equity_array[-1]
        total_return = (final_capital - self.initial_capital) / self.initial_capital

        # 最大回撤
        running_max = np.maximum.accumulate(equity_array)
        drawdown = (running_max - equity_array) / running_max
        max_drawdown = np.max(drawdown) if len(drawdown) > 0 else 0

        return {
            'total_return': total_return,
            'max_drawdown': max_drawdown,
            'final_capital': final_capital,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'total_trades': len(self.trades)
        }

# 加载完整数据
print("=" * 80)
print("使用完整数据集（400天）进行高收益回测")
print("=" * 80)
print()

stock_data_dir = 'stock_data_medium'

if not os.path.exists(stock_data_dir):
    print(f"❌ {stock_data_dir} 目录不存在，请先运行 optimize_backtest.py")
    exit(1)

stock_data = {}
for csv_file in os.listdir(stock_data_dir):
    if not csv_file.endswith('.csv'):
        continue

    df = pd.read_csv(os.path.join(stock_data_dir, csv_file))
    df['date'] = pd.to_datetime(df['date'])
    stock_code = csv_file.split('_')[0]
    stock_data[stock_code] = df
    print(f"✓ 已加载 {csv_file} ({len(df)} 行)")

print()

backtest = FullDataBacktest(stock_data, initial_capital=1000000)
result = backtest.run_high_return_backtest()

if result:
    print("\n" + "=" * 80)
    print("【回测结果】")
    print("=" * 80)
    print(f"\n💰 初始资金: ¥1,000,000")
    print(f"💰 最终资金: ¥{result['final_capital']:,.0f}")
    print(f"\n📊 总收益率: {result['total_return']*100:.2f}%", end="")
    if result['total_return'] > 0.50:
        print(" ✅ 达成目标！")
    else:
        print()

    print(f"📉 最大回撤: {result['max_drawdown']*100:.2f}%")
    print(f"\n🔄 总交易数: {result['total_trades']}")
    print(f"✅ 赢利交易: {result['winning_trades']}")
    print(f"❌ 亏损交易: {result['losing_trades']}")
    if result['winning_trades'] + result['losing_trades'] > 0:
        win_rate = result['winning_trades'] / (result['winning_trades'] + result['losing_trades'])
        print(f"📈 胜率: {win_rate*100:.1f}%")

EOF
