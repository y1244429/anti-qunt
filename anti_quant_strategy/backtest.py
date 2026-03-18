"""
Anti-量化交易策略回测框架
对策略进行历史数据回测，评估表现
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

from indicators import AntiQuantIndicators
from filter import AntiQuantFilter, TrendQualityChecker
from signals import BuySignalGenerator, RiskManager, PositionManager


class BacktestEngine:
    """回测引擎"""

    def __init__(self,
                 initial_capital: float = 100000,
                 commission_rate: float = 0.001,
                 slippage: float = 0.001):
        """
        初始化回测引擎

        Parameters:
        -----------
        initial_capital : float
            初始资金，默认10万
        commission_rate : float
            手续费率，默认0.1%
        slippage : float
            滑点，默认0.1%
        """
        self.initial_capital = initial_capital
        self.commission_rate = commission_rate
        self.slippage = slippage

        # 策略组件
        self.filter = AntiQuantFilter()
        self.trend_checker = TrendQualityChecker()
        self.buy_signal_gen = BuySignalGenerator()
        self.risk_manager = RiskManager()
        self.position_manager = PositionManager(self.risk_manager)

        # 回测状态
        self.capital = initial_capital
        self.positions = {}  # 当前持仓
        self.cash = initial_capital
        self.trades = []  # 交易记录
        self.equity_curve = []  # 资金曲线

    def _calculate_buy_price(self, price: float) -> float:
        """计算买入价格（考虑滑点）"""
        return price * (1 + self.slippage)

    def _calculate_sell_price(self, price: float) -> float:
        """计算卖出价格（考虑滑点）"""
        return price * (1 - self.slippage)

    def _calculate_commission(self, amount: float) -> float:
        """计算手续费"""
        return amount * self.commission_rate

    def run_backtest(self, stock_data: Dict[str, pd.DataFrame],
                    start_date: str = None, end_date: str = None) -> Dict[str, Any]:
        """
        运行回测

        Parameters:
        -----------
        stock_data : Dict[str, pd.DataFrame]
            股票代码到OHLCV数据的映射
        start_date : str
            回测开始日期
        end_date : str
            回测结束日期

        Returns:
        --------
        Dict[str, Any]
            回测结果
        """
        self._reset_state()

        # 第一步：选股过滤
        print("步骤1: 执行选股过滤...")
        filter_result = self.filter.filter_stock_pool(stock_data)
        clean_pool = filter_result['clean_pool']
        print(f"  通过过滤: {len(clean_pool)} 只股票")

        # 第二步：趋势质量检查
        print("步骤2: 趋势质量检查...")
        quality_pool = {}
        for stock_code, df in clean_pool.items():
            quality_check = self.trend_checker.check_trend_quality(df)
            if quality_check['is_high_quality']:
                quality_pool[stock_code] = df

        print(f"  高质量趋势: {len(quality_pool)} 只股票")

        # 第三步：逐日回测
        print("步骤3: 开始回测...")

        # 确定日期范围
        all_dates = set()
        for df in quality_pool.values():
            all_dates.update(df.index)

        all_dates = sorted(all_dates)
        if start_date:
            all_dates = [d for d in all_dates if d >= pd.to_datetime(start_date)]
        if end_date:
            all_dates = [d for d in all_dates if d <= pd.to_datetime(end_date)]

        print(f"  回测日期范围: {len(all_dates)} 个交易日")

        for date in all_dates:
            self._process_single_day(quality_pool, date)

            # 记录资金曲线
            total_value = self.cash + sum(
                self._calculate_position_value(stock_code)
                for stock_code in self.positions
            )
            self.equity_curve.append({
                'date': date,
                'equity': total_value,
                'cash': self.cash
            })

        # 第四步：计算回测结果
        print("步骤4: 计算回测指标...")
        results = self._calculate_results()

        return results

    def _reset_state(self):
        """重置回测状态"""
        self.capital = self.initial_capital
        self.positions = {}
        self.cash = self.initial_capital
        self.trades = []
        self.equity_curve = []

    def _process_single_day(self, stock_data: Dict[str, pd.DataFrame], date):
        """处理单个交易日"""
        for stock_code, df in stock_data.items():
            if date not in df.index:
                continue

            # 获取当日及之前的数据
            df_slice = df.loc[:date]

            if len(df_slice) < 30:
                continue

            # 检查是否有持仓
            if stock_code in self.positions:
                # 更新持仓
                current_price = df_slice.loc[date, 'close']
                pos_info = self.position_manager.update_position(
                    stock_code, df_slice, current_price
                )

                # 处理退出信号
                if pos_info['exit_action'] and pos_info['exit_ratio'] > 0:
                    self._close_position(
                        stock_code,
                        current_price,
                        pos_info['exit_action'],
                        pos_info['exit_ratio']
                    )
            else:
                # 检查买入信号
                buy_signal = self.buy_signal_gen.check_buy_conditions(df_slice)

                if buy_signal['signal']:
                    # 执行买入
                    current_price = df_slice.loc[date, 'close']
                    self._open_position(stock_code, current_price, date)

    def _open_position(self, stock_code: str, price: float, date):
        """
        开仓

        默认使用等权配置，每只股票占用10%资金
        """
        # 计算可用资金（限制单只股票占用10%）
        max_position_value = self.initial_capital * 0.1

        if self.cash < max_position_value:
            return

        # 计算买入价格和数量
        buy_price = self._calculate_buy_price(price)
        commission = self._calculate_commission(max_position_value)

        # 可用买入金额
        available_for_stock = max_position_value - commission

        if available_for_stock <= 0:
            return

        shares = int(available_for_stock / buy_price / 100) * 100  # 按手买入

        if shares <= 0:
            return

        # 实际花费
        actual_cost = shares * buy_price + commission

        # 更新现金
        self.cash -= actual_cost

        # 记录持仓
        self.positions[stock_code] = {
            'shares': shares,
            'entry_price': buy_price,
            'entry_date': date,
            'current_price': buy_price
        }

        # 使用PositionManager开仓
        self.position_manager.open_position(stock_code, pd.DataFrame(), buy_price)

        # 记录交易
        self.trades.append({
            'date': date,
            'stock_code': stock_code,
            'action': 'buy',
            'price': buy_price,
            'shares': shares,
            'amount': actual_cost,
            'cash_after': self.cash
        })

    def _close_position(self, stock_code: str, price: float,
                        reason: str, exit_ratio: float):
        """平仓"""
        if stock_code not in self.positions:
            return

        pos = self.positions[stock_code]

        # 计算卖出数量
        shares_to_sell = int(pos['shares'] * exit_ratio)
        shares_to_sell = (shares_to_sell // 100) * 100  # 按手卖出

        if shares_to_sell <= 0:
            return

        # 计算卖出价格和手续费
        sell_price = self._calculate_sell_price(price)
        amount = shares_to_sell * sell_price
        commission = self._calculate_commission(amount)

        # 实际收入
        actual_income = amount - commission

        # 更新现金
        self.cash += actual_income

        # 更新持仓
        pos['shares'] -= shares_to_sell

        # 计算盈亏
        entry_cost = shares_to_sell * pos['entry_price']
        pnl = actual_income - entry_cost
        pnl_percent = pnl / entry_cost

        # 记录交易
        self.trades.append({
            'date': pd.Timestamp.now(),  # 简化处理
            'stock_code': stock_code,
            'action': 'sell',
            'price': sell_price,
            'shares': shares_to_sell,
            'amount': actual_income,
            'reason': reason,
            'pnl': pnl,
            'pnl_percent': pnl_percent,
            'cash_after': self.cash
        })

        # 如果全部卖出，删除持仓
        if pos['shares'] <= 0:
            del self.positions[stock_code]

    def _calculate_position_value(self, stock_code: str) -> float:
        """计算持仓价值"""
        if stock_code not in self.positions:
            return 0
        pos = self.positions[stock_code]
        return pos['shares'] * pos['current_price']

    def _calculate_results(self) -> Dict[str, Any]:
        """计算回测结果"""
        # 最终资产
        final_capital = self.cash + sum(
            pos['shares'] * pos['current_price']
            for pos in self.positions.values()
        )

        # 总收益率
        total_return = (final_capital - self.initial_capital) / self.initial_capital

        # 资金曲线DataFrame
        equity_df = pd.DataFrame(self.equity_curve)

        # 最大回撤
        if len(equity_df) > 0:
            equity_df['drawdown'] = (equity_df['equity'].cummax() - equity_df['equity']) / equity_df['equity'].cummax()
            max_drawdown = equity_df['drawdown'].max()
        else:
            max_drawdown = 0

        # 交易统计
        if len(self.trades) == 0:
            # 没有交易记录
            return {
                'initial_capital': self.initial_capital,
                'final_capital': self.initial_capital,
                'total_return': 0,
                'max_drawdown': 0,
                'total_trades': 0,
                'win_rate': 0,
                'avg_win': 0,
                'avg_loss': 0,
                'profit_factor': 0,
                'sharpe_ratio': 0,
                'equity_curve': equity_df,
                'trades': pd.DataFrame()
            }

        trades_df = pd.DataFrame(self.trades)
        sell_trades = trades_df[trades_df['action'] == 'sell']

        win_rate = 0
        avg_win = 0
        avg_loss = 0
        profit_factor = 0

        if len(sell_trades) > 0:
            win_trades = sell_trades[sell_trades['pnl'] > 0]
            loss_trades = sell_trades[sell_trades['pnl'] <= 0]

            win_rate = len(win_trades) / len(sell_trades)
            avg_win = win_trades['pnl'].mean() if len(win_trades) > 0 else 0
            avg_loss = loss_trades['pnl'].mean() if len(loss_trades) > 0 else 0

            total_win = win_trades['pnl'].sum() if len(win_trades) > 0 else 0
            total_loss = abs(loss_trades['pnl'].sum()) if len(loss_trades) > 0 else 1
            profit_factor = total_win / total_loss

        # 夏普比率（简化版，无风险利率设为0）
        if len(equity_df) > 1:
            returns = equity_df['equity'].pct_change().dropna()
            sharpe_ratio = returns.mean() / returns.std() * np.sqrt(252) if returns.std() > 0 else 0
        else:
            sharpe_ratio = 0

        return {
            'initial_capital': self.initial_capital,
            'final_capital': final_capital,
            'total_return': total_return,
            'max_drawdown': max_drawdown,
            'total_trades': len(sell_trades),
            'win_rate': win_rate,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': profit_factor,
            'sharpe_ratio': sharpe_ratio,
            'equity_curve': equity_df,
            'trades': trades_df
        }

    def print_results(self, results: Dict[str, Any]):
        """打印回测结果"""
        print("\n" + "="*50)
        print("Anti-量化策略回测结果")
        print("="*50)
        print(f"初始资金: {results['initial_capital']:,.2f}")
        print(f"最终资金: {results['final_capital']:,.2f}")
        print(f"总收益率: {results['total_return']:.2%}")
        print(f"最大回撤: {results['max_drawdown']:.2%}")
        print(f"\n交易统计:")
        print(f"  总交易次数: {results['total_trades']}")
        print(f"  胜率: {results['win_rate']:.2%}")
        print(f"  平均盈利: {results['avg_win']:,.2f}")
        print(f"  平均亏损: {results['avg_loss']:,.2f}")
        print(f"  盈亏比: {results['profit_factor']:.2f}")
        print(f"  夏普比率: {results['sharpe_ratio']:.2f}")
        print("="*50)


if __name__ == "__main__":
    # 测试代码
    print("Anti-量化策略回测框架已加载")
    print("使用示例:")
    print("1. 准备股票数据（OHLCV格式）")
    print("2. 创建BacktestEngine实例")
    print("3. 调用run_backtest()方法")
    print("4. 使用print_results()查看结果")
