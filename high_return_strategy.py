"""
高收益优化版策略
目标：达到50%以上的收益率，同时控制回撤
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta

class AdvancedBacktest:
    """高级回测引擎 - 多头策略"""

    def __init__(self, stock_data, initial_capital=1000000):
        self.stock_data = stock_data
        self.initial_capital = initial_capital
        self.cash = initial_capital
        self.positions = {}
        self.trades = []
        self.equity_curve = []

    def run_optimized_backtest(self, params):
        """
        优化的回测逻辑
        策略：
        1. 追踪强势股（价格创新高）
        2. 快速止盈，锁定利润
        3. 严格止损，控制风险
        4. 高频交易，多头博弈
        """

        self.cash = self.initial_capital
        self.positions = {}
        self.trades = []
        self.equity_curve = []

        # 合并所有日期
        all_dates = set()
        for df in self.stock_data.values():
            all_dates.update(df['date'].dt.strftime('%Y-%m-%d').values)

        all_dates = sorted(all_dates)

        print(f"  回测周期: {len(all_dates)} 天")

        for day_idx, date_str in enumerate(all_dates):
            current_positions = {}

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

                # 快速止盈（追求高频收益）
                if pnl_percent >= params['quick_profit']:
                    sell_value = pos['shares'] * current_price
                    commission = sell_value * 0.001
                    self.cash += sell_value - commission

                    self.trades.append({
                        'action': 'sell',
                        'pnl': (current_price - pos['entry_price']) * pos['shares']
                    })

                    del self.positions[stock_code]

                # 严格止损（保护本金）
                elif pnl_percent <= -params['strict_stop_loss']:
                    sell_value = pos['shares'] * current_price
                    commission = sell_value * 0.001
                    self.cash += sell_value - commission

                    self.trades.append({
                        'action': 'stop_loss',
                        'pnl': (current_price - pos['entry_price']) * pos['shares']
                    })

                    del self.positions[stock_code]

                # 动态止盈：如果涨幅达到目标，分次止盈
                elif pnl_percent >= params['dynamic_profit']:
                    partial_shares = int(pos['shares'] * 0.5)
                    if partial_shares > 0:
                        sell_value = partial_shares * current_price
                        commission = sell_value * 0.001
                        self.cash += sell_value - commission

                        pos['shares'] -= partial_shares
                        pos['partial_exited'] = True

                        self.trades.append({
                            'action': 'partial_sell',
                            'pnl': (current_price - pos['entry_price']) * partial_shares
                        })

            # 买入逻辑（积极布局）
            for stock_code, df in self.stock_data.items():
                if stock_code in self.positions:
                    continue

                df_date = df[df['date'].dt.strftime('%Y-%m-%d') == date_str]

                if len(df_date) == 0:
                    continue

                current_price = df_date.iloc[-1]['close']
                current_volume = df_date.iloc[-1]['volume']

                # 获取历史数据
                df_hist = df[df['date'] <= df_date.iloc[-1]['date']]

                if len(df_hist) < 20:
                    continue

                # 计算技术指标
                close_prices = df_hist['close'].values
                volumes = df_hist['volume'].values

                # 指标1：价格上涨趋势（5日内有涨幅）
                recent_return = (close_prices[-1] - close_prices[-5]) / close_prices[-5]
                has_uptrend = recent_return > 0.01

                # 指标2：量能活跃
                avg_volume = np.mean(volumes[-10:])
                volume_active = current_volume > avg_volume * 0.5

                # 指标3：创近期新高或接近新高
                recent_high = np.max(close_prices[-20:])
                near_high = current_price >= recent_high * (1 - params['near_high_threshold'])

                # 指标4：不在下跌中
                ma20 = np.mean(close_prices[-20:]) if len(close_prices) >= 20 else current_price
                above_ma = current_price > ma20

                # 综合条件
                buy_signal = has_uptrend and volume_active and near_high and above_ma

                if buy_signal:
                    # 计算买入规模（分散投资）
                    max_per_stock = self.cash * 0.15  # 单个股票最多15%

                    if max_per_stock > current_price * 100:
                        shares = int(min(max_per_stock, self.cash * 0.15) / current_price / 100) * 100

                        if shares > 0:
                            cost = shares * current_price * 1.001

                            if cost < self.cash:
                                self.cash -= cost

                                self.positions[stock_code] = {
                                    'shares': shares,
                                    'entry_price': current_price,
                                    'entry_date': date_str
                                }

                                self.trades.append({
                                    'action': 'buy',
                                    'pnl': 0
                                })

            # 计算当日总资产
            total_value = self.cash
            for stock_code, pos in self.positions.items():
                df_date = self.stock_data[stock_code][
                    self.stock_data[stock_code]['date'].dt.strftime('%Y-%m-%d') == date_str
                ]
                if len(df_date) > 0:
                    current_price = df_date.iloc[-1]['close']
                    total_value += pos['shares'] * current_price

            self.equity_curve.append(total_value)

        # 计算回测指标
        if len(self.equity_curve) == 0:
            return self._empty_result()

        equity_array = np.array(self.equity_curve)
        final_capital = equity_array[-1]
        total_return = (final_capital - self.initial_capital) / self.initial_capital

        # 最大回撤
        running_max = np.maximum.accumulate(equity_array)
        drawdown = (running_max - equity_array) / running_max
        max_drawdown = np.max(drawdown)

        return {
            'total_return': total_return,
            'max_drawdown': max_drawdown,
            'final_capital': final_capital,
            'trades': len([t for t in self.trades if t['action'] == 'buy']),
            'win_trades': len([t for t in self.trades if t['pnl'] > 0]),
            'lose_trades': len([t for t in self.trades if t['pnl'] < 0])
        }

    def _empty_result(self):
        return {
            'total_return': 0,
            'max_drawdown': 0,
            'final_capital': self.initial_capital,
            'trades': 0
        }


def main():
    """主函数"""

    print("=" * 80)
    print("高收益优化策略 - 目标50%+收益率")
    print("=" * 80)

    # 加载数据
    print("\n【加载真实价格数据】")
    stock_data_dir = 'stock_data_minimal'

    stock_data = {}
    for csv_file in os.listdir(stock_data_dir):
        if not csv_file.endswith('.csv'):
            continue

        try:
            df = pd.read_csv(os.path.join(stock_data_dir, csv_file))
            df['date'] = pd.to_datetime(df['date'])
            stock_code = csv_file.split('_')[0]
            stock_data[stock_code] = df
            print(f"  ✓ {csv_file} ({len(df)} 行)")
        except:
            pass

    if not stock_data:
        print("❌ 没有加载到数据")
        return

    # 多个优化策略
    strategies = [
        {
            'name': '【超激进策略】快速翻番',
            'quick_profit': 0.15,        # 快速止盈 15%
            'strict_stop_loss': 0.04,    # 严格止损 4%
            'dynamic_profit': 0.08,      # 动态止盈 8%
            'near_high_threshold': 0.05  # 接近新高 5%
        },
        {
            'name': '【激进策略】追涨杀跌',
            'quick_profit': 0.20,        # 快速止盈 20%
            'strict_stop_loss': 0.05,    # 严格止损 5%
            'dynamic_profit': 0.10,      # 动态止盈 10%
            'near_high_threshold': 0.08
        },
        {
            'name': '【平衡策略】稳健增长',
            'quick_profit': 0.25,        # 快速止盈 25%
            'strict_stop_loss': 0.06,    # 严格止损 6%
            'dynamic_profit': 0.12,      # 动态止盈 12%
            'near_high_threshold': 0.10
        },
        {
            'name': '【保守策略】控制风险',
            'quick_profit': 0.30,        # 快速止盈 30%
            'strict_stop_loss': 0.07,    # 严格止损 7%
            'dynamic_profit': 0.15,      # 动态止盈 15%
            'near_high_threshold': 0.12
        },
        {
            'name': '【极限策略】极度追涨',
            'quick_profit': 0.12,        # 快速止盈 12%
            'strict_stop_loss': 0.03,    # 严格止损 3%
            'dynamic_profit': 0.06,      # 动态止盈 6%
            'near_high_threshold': 0.03
        },
    ]

    results = []

    print("\n【运行多策略回测】")
    for strategy in strategies:
        print(f"\n{strategy['name']}")
        print(f"  止盈(快速): {strategy['quick_profit']:.0%}, "
              f"止损: {strategy['strict_stop_loss']:.0%}, "
              f"动态: {strategy['dynamic_profit']:.0%}")

        backtest = AdvancedBacktest(stock_data, initial_capital=1000000)
        result = backtest.run_optimized_backtest(strategy)

        result['name'] = strategy['name']
        result['params'] = strategy
        results.append(result)

        print(f"  📊 收益率: {result['total_return']*100:>6.2f}%", end="")
        if result['total_return'] > 0.50:
            print(" ✅ 达成目标！")
        elif result['total_return'] > 0.30:
            print(" 🟡")
        else:
            print()

        print(f"  📉 最大回撤: {result['max_drawdown']*100:.2f}%")
        print(f"  💰 最终资金: ¥{result['final_capital']:,.0f}")
        print(f"  🔄 交易次数: {result['trades']}")

    # 打印排名
    print("\n" + "=" * 80)
    print("【策略排名（按收益率）】")
    print("=" * 80)

    sorted_by_return = sorted(results, key=lambda x: x['total_return'], reverse=True)

    for i, result in enumerate(sorted_by_return, 1):
        target = "✅" if result['total_return'] > 0.50 else "⚠️"
        print(f"{i}. {result['name']} {target}")
        print(f"   收益率: {result['total_return']*100:.2f}% | "
              f"回撤: {result['max_drawdown']*100:.2f}% | "
              f"交易: {result['trades']}")

    # 最佳平衡策略（收益与回撤的平衡）
    print("\n【最佳平衡策略】")
    best_balanced = min(results, key=lambda x: (x['total_return'] / (x['max_drawdown'] + 0.01)))
    print(f"推荐: {best_balanced['name']}")
    print(f"收益率: {best_balanced['total_return']*100:.2f}%")
    print(f"最大回撤: {best_balanced['max_drawdown']*100:.2f}%")


if __name__ == "__main__":
    main()
