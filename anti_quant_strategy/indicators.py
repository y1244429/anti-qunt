"""
Anti-量化交易策略核心指标计算模块
核心思想：用量化工具识别和规避量化行为，捕捉"人"的力量驱动的机会
"""

import numpy as np
import pandas as pd
from typing import Tuple, Dict, Any
import warnings
warnings.filterwarnings('ignore')


class AntiQuantIndicators:
    """Anti-量化指标计算类"""

    def __init__(self, df: pd.DataFrame):
        """
        初始化指标计算器

        Parameters:
        -----------
        df : pd.DataFrame
            包含OHLCV数据的DataFrame
            必须包含列: open, high, low, close, volume
        """
        self.df = df.copy()
        self._validate_data()

    def _validate_data(self):
        """验证数据格式"""
        required_cols = ['open', 'high', 'low', 'close', 'value']
        for col in required_cols:
            if col not in self.df.columns:
                raise ValueError(f"DataFrame必须包含 {col} 列")

        # 计算前置数据
        self.df['pre_close'] = self.df['close'].shift(1)

    # ==================== A组：排除指标 ====================

    def calculate_sawtooth_index(self, period: int = 20) -> pd.Series:
        """
        计算锯齿度指标

        逻辑：K线实体越小、影线越长，锯齿度越低，量化震荡特征越强

        Parameters:
        -----------
        period : int
            计算周期，默认20日

        Returns:
        --------
        pd.Series
            锯齿度指标值，范围[0, 1]
        """
        # 计算K线实体幅度
        self.df['body_size'] = np.abs(self.df['close'] - self.df['open']) / self.df['pre_close']

        # 计算波动幅度
        self.df['range_size'] = (self.df['high'] - self.df['low']) / self.df['pre_close']

        # 计算平均实体和平均波动
        avg_body = self.df['body_size'].rolling(window=period).mean()
        avg_range = self.df['range_size'].rolling(window=period).mean()

        # 锯齿度 = 平均实体 / 平均波动
        sawtooth_index = avg_body / (avg_range + 1e-10)

        # 返回原始df和锯齿度
        return sawtooth_index

    def calculate_noise_volatility_ratio(self, period: int = 10, threshold: float = 0.01) -> pd.Series:
        """
        计算无效波动率

        逻辑：日内反转次数多但价格方向不明确，说明是量化制造的无效波动

        Parameters:
        -----------
        period : int
            计算周期，默认10日
        threshold : float
            反转阈值，默认1%

        Returns:
        --------
        pd.Series
            无效波动率
        """
        # 计算日内反转次数（简化版：基于分时高低点）
        # 如果开盘后先涨超过threshold再跌，或先跌再涨，记为一次反转
        price_change_from_open = (self.df['high'] - self.df['open']) / self.df['open']
        price_drop_from_high = (self.df['high'] - self.df['low']) / self.df['high']

        # 简化的反转判断：振幅较大且收盘价靠近开盘价
        intraday_volatility = (self.df['high'] - self.df['low']) / self.df['open']
        close_to_open = np.abs(self.df['close'] - self.df['open']) / self.df['open']

        # 日内反转信号：振幅大但收盘接近开盘
        reversal_signal = (intraday_volatility > threshold * 2) & (close_to_open < threshold)

        # 计算总涨跌幅
        total_change = np.abs(self.df['close'] - self.df['pre_close']) / self.df['pre_close']

        # 无效波动率 = 反转信号累加 / 总涨跌幅
        reversal_count = reversal_signal.rolling(window=period).sum()
        total_change_sum = total_change.rolling(window=period).sum()

        noise_ratio = reversal_count / (total_change_sum + 1e-10)

        return noise_ratio

    # ==================== B组：趋势质量指标 ====================

    def calculate_smooth_uptrend_factor(self, period: int = 15) -> Tuple[pd.Series, pd.Series]:
        """
        计算流畅上涨因子

        逻辑：上涨有力、下跌温和，且上涨放量、下跌缩量，说明趋势质量高

        Parameters:
        -----------
        period : int
            计算周期，默认15日

        Returns:
        --------
        Tuple[pd.Series, pd.Series]
            (流畅度因子, 上涨日量能占比)
        """
        # 计算每日涨跌幅
        self.df['daily_return'] = (self.df['close'] - self.df['pre_close']) / self.df['pre_close']

        # 计算每日成交量变化
        self.df['volume_change'] = self.df['volume'] / self.df['volume'].shift(1)

        # 区分上涨日和下跌日
        up_days = self.df['daily_return'] > 0
        down_days = self.df['daily_return'] < 0

        # 计算上涨日平均涨幅
        up_return = self.df['daily_return'].where(up_days, np.nan)
        avg_up_return = up_return.rolling(window=period).mean()

        # 计算下跌日平均跌幅
        down_return = self.df['daily_return'].where(down_days, np.nan)
        avg_down_return = np.abs(down_return.rolling(window=period).mean())

        # 流畅度 = 上涨日平均涨幅 / 下跌日平均跌幅
        smooth_factor = avg_up_return / (avg_down_return + 1e-10)

        # 计算上涨日成交量占比
        up_volume = self.df['volume'].where(up_days, 0)
        total_volume = self.df['volume'].rolling(window=period).sum()
        up_volume_ratio = up_volume.rolling(window=period).sum() / total_volume

        return smooth_factor, up_volume_ratio

    def calculate_breakout_stability_index(self, breakout_period: int = 5) -> pd.Series:
        """
        计算突破稳定性指标

        逻辑：有效突破后回踩应平稳，振幅缩小，成交量萎缩

        Parameters:
        -----------
        breakout_period : int
            突破后观察期，默认5日

        Returns:
        --------
        pd.Series
            突破稳定性指标
        """
        # 计算振幅
        self.df['amplitude'] = (self.df['high'] - self.df['low']) / self.df['pre_close']

        # 计算突破信号：创近N日新高
        lookback = 20
        self.df['is_breakout'] = self.df['close'] == self.df['close'].rolling(window=lookback, min_periods=1).max()

        # 计算突破后的回踩振幅
        post_breakout_amp = self.df['amplitude'].rolling(window=breakout_period).mean()
        pre_breakout_amp = self.df['amplitude'].rolling(window=lookback).mean().shift(1)

        # 突破稳定性 = 突破前振幅 / 突破后振幅
        # 比值越高，说明突破后振幅明显缩小，稳定性好
        stability_index = pre_breakout_amp / (post_breakout_amp + 1e-10)

        return stability_index

    def calculate_all_indicators(
        self,
        sawtooth_period: int = 20,
        noise_period: int = 10,
        smooth_period: int = 15,
        breakout_period: int = 5
    ) -> pd.DataFrame:
        """
        计算所有指标

        Returns:
        --------
        pd.DataFrame
            包含所有指标的DataFrame
        """
        # A组：排除指标
        self.df['sawtooth_index'] = self.calculate_sawtooth_index(sawtooth_period)
        self.df['noise_volatility_ratio'] = self.calculate_noise_volatility_ratio(noise_period)

        # B组：趋势质量指标
        smooth_factor, up_volume_ratio = self.calculate_smooth_uptrend_factor(smooth_period)
        self.df['smooth_factor'] = smooth_factor
        self.df['up_volume_ratio'] = up_volume_ratio
        self.df['breakout_stability'] = self.calculate_breakout_stability_index(breakout_period)

        # 补充技术指标
        self.df['ma20'] = self.df['close'].rolling(window=20).mean()
        self.df['ma30'] = self.df['close'].rolling(window=30).mean()

        return self.df

    def get_indicators_summary(self) -> Dict[str, Any]:
        """
        获取指标摘要统计

        Returns:
        --------
        Dict[str, Any]
            包含各项指标当前值的字典
        """
        latest = self.df.iloc[-1]

        return {
            'sawtooth_index': latest.get('sawtooth_index', np.nan),
            'noise_volatility_ratio': latest.get('noise_volatility_ratio', np.nan),
            'smooth_factor': latest.get('smooth_factor', np.nan),
            'up_volume_ratio': latest.get('up_volume_ratio', np.nan),
            'breakout_stability': latest.get('breakout_stability', np.nan),
            'current_price': latest['close'],
            'ma20': latest.get('ma20', np.nan),
            'ma30': latest.get('ma30', np.nan),
            'is_above_ma20': latest['close'] > latest.get('ma20', 0),
            'is_above_ma30': latest['close'] > latest.get('ma30', 0),
        }


if __name__ == "__main__":
    # 测试代码
    print("Anti-量化指标计算模块已加载")
    print("该模块提供以下核心指标：")
    print("1. sawtooth_index - 锯齿度指标（排除指标）")
    print("2. noise_volatility_ratio - 无效波动率（排除指标）")
    print("3. smooth_factor - 流畅上涨因子（趋势质量）")
    print("4. up_volume_ratio - 上涨日量能占比（趋势质量）")
    print("5. breakout_stability - 突破稳定性（趋势质量）")
