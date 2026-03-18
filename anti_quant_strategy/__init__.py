"""
Anti-量化交易策略系统
用量化工具识别和规避量化行为，捕捉"人"的力量驱动的机会
"""

from indicators import AntiQuantIndicators
from filter import AntiQuantFilter, TrendQualityChecker
from signals import BuySignalGenerator, RiskManager, PositionManager
from backtest import BacktestEngine
from visualization import StrategyVisualizer, ReportGenerator

__version__ = '1.0.0'
__author__ = 'Anti-Quant Team'

__all__ = [
    'AntiQuantIndicators',
    'AntiQuantFilter',
    'TrendQualityChecker',
    'BuySignalGenerator',
    'RiskManager',
    'PositionManager',
    'BacktestEngine',
    'StrategyVisualizer',
    'ReportGenerator'
]


class AntiQuantStrategy:
    """Anti-量化交易策略主类"""

    def __init__(self, initial_capital: float = 100000):
        """
        初始化策略

        Parameters:
        -----------
        initial_capital : float
            初始资金
        """
        self.initial_capital = initial_capital

        # 初始化各组件
        self.indicator = AntiQuantIndicators
        self.filter = AntiQuantFilter()
        self.trend_checker = TrendQualityChecker()
        self.buy_signal_gen = BuySignalGenerator()
        self.risk_manager = RiskManager()
        self.position_manager = PositionManager(self.risk_manager)
        self.backtest_engine = BacktestEngine(initial_capital)
        self.visualizer = StrategyVisualizer()
        self.report_generator = ReportGenerator()

    def run(self, stock_data, start_date=None, end_date=None):
        """
        运行策略

        Parameters:
        -----------
        stock_data : Dict[str, pd.DataFrame]
            股票数据
        start_date : str
            开始日期
        end_date : str
            结束日期

        Returns:
        --------
        Dict[str, Any]
            策略执行结果
        """
        # 运行回测
        results = self.backtest_engine.run_backtest(stock_data, start_date, end_date)

        return results

    def analyze_stock(self, df):
        """
        分析单只股票

        Parameters:
        -----------
        df : pd.DataFrame
            股票数据

        Returns:
        --------
        Dict[str, Any]
            分析结果
        """
        # 计算指标
        indicator = self.indicator(df)
        df_with_indicators = indicator.calculate_all_indicators()

        # 过滤检查
        filter_result = self.filter.filter_single_stock(df)

        # 趋势质量检查
        trend_result = self.trend_checker.check_trend_quality(df)

        # 买入信号检查
        buy_result = self.buy_signal_gen.check_buy_conditions(df)

        return {
            'indicators': indicator.get_indicators_summary(),
            'filter_result': filter_result,
            'trend_result': trend_result,
            'buy_signal': buy_result
        }

    def generate_report(self, backtest_results, filter_result=None):
        """
        生成策略报告

        Parameters:
        -----------
        backtest_results : Dict[str, Any]
            回测结果
        filter_result : Dict[str, Any]
            过滤结果，可选

        Returns:
        --------
        str
            报告文本
        """
        return self.report_generator.generate_backtest_report(
            backtest_results, filter_result
        )

    def visualize(self, backtest_results, save_path=None):
        """
        可视化回测结果

        Parameters:
        -----------
        backtest_results : Dict[str, Any]
            回测结果
        save_path : str
            保存路径，可选
        """
        self.visualizer.plot_equity_curve(backtest_results, save_path)
        self.visualizer.plot_trade_distribution(backtest_results, save_path)
