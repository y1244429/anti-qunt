"""
Anti-量化交易策略完整使用示例
展示如何使用该策略系统进行选股、信号生成、回测和可视化
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
import os
import warnings
warnings.filterwarnings('ignore')

# 添加当前目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from __init__ import AntiQuantStrategy
from indicators import AntiQuantIndicators
from filter import AntiQuantFilter, TrendQualityChecker
from signals import BuySignalGenerator, RiskManager
from backtest import BacktestEngine
from visualization import StrategyVisualizer, ReportGenerator


def generate_sample_stock_data(stock_code: str, days: int = 500,
                              trend_type: str = 'trend') -> pd.DataFrame:
    """
    生成模拟股票数据（用于演示）

    Parameters:
    -----------
    stock_code : str
        股票代码
    days : int
        交易日数量
    trend_type : str
        趋势类型: 'trend' (趋势), 'choppy' (震荡), 'mixed' (混合)

    Returns:
    --------
    pd.DataFrame
        模拟的OHLCV数据
    """
    # 使用字符串hash作为种子，确保结果可重现
    seed_value = abs(hash(stock_code)) % (2**32)
    np.random.seed(seed_value)

    dates = pd.date_range(end=datetime.now(), periods=days, freq='D')

    # 基础价格
    base_price = 10 + np.random.random() * 90

    if trend_type == 'trend':
        # 趋势型：流畅上涨
        trend_drift = 0.002
        volatility = 0.02
    elif trend_type == 'choppy':
        # 震荡型：高锯齿度
        trend_drift = 0.0
        volatility = 0.04
    else:  # mixed
        # 混合型：前期震荡，后期趋势
        volatility = 0.03
        if days > 200:
            trend_drift = 0.001
        else:
            trend_drift = 0.0

    # 生成价格序列
    returns = np.random.normal(trend_drift, volatility, days)

    # 添加一些"假突破"和"假跌破"
    for i in range(10, days):
        if np.random.random() < 0.05:  # 5%概率出现假信号
            returns[i] += np.random.choice([-0.03, 0.03])

    prices = base_price * np.cumprod(1 + returns)

    # 生成OHLC
    df = pd.DataFrame(index=dates)

    df['close'] = prices
    df['open'] = df['close'].shift(1) * (1 + np.random.normal(0, 0.01, days))
    df['high'] = df[['open', 'close']].max(axis=1) * (1 + np.random.uniform(0, 0.02, days))
    df['low'] = df[['open', 'close']].min(axis=1) * (1 - np.random.uniform(0, 0.02, days))

    # 生成成交量
    base_volume = 1000000 + np.random.randint(0, 500000)
    volume_changes = np.random.normal(0, 0.2, days)
    df['volume'] = base_volume * np.cumprod(1 + volume_changes)
    df['value'] = df['close'] * df['volume']

    # 处理缺失值
    df = df.fillna(method='ffill').fillna(method='bfill')

    # 确保OHLC关系正确
    df['high'] = df[['open', 'close', 'high']].max(axis=1)
    df['low'] = df[['open', 'close', 'low']].min(axis=1)

    return df


def demo_indicators():
    """演示指标计算"""
    print("\n" + "="*60)
    print("演示1: 核心指标计算")
    print("="*60)

    # 生成不同类型的股票数据
    trend_stock = generate_sample_stock_data('TREND001', days=200, trend_type='trend')
    choppy_stock = generate_sample_stock_data('CHOPPY001', days=200, trend_type='choppy')

    # 计算指标
    indicator_trend = AntiQuantIndicators(trend_stock)
    df_trend = indicator_trend.calculate_all_indicators()

    indicator_choppy = AntiQuantIndicators(choppy_stock)
    df_choppy = indicator_choppy.calculate_all_indicators()

    # 对比指标
    print("\n趋势股 vs 震荡股 指标对比:")
    print(f"{'指标':<25} {'趋势股':<15} {'震荡股':<15} {'说明'}")
    print("-" * 70)

    latest_trend = df_trend.iloc[-1]
    latest_choppy = df_choppy.iloc[-1]

    print(f"{'锯齿度':<25} {latest_trend['sawtooth_index']:<15.4f} {latest_choppy['sawtooth_index']:<15.4f} 高=趋势好，低=震荡多")
    print(f"{'无效波动率':<25} {latest_trend['noise_volatility_ratio']:<15.4f} {latest_choppy['noise_volatility_ratio']:<15.4f} 低=有效波动")
    print(f"{'流畅度':<25} {latest_trend['smooth_factor']:<15.4f} {latest_choppy['smooth_factor']:<15.4f} 高=上涨有力")
    print(f"{'上涨量能占比':<25} {latest_trend['up_volume_ratio']:<15.4f} {latest_choppy['up_volume_ratio']:<15.4f} 高=放量上涨")
    print(f"{'突破稳定性':<25} {latest_trend['breakout_stability']:<15.4f} {latest_choppy['breakout_stability']:<15.4f} 高=突破后稳定")


def demo_filter():
    """演示选股过滤"""
    print("\n" + "="*60)
    print("演示2: 选股过滤")
    print("="*60)

    # 生成模拟股票池
    stock_pool = {}

    # 50%趋势股，50%震荡股
    for i in range(10):
        if i < 5:
            trend_type = 'trend'
        else:
            trend_type = 'choppy'
        stock_pool[f'STOCK{i:03d}'] = generate_sample_stock_data(
            f'STOCK{i:03d}', days=200, trend_type=trend_type
        )

    # 执行过滤
    filter_engine = AntiQuantFilter()
    filter_result = filter_engine.filter_stock_pool(stock_pool)

    # 打印过滤结果
    print(filter_engine.get_filter_summary(filter_result))

    # 打印通过过滤的股票
    print("\n通过过滤的股票:")
    for code in filter_result['pass_stocks']:
        indicators = filter_result['results'][code]['indicators']
        print(f"  {code}: 锯齿度={indicators['sawtooth_index']:.3f}, "
              f"无效波动率={indicators.get('noise_volatility_ratio', 0):.2f}")


def demo_signals():
    """演示买卖信号"""
    print("\n" + "="*60)
    print("演示3: 买卖信号生成")
    print("="*60)

    # 生成一个典型趋势股的数据
    df = generate_sample_stock_data('TREND001', days=200, trend_type='trend')

    # 生成买入信号
    buy_signal_gen = BuySignalGenerator()
    buy_signal = buy_signal_gen.check_buy_conditions(df)

    print("\n买入信号检查结果:")
    print(f"  信号: {'BUY' if buy_signal['signal'] else 'NO SIGNAL'}")
    print(f"  通过条件数: {buy_signal['passed_conditions']}/{buy_signal['total_conditions']}")
    print("\n各条件满足情况:")
    for condition, passed in buy_signal['conditions'].items():
        status = "✓" if passed else "✗"
        print(f"  {status} {condition}")

    # 风险管理演示
    print("\n风险参数:")
    risk_manager = RiskManager()
    stop_loss = risk_manager.get_stop_loss_price(df, df.iloc[-1]['close'])
    print(f"  当前价格: {df.iloc[-1]['close']:.2f}")
    print(f"  止损价格: {stop_loss:.2f}")


def demo_backtest():
    """演示回测"""
    print("\n" + "="*60)
    print("演示4: 策略回测")
    print("="*60)

    # 生成股票池
    stock_pool = {}
    for i in range(20):
        trend_type = 'trend' if i < 12 else 'choppy'
        stock_pool[f'STOCK{i:03d}'] = generate_sample_stock_data(
            f'STOCK{i:03d}', days=500, trend_type=trend_type
        )

    # 运行回测
    backtest_engine = BacktestEngine(initial_capital=100000)
    results = backtest_engine.run_backtest(stock_pool)

    # 打印结果
    backtest_engine.print_results(results)


def demo_analysis():
    """演示单股分析"""
    print("\n" + "="*60)
    print("演示5: 单股综合分析")
    print("="*60)

    # 创建策略实例
    strategy = AntiQuantStrategy()

    # 生成一只股票的数据
    df = generate_sample_stock_data('ANALYSIS001', days=200, trend_type='trend')

    # 综合分析
    analysis = strategy.analyze_stock(df)

    print("\n【指标摘要】")
    indicators = analysis['indicators']
    print(f"  当前价格: {indicators['current_price']:.2f}")
    print(f"  锯齿度: {indicators['sawtooth_index']:.4f}")
    print(f"  流畅度: {indicators['smooth_factor']:.4f}")
    print(f"  突破稳定性: {indicators['breakout_stability']:.4f}")

    print("\n【选股过滤】")
    filter_res = analysis['filter_result']
    print(f"  是否通过过滤: {'是' if filter_res['pass'] else '否'}")
    if not filter_res['pass']:
        print(f"  未通过原因: {', '.join(filter_res['reasons'])}")

    print("\n【趋势质量】")
    trend_res = analysis['trend_result']
    print(f"  高质量趋势: {'是' if trend_res['is_high_quality'] else '否'}")
    print(f"  质量得分: {trend_res['score']:.2f}/1.00")

    print("\n【买入信号】")
    buy_res = analysis['buy_signal']
    print(f"  买入信号: {'买入' if buy_res['signal'] else '观望'}")
    print(f"  满足条件: {buy_res['passed_conditions']}/{buy_res['total_conditions']}")


def main():
    """主函数"""
    print("\n" + "="*70)
    print(" "*20 + "Anti-量化交易策略系统")
    print("="*70)
    print("\n系统简介:")
    print("  核心理念: 用量化工具识别和规避量化行为，捕捉'人'的力量")
    print("  主要功能: 选股过滤、趋势确认、信号生成、风险控制、回测评估")
    print("\n系统特色:")
    print("  ✓ 系统性过滤量化震荡股")
    print("  ✓ 聚焦高质量趋势")
    print("  ✓ 动态止损止盈")
    print("  ✓ 完整回测框架")

    # 运行各个演示
    try:
        demo_indicators()
        demo_filter()
        demo_signals()
        demo_backtest()
        demo_analysis()

        print("\n" + "="*70)
        print("所有演示已完成！")
        print("="*70)

    except Exception as e:
        print(f"\n错误: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
