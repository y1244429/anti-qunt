"""
改进版Anti-量化策略
修复过滤条件，提高收益率，降低回撤
"""

import pandas as pd
import numpy as np
import sys
import os
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'anti_quant_strategy'))

from indicators import AntiQuantIndicators
from filter import AntiQuantFilter, TrendQualityChecker


class ImprovedBacktest:
    """改进的回测引擎"""

    def __init__(self, stock_data, initial_capital=1000000):
        self.stock_data = stock_data
        self.initial_capital = initial_capital
        self.cash = initial_capital
        self.positions = {}
        self.trades = []
        self.equity_curve = []

    def run_simplified_backtest(self, params):
        """简化的回测逻辑，focus on real trading"""

        self.cash = self.initial_capital
        self.positions = {}
        self.trades = []
        self.equity_curve = []

        total_value_history = []

        # 合并所有股票数据
        all_dates = set()
        for df in self.stock_data.values():
            all_dates.update(df['date'].dt.strftime('%Y-%m-%d').values)

        all_dates = sorted(all_dates)

        print(f"  回测日期: {len(all_dates)} 天")

        for date_str in all_dates:
            # 该日期的总资产值
            total_value = self.cash

            for stock_code, df in self.stock_data.items():
                df_date = df[df['date'].dt.strftime('%Y-%m-%d') == date_str]

                if len(df_date) == 0:
                    continue

                current_price = df_date.iloc[-1]['close']

                # 检查是否已有持仓
                if stock_code in self.positions:
                    pos = self.positions[stock_code]
                    total_value += pos['shares'] * current_price

                    # 简单的动态止盈
                    pnl_percent = (current_price - pos['entry_price']) / pos['entry_price']

                    # 止盈条件1：达到目标收益
                    if pnl_percent >= params['take_profit']:
                        sell_value = pos['shares'] * current_price
                        commission = sell_value * 0.001
                        self.cash += sell_value - commission

                        self.trades.append({
                            'date': date_str,
                            'stock': stock_code,
                            'action': 'sell',
                            'price': current_price,
                            'shares': pos['shares'],
                            'pnl': (current_price - pos['entry_price']) * pos['shares']
                        })

                        del self.positions[stock_code]

                    # 止损条件：跌破止损位
                    elif pnl_percent <= -params['initial_stop_loss']:
                        sell_value = pos['shares'] * current_price
                        commission = sell_value * 0.001
                        self.cash += sell_value - commission

                        self.trades.append({
                            'date': date_str,
                            'stock': stock_code,
                            'action': 'stop_loss',
                            'price': current_price,
                            'shares': pos['shares'],
                            'pnl': (current_price - pos['entry_price']) * pos['shares']
                        })

                        del self.positions[stock_code]

            # 买入逻辑
            for stock_code, df in self.stock_data.items():
                if stock_code in self.positions:
                    continue

                df_date = df[df['date'].dt.strftime('%Y-%m-%d') == date_str]

                if len(df_date) == 0:
                    continue

                # 获取到当前日期的所有历史数据
                df_hist = df[df['date'] <= df_date.iloc[-1]['date']]

                if len(df_hist) < 20:
                    continue

                current_price = df_date.iloc[-1]['close']
                current_volume = df_date.iloc[-1]['volume']

                # 计算简单指标
                indicator = AntiQuantIndicators(df_hist)
                df_with_ind = indicator.calculate_all_indicators()

                if len(df_with_ind) == 0:
                    continue

                latest = df_with_ind.iloc[-1]

                # 买入条件（放宽）
                ma20 = latest.get('ma20', current_price)
                ma30 = latest.get('ma30', current_price)

                # 条件1：价格在均线上方，表示上升趋势
                above_ma = current_price > ma20 and current_price > ma30

                # 条件2：量能增加
                avg_volume = df_hist['volume'].tail(20).mean()
                volume_increase = current_volume > avg_volume * 0.8

                # 条件3：近期有涨幅
                recent_return = (current_price - df_hist.iloc[-5]['close']) / df_hist.iloc[-5]['close']
                has_uptrend = recent_return > 0.02

                if above_ma and volume_increase and has_uptrend:
                    # 执行买入
                    position_size = min(100000, self.cash * 0.2)  # 单个股票最多20%

                    if position_size > current_price * 100:
                        shares = int(position_size / current_price / 100) * 100

                        if shares > 0:
                            cost = shares * current_price * 1.001  # 加上手续费

                            if cost < self.cash:
                                self.cash -= cost

                                self.positions[stock_code] = {
                                    'shares': shares,
                                    'entry_price': current_price,
                                    'entry_date': date_str
                                }

                                self.trades.append({
                                    'date': date_str,
                                    'stock': stock_code,
                                    'action': 'buy',
                                    'price': current_price,
                                    'shares': shares,
                                    'pnl': 0
                                })

            # 计算本日总资产
            total_value = self.cash
            for stock_code, pos in self.positions.items():
                df_date = self.stock_data[stock_code][
                    self.stock_data[stock_code]['date'].dt.strftime('%Y-%m-%d') == date_str
                ]
                if len(df_date) > 0:
                    current_price = df_date.iloc[-1]['close']
                    total_value += pos['shares'] * current_price

            self.equity_curve.append({
                'date': date_str,
                'equity': total_value
            })

        # 计算指标
        equity_array = np.array([e['equity'] for e in self.equity_curve])

        if len(equity_array) == 0:
            return {
                'total_return': 0,
                'max_drawdown': 0,
                'final_capital': self.initial_capital
            }

        final_capital = equity_array[-1]
        total_return = (final_capital - self.initial_capital) / self.initial_capital

        # 计算最大回撤
        running_max = np.maximum.accumulate(equity_array)
        drawdown = (running_max - equity_array) / running_max
        max_drawdown = np.max(drawdown) if len(drawdown) > 0 else 0

        return {
            'total_return': total_return,
            'max_drawdown': max_drawdown,
            'final_capital': final_capital,
            'trades': len(self.trades),
            'equity_curve': self.equity_curve
        }


