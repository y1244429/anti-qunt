"""
Anti-量化交易策略选股过滤模块
基于排除指标筛选出"相对干净"的股票池
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Any
from indicators import AntiQuantIndicators


class AntiQuantFilter:
    """Anti-量化选股过滤类"""

    def __init__(self,
                 sawtooth_exclude_percent: float = 0.3,
                 noise_exclude_percent: float = 0.2,
                 sawtooth_threshold: float = 0.3,
                 noise_threshold: float = 5.0):
        """
        初始化过滤参数

        Parameters:
        -----------
        sawtooth_exclude_percent : float
            排除锯齿度最高的股票比例，默认30%
        noise_exclude_percent : float
            排除无效波动率最高的股票比例，默认20%
        sawtooth_threshold : float
            锯齿度绝对值阈值，默认0.3（低于此值说明量化特征强）
        noise_threshold : float
            无效波动率绝对值阈值，默认5.0
        """
        self.sawtooth_exclude_percent = sawtooth_exclude_percent
        self.noise_exclude_percent = noise_exclude_percent
        self.sawtooth_threshold = sawtooth_threshold
        self.noise_threshold = noise_threshold

    def filter_single_stock(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        对单只股票进行过滤判断

        Parameters:
        -----------
        df : pd.DataFrame
            股票OHLCV数据

        Returns:
        --------
        Dict[str, Any]
            包含过滤结果和各项指标值的字典
        """
        try:
            # 计算指标
            indicator = AntiQuantIndicators(df)
            df_with_indicators = indicator.calculate_all_indicators()

            latest = df_with_indicators.iloc[-1]

            # 获取关键指标
            sawtooth = latest.get('sawtooth_index', np.nan)
            noise = latest.get('noise_volatility_ratio', np.nan)

            # 过滤判断
            is_pass = True
            reasons = []

            # 检查锯齿度
            if pd.isna(sawtooth):
                is_pass = False
                reasons.append("数据不足")
            elif sawtooth < self.sawtooth_threshold:
                is_pass = False
                reasons.append(f"锯齿度过低({sawtooth:.3f} < {self.sawtooth_threshold})")

            # 检查无效波动率
            if pd.isna(noise):
                is_pass = False
                reasons.append("波动率数据不足")
            elif noise > self.noise_threshold:
                is_pass = False
                reasons.append(f"无效波动率过高({noise:.2f} > {self.noise_threshold})")

            return {
                'pass': is_pass,
                'reasons': reasons,
                'sawtooth_index': sawtooth,
                'noise_volatility_ratio': noise,
                'indicators': indicator.get_indicators_summary()
            }

        except Exception as e:
            return {
                'pass': False,
                'reasons': [f"计算错误: {str(e)}"],
                'sawtooth_index': np.nan,
                'noise_volatility_ratio': np.nan,
                'indicators': {}
            }

    def filter_stock_pool(self, stock_data: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        """
        批量过滤股票池

        Parameters:
        -----------
        stock_data : Dict[str, pd.DataFrame]
            股票代码到OHLCV数据的映射

        Returns:
        --------
        Dict[str, Any]
            包含过滤结果、统计信息和合格股票池的字典
        """
        results = {}
        pass_stocks = []
        fail_stocks = []

        for stock_code, df in stock_data.items():
            result = self.filter_single_stock(df)
            results[stock_code] = result

            if result['pass']:
                pass_stocks.append(stock_code)
            else:
                fail_stocks.append(stock_code)

        # 统计信息
        stats = {
            'total_count': len(stock_data),
            'pass_count': len(pass_stocks),
            'pass_rate': len(pass_stocks) / len(stock_data) if stock_data else 0,
            'fail_count': len(fail_stocks),
            'fail_reasons': self._aggregate_fail_reasons(results, fail_stocks)
        }

        return {
            'results': results,
            'pass_stocks': pass_stocks,
            'fail_stocks': fail_stocks,
            'statistics': stats,
            'clean_pool': {code: stock_data[code] for code in pass_stocks}
        }

    def _aggregate_fail_reasons(self, results: Dict, fail_stocks: List[str]) -> Dict[str, int]:
        """
        统计失败原因

        Returns:
        --------
        Dict[str, int]
            原因到出现次数的映射
        """
        reason_count = {}
        for stock in fail_stocks:
            for reason in results[stock]['reasons']:
                reason_count[reason] = reason_count.get(reason, 0) + 1
        return reason_count

    def get_filter_summary(self, filter_result: Dict[str, Any]) -> str:
        """
        生成过滤结果摘要

        Parameters:
        -----------
        filter_result : Dict[str, Any]
            filter_stock_pool的返回结果

        Returns:
        --------
        str
            格式化的摘要文本
        """
        stats = filter_result['statistics']

        summary = f"""
======== Anti-量化选股过滤结果 ========
总股票数: {stats['total_count']}
通过过滤: {stats['pass_count']} ({stats['pass_rate']:.1%})
被过滤: {stats['fail_count']}

主要被过滤原因:
"""
        for reason, count in stats['fail_reasons'].items():
            summary += f"  - {reason}: {count} 只股票\n"

        summary += f"\n合格股票池数量: {len(filter_result['pass_stocks'])}\n"

        return summary


class TrendQualityChecker:
    """趋势质量检查器 - B组指标"""

    def __init__(self,
                 smooth_threshold: float = 2.0,
                 up_volume_ratio_threshold: float = 0.6,
                 stability_threshold: float = 1.5):
        """
        初始化趋势质量参数

        Parameters:
        -----------
        smooth_threshold : float
            流畅度阈值，默认2.0
        up_volume_ratio_threshold : float
            上涨日量能占比阈值，默认60%
        stability_threshold : float
            突破稳定性阈值，默认1.5
        """
        self.smooth_threshold = smooth_threshold
        self.up_volume_ratio_threshold = up_volume_ratio_threshold
        self.stability_threshold = stability_threshold

    def check_trend_quality(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        检查股票趋势质量

        Parameters:
        -----------
        df : pd.DataFrame
            股票OHLCV数据

        Returns:
        --------
        Dict[str, Any]
            包含趋势质量判断的字典
        """
        try:
            indicator = AntiQuantIndicators(df)
            df_with_indicators = indicator.calculate_all_indicators()

            latest = df_with_indicators.iloc[-1]

            # 获取趋势质量指标
            smooth = latest.get('smooth_factor', np.nan)
            up_vol_ratio = latest.get('up_volume_ratio', np.nan)
            stability = latest.get('breakout_stability', np.nan)

            # 检查条件
            conditions = {
                'smooth_quality': not pd.isna(smooth) and smooth >= self.smooth_threshold,
                'volume_quality': not pd.isna(up_vol_ratio) and up_vol_ratio >= self.up_volume_ratio_threshold,
                'stability_quality': not pd.isna(stability) and stability >= self.stability_threshold,
            }

            # 综合判断：满足任意两个条件即为高质量趋势
            passed_conditions = sum(conditions.values())
            is_high_quality = passed_conditions >= 2

            return {
                'is_high_quality': is_high_quality,
                'passed_conditions': passed_conditions,
                'conditions': conditions,
                'metrics': {
                    'smooth_factor': smooth,
                    'up_volume_ratio': up_vol_ratio,
                    'breakout_stability': stability
                },
                'score': passed_conditions / 3.0  # 0-1的质量分数
            }

        except Exception as e:
            return {
                'is_high_quality': False,
                'passed_conditions': 0,
                'conditions': {},
                'metrics': {},
                'score': 0.0,
                'error': str(e)
            }


if __name__ == "__main__":
    # 测试代码
    print("Anti-量化选股过滤模块已加载")
    print("功能：")
    print("1. 基于锯齿度和无效波动率过滤量化震荡股")
    print("2. 基于流畅度、量能、突破性筛选高质量趋势股")
