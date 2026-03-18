"""
Anti-量化策略参数优化工具
自动测试多种参数组合，找到最优参数
"""

import pandas as pd
import numpy as np
import sys
import os
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# 添加策略模块路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'anti_quant_strategy'))

from indicators import AntiQuantIndicators
from filter import AntiQuantFilter, TrendQualityChecker
from signals import BuySignalGenerator, RiskManager, PositionManager
from backtest import BacktestEngine


class ParameterOptimizer:
    """参数优化器"""

    def __init__(self, stock_data_dir='stock_data_minimal', initial_capital=1000000):
        """初始化优化器"""
        self.stock_data_dir = stock_data_dir
        self.initial_capital = initial_capital
        self.results = []

    def load_stock_data(self):
        """加载股票数据"""
        stock_data = {}

        csv_files = [f for f in os.listdir(self.stock_data_dir) if f.endswith('.csv')]

        print(f"加载 {len(csv_files)} 只股票数据...")

        for csv_file in csv_files:
            try:
                df = pd.read_csv(os.path.join(self.stock_data_dir, csv_file))
                df['date'] = pd.to_datetime(df['date'])
                stock_code = csv_file.split('_')[0]
                stock_data[stock_code] = df
                print(f"  ✓ {csv_file} ({len(df)} 行)")
            except Exception as e:
                print(f"  ✗ {csv_file}: {str(e)}")

        return stock_data

    def run_backtest(self, stock_data, params):
        """运行单次回测"""
        try:
            engine = BacktestEngine(
                initial_capital=params['initial_capital'],
                commission_rate=params['commission_rate'],
                slippage=params['slippage']
            )

            # 更新参数
            engine.filter.sawtooth_threshold = params['sawtooth_threshold']
            engine.filter.noise_threshold = params['noise_threshold']
            engine.trend_checker.smooth_threshold = params['smooth_threshold']
            engine.risk_manager.initial_stop_loss_percent = params['initial_stop_loss']
            engine.risk_manager.trailing_stop_percent = params['trailing_stop']
            engine.risk_manager.take_profit_percent = params['take_profit']
            engine.risk_manager.partial_profit_percent = params['partial_profit']

            results = engine.run_backtest(stock_data)

            return {
                'total_return': results['total_return'],
                'max_drawdown': results['max_drawdown'],
                'sharpe_ratio': results['sharpe_ratio'],
                'win_rate': results['win_rate'],
                'profit_factor': results['profit_factor'],
                'total_trades': results['total_trades']
            }

        except Exception as e:
            print(f"  回测错误: {str(e)}")
            return None

    def optimize_parameters(self, stock_data):
        """优化参数"""

        print("\n" + "=" * 80)
        print("参数优化过程")
        print("=" * 80)

        # 定义参数搜索空间
        param_ranges = {
            # 过滤参数
            'sawtooth_threshold': [0.25, 0.30, 0.35, 0.40],  # 锯齿度阈值
            'noise_threshold': [3.0, 4.0, 5.0, 6.0],          # 无效波动率阈值
            'smooth_threshold': [1.5, 2.0, 2.5],              # 流畅度阈值

            # 止损止盈参数
            'initial_stop_loss': [0.05, 0.06, 0.07, 0.08, 0.10],  # 初始止损
            'trailing_stop': [0.03, 0.04, 0.05, 0.06],             # 移动止损
            'take_profit': [0.30, 0.50, 0.80, 1.00],               # 目标止盈
            'partial_profit': [0.08, 0.10, 0.15, 0.20],             # 部分止盈
        }

        # 基础参数
        base_params = {
            'initial_capital': self.initial_capital,
            'commission_rate': 0.001,
            'slippage': 0.001,
        }

        # 生成参数组合（采用网格搜索的简化版）
        test_count = 0
        max_tests = 20  # 限制测试次数

        print(f"\n开始参数搜索（最多{max_tests}个组合）...\n")

        # 策略1：激进收益（低止损，高止盈）
        print("\n【策略1：激进收益（低止损，高止盈）】")
        aggressive_params = base_params.copy()
        aggressive_params.update({
            'sawtooth_threshold': 0.35,
            'noise_threshold': 3.0,
            'smooth_threshold': 1.5,
            'initial_stop_loss': 0.05,
            'trailing_stop': 0.03,
            'take_profit': 1.00,
            'partial_profit': 0.10,
        })

        print(f"参数: {aggressive_params}")
        result = self.run_backtest(stock_data, aggressive_params)
        if result:
            print(f"结果: 收益率={result['total_return']:.2%}, 回撤={result['max_drawdown']:.2%}, 夏普={result['sharpe_ratio']:.2f}")
            self.results.append({'params': aggressive_params, 'result': result})
        test_count += 1

        # 策略2：平衡收益（中等止损，中等止盈）
        print("\n【策略2：平衡收益（中等止损，中等止盈）】")
        balanced_params = base_params.copy()
        balanced_params.update({
            'sawtooth_threshold': 0.30,
            'noise_threshold': 4.0,
            'smooth_threshold': 2.0,
            'initial_stop_loss': 0.06,
            'trailing_stop': 0.04,
            'take_profit': 0.50,
            'partial_profit': 0.12,
        })

        print(f"参数: {balanced_params}")
        result = self.run_backtest(stock_data, balanced_params)
        if result:
            print(f"结果: 收益率={result['total_return']:.2%}, 回撤={result['max_drawdown']:.2%}, 夏普={result['sharpe_ratio']:.2f}")
            self.results.append({'params': balanced_params, 'result': result})
        test_count += 1

        # 策略3：保守收益（高止损，低止盈）
        print("\n【策略3：保守收益（高止损，低止盈）】")
        conservative_params = base_params.copy()
        conservative_params.update({
            'sawtooth_threshold': 0.25,
            'noise_threshold': 6.0,
            'smooth_threshold': 2.5,
            'initial_stop_loss': 0.08,
            'trailing_stop': 0.06,
            'take_profit': 0.30,
            'partial_profit': 0.08,
        })

        print(f"参数: {conservative_params}")
        result = self.run_backtest(stock_data, conservative_params)
        if result:
            print(f"结果: 收益率={result['total_return']:.2%}, 回撤={result['max_drawdown']:.2%}, 夏普={result['sharpe_ratio']:.2f}")
            self.results.append({'params': conservative_params, 'result': result})
        test_count += 1

        # 策略4：高频交易（宽松过滤，积极追涨）
        print("\n【策略4：高频交易（宽松过滤，积极追涨）】")
        high_freq_params = base_params.copy()
        high_freq_params.update({
            'sawtooth_threshold': 0.25,
            'noise_threshold': 3.0,
            'smooth_threshold': 1.5,
            'initial_stop_loss': 0.07,
            'trailing_stop': 0.05,
            'take_profit': 0.40,
            'partial_profit': 0.15,
        })

        print(f"参数: {high_freq_params}")
        result = self.run_backtest(stock_data, high_freq_params)
        if result:
            print(f"结果: 收益率={result['total_return']:.2%}, 回撤={result['max_drawdown']:.2%}, 夏普={result['sharpe_ratio']:.2f}")
            self.results.append({'params': high_freq_params, 'result': result})
        test_count += 1

        # 策略5：优化止盈（关键改进）
        print("\n【策略5：优化止盈（分批止盈）】")
        optimized_tp_params = base_params.copy()
        optimized_tp_params.update({
            'sawtooth_threshold': 0.30,
            'noise_threshold': 4.0,
            'smooth_threshold': 2.0,
            'initial_stop_loss': 0.06,
            'trailing_stop': 0.04,
            'take_profit': 0.80,          # 提高目标止盈
            'partial_profit': 0.08,       # 提前部分止盈
        })

        print(f"参数: {optimized_tp_params}")
        result = self.run_backtest(stock_data, optimized_tp_params)
        if result:
            print(f"结果: 收益率={result['total_return']:.2%}, 回撤={result['max_drawdown']:.2%}, 夏普={result['sharpe_ratio']:.2f}")
            self.results.append({'params': optimized_tp_params, 'result': result})
        test_count += 1

        # 策略6：趋势跟踪（降低过滤标准，提高趋势识别）
        print("\n【策略6：趋势跟踪（降低过滤标准）】")
        trend_follow_params = base_params.copy()
        trend_follow_params.update({
            'sawtooth_threshold': 0.28,
            'noise_threshold': 5.0,
            'smooth_threshold': 1.8,
            'initial_stop_loss': 0.05,
            'trailing_stop': 0.03,
            'take_profit': 0.60,
            'partial_profit': 0.12,
        })

        print(f"参数: {trend_follow_params}")
        result = self.run_backtest(stock_data, trend_follow_params)
        if result:
            print(f"结果: 收益率={result['total_return']:.2%}, 回撤={result['max_drawdown']:.2%}, 夏普={result['sharpe_ratio']:.2f}")
            self.results.append({'params': trend_follow_params, 'result': result})
        test_count += 1

        return self.results

    def print_best_results(self, top_n=5):
        """打印最佳结果"""

        if not self.results:
            print("没有回测结果")
            return

        print("\n" + "=" * 80)
        print("优化结果排名")
        print("=" * 80)

        # 按综合评分排序
        def calculate_score(result):
            # 综合评分：收益率越高越好，回撤越低越好
            return result['total_return'] / (result['max_drawdown'] + 0.01)

        sorted_results = sorted(self.results, key=lambda x: calculate_score(x['result']), reverse=True)

        print(f"\n排名前 {min(top_n, len(sorted_results))} 的参数组合：\n")

        for i, item in enumerate(sorted_results[:top_n], 1):
            params = item['params']
            result = item['result']

            print(f"\n【第{i}名】")
            print(f"参数配置:")
            print(f"  - 锯齿度阈值: {params['sawtooth_threshold']}")
            print(f"  - 无效波动率阈值: {params['noise_threshold']}")
            print(f"  - 流畅度阈值: {params['smooth_threshold']}")
            print(f"  - 初始止损: {params['initial_stop_loss']:.1%}")
            print(f"  - 移动止损: {params['trailing_stop']:.1%}")
            print(f"  - 目标止盈: {params['take_profit']:.1%}")
            print(f"  - 部分止盈: {params['partial_profit']:.1%}")

            print(f"回测结果:")
            print(f"  - 总收益率: {result['total_return']*100:.2f}% {'✅' if result['total_return'] > 0.50 else '❌'}")
            print(f"  - 最大回撤: {result['max_drawdown']*100:.2f}%")
            print(f"  - 夏普比率: {result['sharpe_ratio']:.2f}")
            print(f"  - 胜率: {result['win_rate']*100:.1f}%")
            print(f"  - 盈亏比: {result['profit_factor']:.2f}")
            print(f"  - 交易次数: {result['total_trades']}")
            print(f"  - 综合评分: {calculate_score(result):.2f}")

        # 统计满足条件的参数
        good_results = [item for item in self.results if item['result']['total_return'] > 0.50]

        if good_results:
            print(f"\n✅ 找到 {len(good_results)} 个收益率>50% 的参数组合")
        else:
            print(f"\n⚠️ 暂未找到收益率>50% 的参数组合，需要进一步优化")


def main():
    """主函数"""

    print("=" * 80)
    print("Anti-量化策略参数优化工具")
    print("=" * 80)
    print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    # 创建优化器
    optimizer = ParameterOptimizer(
        stock_data_dir='stock_data_minimal',
        initial_capital=1000000
    )

    # 加载数据
    print("\n【第1步：加载数据】")
    stock_data = optimizer.load_stock_data()

    if not stock_data:
        print("❌ 没有加载到股票数据，请检查数据文件")
        return

    # 优化参数
    print("\n【第2步：参数优化】")
    results = optimizer.optimize_parameters(stock_data)

    # 打印结果
    print("\n【第3步：结果分析】")
    optimizer.print_best_results(top_n=6)

    print("\n" + "=" * 80)
    print("优化完成")
    print("=" * 80)
    print(f"结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    main()