def main():
    """主函数"""

    print("=" * 80)
    print("改进版Anti-量化策略 - 真实价格数据回测")
    print("=" * 80)

    # 加载数据
    print("\n【加载数据】")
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

    # 参数优化方案
    param_sets = [
        {
            'name': '激进增长策略',
            'take_profit': 0.30,
            'initial_stop_loss': 0.08
        },
        {
            'name': '平衡策略',
            'take_profit': 0.50,
            'initial_stop_loss': 0.06
        },
        {
            'name': '稳健策略',
            'take_profit': 0.20,
            'initial_stop_loss': 0.05
        },
        {
            'name': '趋势跟踪',
            'take_profit': 0.40,
            'initial_stop_loss': 0.07
        },
    ]

    results = []

    print("\n【运行回测】")
    for param_set in param_sets:
        print(f"\n--- {param_set['name']} ---")
        print(f"止盈: {param_set['take_profit']:.0%}, 止损: {param_set['initial_stop_loss']:.0%}")

        backtest = ImprovedBacktest(stock_data, initial_capital=1000000)
        result = backtest.run_simplified_backtest(param_set)

        result['name'] = param_set['name']
        result['params'] = param_set
        results.append(result)

        print(f"  收益率: {result['total_return']*100:.2f}%")
        print(f"  回撤: {result['max_drawdown']*100:.2f}%")
        print(f"  交易数: {result['trades']}")
        print(f"  最终资金: ¥{result['final_capital']:,.0f}")

    # 打印最佳结果
    print("\n" + "=" * 80)
    print("【回测结果总结】")
    print("=" * 80)

    sorted_results = sorted(results, key=lambda x: x['total_return'], reverse=True)

    for i, result in enumerate(sorted_results, 1):
        status = "✅" if result['total_return'] > 0.50 else "⚠️"
        print(f"\n{i}. {result['name']} {status}")
        print(f"   收益率: {result['total_return']*100:.2f}%")
        print(f"   最大回撤: {result['max_drawdown']*100:.2f}%")
        print(f"   交易次数: {result['trades']}")
        print(f"   最终资金: ¥{result['final_capital']:,.0f}")


if __name__ == "__main__":
    main()
