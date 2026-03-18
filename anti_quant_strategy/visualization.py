"""
Anti-量化交易策略可视化和报告生成模块
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from typing import Dict, Any, List
import warnings
warnings.filterwarnings('ignore')

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False


class StrategyVisualizer:
    """策略可视化器"""

    def __init__(self):
        """初始化可视化器"""
        self.fig_size = (14, 10)
        self.colors = {
            'up': '#ff5252',
            'down': '#00c853',
            'ma_short': '#2196f3',
            'ma_long': '#ff9800',
            'buy_signal': '#00e676',
            'sell_signal': '#ff1744'
        }

    def plot_equity_curve(self, backtest_results: Dict[str, Any], save_path: str = None):
        """
        绘制资金曲线

        Parameters:
        -----------
        backtest_results : Dict[str, Any]
            回测结果
        save_path : str
            保存路径，默认不保存
        """
        equity_df = backtest_results['equity_curve']

        fig, axes = plt.subplots(2, 1, figsize=self.fig_size)

        # 资金曲线
        ax1 = axes[0]
        ax1.plot(equity_df['date'], equity_df['equity'],
                linewidth=2, label='资产净值', color=self.colors['ma_short'])

        ax1.axhline(y=backtest_results['initial_capital'],
                   linestyle='--', alpha=0.5, label='初始资金')

        ax1.set_title('Anti-量化策略 - 资金曲线', fontsize=16, fontweight='bold')
        ax1.set_ylabel('资产净值', fontsize=12)
        ax1.legend(loc='upper left')
        ax1.grid(True, alpha=0.3)

        # 添加收益率标注
        final_return = backtest_results['total_return']
        ax1.text(0.02, 0.98, f'总收益率: {final_return:.2%}',
                transform=ax1.transAxes,
                verticalalignment='top',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

        # 回撤曲线
        ax2 = axes[1]
        ax2.fill_between(equity_df['date'], 0, equity_df['drawdown'] * 100,
                        color=self.colors['sell_signal'], alpha=0.3, label='回撤')

        ax2.set_title('最大回撤', fontsize=14, fontweight='bold')
        ax2.set_ylabel('回撤 (%)', fontsize=12)
        ax2.set_xlabel('日期', fontsize=12)
        ax2.legend(loc='upper left')
        ax2.grid(True, alpha=0.3)

        # 添加最大回撤标注
        max_dd = backtest_results['max_drawdown']
        ax2.text(0.02, 0.98, f'最大回撤: {max_dd:.2%}',
                transform=ax2.transAxes,
                verticalalignment='top',
                bbox=dict(boxstyle='round', facecolor='lightcoral', alpha=0.5))

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"图表已保存至: {save_path}")

        plt.show()

    def plot_trade_distribution(self, backtest_results: Dict[str, Any], save_path: str = None):
        """
        绘制交易分布图

        Parameters:
        -----------
        backtest_results : Dict[str, Any]
            回测结果
        save_path : str
            保存路径，默认不保存
        """
        trades_df = backtest_results['trades']
        sell_trades = trades_df[trades_df['action'] == 'sell']

        if len(sell_trades) == 0:
            print("没有交易记录，无法绘制交易分布图")
            return

        fig, axes = plt.subplots(2, 2, figsize=self.fig_size)

        # 1. 盈亏分布
        ax1 = axes[0, 0]
        win_trades = sell_trades[sell_trades['pnl'] > 0]
        loss_trades = sell_trades[sell_trades['pnl'] <= 0]

        ax1.hist(win_trades['pnl_percent'] * 100, bins=20, alpha=0.6,
                color=self.colors['up'], label='盈利交易')
        ax1.hist(loss_trades['pnl_percent'] * 100, bins=20, alpha=0.6,
                color=self.colors['down'], label='亏损交易')

        ax1.axvline(x=0, linestyle='--', color='gray', alpha=0.5)
        ax1.set_title('盈亏分布', fontsize=14, fontweight='bold')
        ax1.set_xlabel('收益率 (%)', fontsize=12)
        ax1.set_ylabel('交易次数', fontsize=12)
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        # 2. 累积收益
        ax2 = axes[0, 1]
        if 'pnl' in sell_trades.columns:
            cumulative_pnl = sell_trades['pnl'].cumsum()
            ax2.plot(range(len(cumulative_pnl)), cumulative_pnl,
                    linewidth=2, color=self.colors['ma_short'])
            ax2.axhline(y=0, linestyle='--', color='gray', alpha=0.5)
            ax2.set_title('累积收益', fontsize=14, fontweight='bold')
            ax2.set_xlabel('交易序号', fontsize=12)
            ax2.set_ylabel('累积收益', fontsize=12)
            ax2.grid(True, alpha=0.3)

        # 3. 胜率饼图
        ax3 = axes[1, 0]
        win_count = len(win_trades)
        loss_count = len(loss_trades)

        ax3.pie([win_count, loss_count],
               labels=[f'盈利: {win_count}', f'亏损: {loss_count}'],
               colors=[self.colors['up'], self.colors['down']],
               autopct='%1.1f%%',
               startangle=90)
        ax3.set_title(f'胜率: {backtest_results["win_rate"]:.2%}',
                     fontsize=14, fontweight='bold')

        # 4. 盈亏比
        ax4 = axes[1, 1]
        metrics = ['平均盈利', '平均亏损']
        values = [backtest_results['avg_win'], abs(backtest_results['avg_loss'])]

        bars = ax4.bar(metrics, values,
                      color=[self.colors['up'], self.colors['down']])
        ax4.set_title(f'盈亏比: {backtest_results["profit_factor"]:.2f}',
                      fontsize=14, fontweight='bold')
        ax4.set_ylabel('金额', fontsize=12)

        # 添加数值标注
        for bar, value in zip(bars, values):
            height = bar.get_height()
            ax4.text(bar.get_x() + bar.get_width()/2., height,
                    f'{value:,.0f}',
                    ha='center', va='bottom')

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"图表已保存至: {save_path}")

        plt.show()

    def plot_stock_with_signals(self, df: pd.DataFrame, buy_signals: List = None,
                               sell_signals: List = None, save_path: str = None):
        """
        绘制股票价格和买卖信号

        Parameters:
        -----------
        df : pd.DataFrame
            包含OHLCV数据的DataFrame
        buy_signals : List
            买入信号位置索引
        sell_signals : List
            卖出信号位置索引
        save_path : str
            保存路径，默认不保存
        """
        from indicators import AntiQuantIndicators

        # 计算指标
        indicator = AntiQuantIndicators(df)
        df_with_indicators = indicator.calculate_all_indicators()

        fig, axes = plt.subplots(3, 1, figsize=self.fig_size)

        # 1. 价格和均线
        ax1 = axes[0]
        ax1.plot(df_with_indicators.index, df_with_indicators['close'],
                linewidth=1.5, label='收盘价', color='black')

        ax1.plot(df_with_indicators.index, df_with_indicators['ma20'],
                linewidth=1, label='MA20', color=self.colors['ma_short'])
        ax1.plot(df_with_indicators.index, df_with_indicators['ma30'],
                linewidth=1, label='MA30', color=self.colors['ma_long'])

        # 标记买卖信号
        if buy_signals:
            ax1.scatter(df_with_indicators.index[buy_signals],
                       df_with_indicators['close'].iloc[buy_signals],
                       marker='^', s=200, c=self.colors['buy_signal'],
                       label='买入信号', zorder=5)

        if sell_signals:
            ax1.scatter(df_with_indicators.index[sell_signals],
                       df_with_indicators['close'].iloc[sell_signals],
                       marker='v', s=200, c=self.colors['sell_signal'],
                       label='卖出信号', zorder=5)

        ax1.set_title('股价走势与买卖信号', fontsize=14, fontweight='bold')
        ax1.set_ylabel('价格', fontsize=12)
        ax1.legend(loc='upper left')
        ax1.grid(True, alpha=0.3)

        # 2. 流畅度指标
        ax2 = axes[1]
        ax2.plot(df_with_indicators.index, df_with_indicators['smooth_factor'],
                linewidth=1.5, color=self.colors['ma_short'], label='流畅度')
        ax2.axhline(y=2.0, linestyle='--', color='gray',
                   alpha=0.5, label='阈值(2.0)')

        ax2.set_title('流畅度指标', fontsize=14, fontweight='bold')
        ax2.set_ylabel('流畅度', fontsize=12)
        ax2.legend(loc='upper left')
        ax2.grid(True, alpha=0.3)

        # 3. 锯齿度指标
        ax3 = axes[2]
        ax3.plot(df_with_indicators.index, df_with_indicators['sawtooth_index'],
                linewidth=1.5, color=self.colors['ma_long'], label='锯齿度')
        ax3.axhline(y=0.3, linestyle='--', color='gray',
                   alpha=0.5, label='阈值(0.3)')

        ax3.set_title('锯齿度指标', fontsize=14, fontweight='bold')
        ax3.set_ylabel('锯齿度', fontsize=12)
        ax3.set_xlabel('日期', fontsize=12)
        ax3.legend(loc='upper left')
        ax3.grid(True, alpha=0.3)

        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"图表已保存至: {save_path}")

        plt.show()


class ReportGenerator:
    """报告生成器"""

    def __init__(self):
        """初始化报告生成器"""

    def generate_backtest_report(self, backtest_results: Dict[str, Any],
                                 filter_result: Dict[str, Any] = None) -> str:
        """
        生成回测报告

        Parameters:
        -----------
        backtest_results : Dict[str, Any]
            回测结果
        filter_result : Dict[str, Any]
            过滤结果，可选

        Returns:
        --------
        str
            格式化的报告文本
        """
        report = []
        report.append("=" * 60)
        report.append("Anti-量化交易策略回测报告")
        report.append("=" * 60)
        report.append("")

        # 策略概述
        report.append("策略概述:")
        report.append("  核心理念: 用量化工具识别和规避量化行为，捕捉'人'的力量")
        report.append("  关键指标:")
        report.append("    - 锯齿度: 识别量化震荡特征")
        report.append("    - 无效波动率: 识别量化制造的无效波动")
        report.append("    - 流畅度: 识别高质量趋势")
        report.append("    - 突破稳定性: 识别有效突破")
        report.append("")

        # 选股过滤结果
        if filter_result:
            stats = filter_result['statistics']
            report.append("选股过滤结果:")
            report.append(f"  总股票数: {stats['total_count']}")
            report.append(f"  通过过滤: {stats['pass_count']} ({stats['pass_rate']:.1%})")
            report.append(f"  被过滤: {stats['fail_count']}")
            report.append("")

        # 回测性能
        report.append("回测性能:")
        report.append(f"  初始资金: {backtest_results['initial_capital']:,.2f}")
        report.append(f"  最终资金: {backtest_results['final_capital']:,.2f}")
        report.append(f"  总收益率: {backtest_results['total_return']:.2%}")
        report.append(f"  最大回撤: {backtest_results['max_drawdown']:.2%}")
        report.append(f"  夏普比率: {backtest_results['sharpe_ratio']:.2f}")
        report.append("")

        # 交易统计
        report.append("交易统计:")
        report.append(f"  总交易次数: {backtest_results['total_trades']}")
        report.append(f"  胜率: {backtest_results['win_rate']:.2%}")
        report.append(f"  平均盈利: {backtest_results['avg_win']:,.2f}")
        report.append(f"  平均亏损: {backtest_results['avg_loss']:,.2f}")
        report.append(f"  盈亏比: {backtest_results['profit_factor']:.2f}")
        report.append("")

        # 策略优势与风险
        report.append("策略优势:")
        report.append("  1. 系统性过滤量化震荡股，减少无效交易")
        report.append("  2. 聚焦高质量趋势，提高胜率")
        report.append("  3. 动态止损止盈，保护利润")
        report.append("  4. 不追涨杀跌，等待确定性机会")
        report.append("")

        report.append("策略风险:")
        report.append("  1. 可能错过部分急涨急跌的机会")
        report.append("  2. 震荡市中交易频率低")
        report.append("  3. 参数需要根据市场环境调整")
        report.append("  4. 无法完全规避系统性风险")
        report.append("")

        report.append("优化建议:")
        report.append("  1. 根据不同板块调整参数阈值")
        report.append("  2. 增加市场情绪指标作为辅助")
        report.append("  3. 结合基本面分析提高选股质量")
        report.append("  4. 在不同市场周期进行参数优化")
        report.append("")

        report.append("=" * 60)
        report.append(f"报告生成时间: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("=" * 60)

        return "\n".join(report)

    def save_report(self, report: str, file_path: str):
        """
        保存报告到文件

        Parameters:
        -----------
        report : str
            报告内容
        file_path : str
            文件路径
        """
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"报告已保存至: {file_path}")


if __name__ == "__main__":
    # 测试代码
    print("Anti-量化可视化和报告生成模块已加载")
    print("功能：")
    print("1. StrategyVisualizer - 策略可视化")
    print("2. ReportGenerator - 报告生成")
