"""
Anti-量化交易策略买卖信号生成模块
实现买入信号、止损止盈和风控规则
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, Tuple, Optional
from indicators import AntiQuantIndicators


class BuySignalGenerator:
    """买入信号生成器"""

    def __init__(self,
                 ma_short: int = 20,
                 ma_long: int = 30,
                 small_body_threshold: float = 0.01,
                 volume_shrink_threshold: float = 0.7):
        """
        初始化买入信号参数

        Parameters:
        -----------
        ma_short : int
            短期均线，默认20日
        ma_long : int
            长期均线，默认30日
        small_body_threshold : float
            小实体K线阈值，默认1%
        volume_shrink_threshold : float
            缩量阈值，默认70%
        """
        self.ma_short = ma_short
        self.ma_long = ma_long
        self.small_body_threshold = small_body_threshold
        self.volume_shrink_threshold = volume_shrink_threshold

    def check_buy_conditions(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        检查买入条件

        买入条件组合：
        1. 通过A组过滤（非量化震荡）
        2. 通过B组趋势质量检查（高质量趋势）
        3. 突破后首次出现缩量小实体回踩关键支撑位

        Parameters:
        -----------
        df : pd.DataFrame
            股票OHLCV数据

        Returns:
        --------
        Dict[str, Any]
            包含买入信号和详细条件的字典
        """
        try:
            indicator = AntiQuantIndicators(df)
            df_with_indicators = indicator.calculate_all_indicators()

            if len(df_with_indicators) < 30:
                return {
                    'signal': False,
                    'reason': '数据不足',
                    'conditions': {}
                }

            latest = df_with_indicators.iloc[-1]
            prev = df_with_indicators.iloc[-2]

            # 条件1: 非量化震荡（锯齿度 > 0.3 且 无效波动率 < 5）
            condition_anti_quant = (
                latest.get('sawtooth_index', 0) > 0.3 and
                latest.get('noise_volatility_ratio', 999) < 5
            )

            # 条件2: 趋势质量（流畅度 > 2）
            condition_trend_quality = latest.get('smooth_factor', 0) > 2.0

            # 条件3: 突破后首次回踩
            # 检查是否有近期突破
            recent_breakout = (df_with_indicators['close'][-5:] >= df_with_indicators['close'][-5:].max()).any()

            # 条件4: 缩量小实体回踩
            body_size = np.abs(latest['close'] - latest['open']) / latest['pre_close']
            volume_ratio = latest['volume'] / df_with_indicators['volume'][-10:].mean()
            is_small_body = body_size < self.small_body_threshold
            is_volume_shrink = volume_ratio < self.volume_shrink_threshold

            # 条件5: 回踩关键支撑位（20日均线或突破位）
            ma20 = latest.get(f'ma{self.ma_short}', 0)
            is_near_ma20 = (latest['close'] - ma20) / ma20 < 0.02  # 距离均线2%以内

            condition_pullback = is_small_body and is_volume_shrink and is_near_ma20

            # 综合判断
            all_conditions = {
                'anti_quant_filter': condition_anti_quant,
                'trend_quality': condition_trend_quality,
                'recent_breakout': recent_breakout,
                'small_body': is_small_body,
                'volume_shrink': is_volume_shrink,
                'near_support': is_near_ma20,
            }

            passed_conditions = sum(all_conditions.values())

            # 至少满足5个条件才发出买入信号
            signal = passed_conditions >= 5

            return {
                'signal': signal,
                'passed_conditions': passed_conditions,
                'total_conditions': len(all_conditions),
                'conditions': all_conditions,
                'current_price': latest['close'],
                'ma20': ma20,
                'sawtooth_index': latest.get('sawtooth_index', np.nan),
                'smooth_factor': latest.get('smooth_factor', np.nan),
                'body_size': body_size,
                'volume_ratio': volume_ratio
            }

        except Exception as e:
            return {
                'signal': False,
                'reason': f'计算错误: {str(e)}',
                'conditions': {}
            }


class RiskManager:
    """风控管理器 - 止损止盈"""

    def __init__(self,
                 initial_stop_loss_percent: float = 0.08,
                 trailing_stop_percent: float = 0.05,
                 take_profit_percent: float = 0.50,
                 partial_profit_percent: float = 0.10,
                 partial_exit_ratio: float = 0.33):
        """
        初始化风控参数

        Parameters:
        -----------
        initial_stop_loss_percent : float
            初始止损百分比，默认8%
        trailing_stop_percent : float
            移动止损百分比，默认5%
        take_profit_percent : float
            目标止盈百分比，默认50%
        partial_profit_percent : float
            部分止盈触发百分比，默认10%
        partial_exit_ratio : float
            部分止盈仓位比例，默认1/3
        """
        self.initial_stop_loss_percent = initial_stop_loss_percent
        self.trailing_stop_percent = trailing_stop_percent
        self.take_profit_percent = take_profit_percent
        self.partial_profit_percent = partial_profit_percent
        self.partial_exit_ratio = partial_exit_ratio

    def calculate_swing_low(self, df: pd.DataFrame, window: int = 5) -> float:
        """
        计算波段低点

        Parameters:
        -----------
        df : pd.DataFrame
            股票数据
        window : int
            窗口大小，默认5日

        Returns:
        --------
        float
            波段低点价格
        """
        if len(df) < window * 2:
            return df['low'].min()

        # 寻找最近的波段低点
        recent_lows = df['low'][-20:].rolling(window=window).min()
        return recent_lows.min()

    def get_stop_loss_price(self, df: pd.DataFrame, entry_price: float, use_swing_low: bool = True) -> float:
        """
        获取止损价格

        Parameters:
        -----------
        df : pd.DataFrame
            股票数据
        entry_price : float
            入场价格
        use_swing_low : bool
            是否使用波段低点，默认True

        Returns:
        --------
        float
            止损价格
        """
        if use_swing_low:
            swing_low = self.calculate_swing_low(df)
            return swing_low
        else:
            return entry_price * (1 - self.initial_stop_loss_percent)

    def check_stop_loss(self, df: pd.DataFrame, entry_price: float, current_price: float,
                        stop_loss_price: float) -> Dict[str, Any]:
        """
        检查是否触发止损

        Parameters:
        -----------
        df : pd.DataFrame
            股票数据
        entry_price : float
            入场价格
        current_price : float
            当前价格
        stop_loss_price : float
            止损价格

        Returns:
        --------
        Dict[str, Any]
            包含止损判断的字典
        """
        # 检查收盘价是否跌破止损位
        is_stop_triggered = current_price < stop_loss_price

        # 计算当前盈亏
        pnl_percent = (current_price - entry_price) / entry_price

        return {
            'triggered': is_stop_triggered,
            'stop_loss_price': stop_loss_price,
            'pnl_percent': pnl_percent,
            'action': 'stop_loss' if is_stop_triggered else 'hold'
        }

    def check_take_profit(self, df: pd.DataFrame, entry_price: float, current_price: float,
                         highest_price: float) -> Dict[str, Any]:
        """
        检查止盈条件

        Parameters:
        -----------
        df : pd.DataFrame
            股票数据
        entry_price : float
            入场价格
        current_price : float
            当前价格
        highest_price : float
            入场后最高价

        Returns:
        --------
        Dict[str, Any]
            包含止盈判断的字典
        """
        pnl_percent = (current_price - entry_price) / entry_price
        max_pnl_percent = (highest_price - entry_price) / entry_price

        action = 'hold'
        exit_ratio = 0

        # 部分止盈：达到partial_profit_percent时卖出1/3仓位
        if max_pnl_percent >= self.partial_profit_percent and not hasattr(self, 'partial_exit_done'):
            action = 'partial_exit'
            exit_ratio = self.partial_exit_ratio
            self.partial_exit_done = True

        # 全部止盈：趋势衰竭信号
        indicator = AntiQuantIndicators(df)
        df_with_indicators = indicator.calculate_all_indicators()

        latest = df_with_indicators.iloc[-1]

        # 趋势衰竭判断：
        # 1. 流畅度持续恶化
        smooth_factor = latest.get('smooth_factor', 0)
        trend_deterioration = smooth_factor < 1.0

        # 2. 破位中长期均线
        ma30 = latest.get('ma30', 0)
        price_below_ma = current_price < ma30

        # 3. 高锯齿度回归
        sawtooth_index = latest.get('sawtooth_index', 1)
        high_sawtooth = sawtooth_index < 0.3

        trend_ending = trend_deterioration or price_below_ma or high_sawtooth

        if trend_ending:
            action = 'full_exit'
            exit_ratio = 1.0

        return {
            'action': action,
            'exit_ratio': exit_ratio,
            'pnl_percent': pnl_percent,
            'max_pnl_percent': max_pnl_percent,
            'trend_deterioration': trend_deterioration,
            'price_below_ma': price_below_ma,
            'high_sawtooth': high_sawtooth
        }

    def update_trailing_stop(self, df: pd.DataFrame, entry_price: float,
                            current_price: float, current_stop_price: float) -> float:
        """
        更新移动止损价格

        Parameters:
        -----------
        df : pd.DataFrame
            股票数据
        entry_price : float
            入场价格
        current_price : float
            当前价格
        current_stop_price : float
            当前止损价格

        Returns:
        --------
        float
            新的止损价格
        """
        pnl_percent = (current_price - entry_price) / entry_price

        # 只有盈利时才使用移动止损
        if pnl_percent > 0:
            # 计算新的移动止损位
            new_stop = current_price * (1 - self.trailing_stop_percent)

            # 只向上移动止损，不向下移动
            return max(current_stop_price, new_stop)

        return current_stop_price


class PositionManager:
    """持仓管理器"""

    def __init__(self, risk_manager: RiskManager):
        """
        初始化持仓管理器

        Parameters:
        -----------
        risk_manager : RiskManager
            风控管理器实例
        """
        self.risk_manager = risk_manager
        self.positions = {}  # 股票代码 -> 持仓信息

    def open_position(self, stock_code: str, df: pd.DataFrame, entry_price: float,
                     position_size: float = 1.0) -> Dict[str, Any]:
        """
        开仓

        Parameters:
        -----------
        stock_code : str
            股票代码
        df : pd.DataFrame
            股票数据
        entry_price : float
            入场价格
        position_size : float
            仓位大小，默认1.0

        Returns:
        --------
        Dict[str, Any]
            开仓信息
        """
        # 计算止损价格
        stop_loss_price = self.risk_manager.get_stop_loss_price(df, entry_price)

        position_info = {
            'stock_code': stock_code,
            'entry_price': entry_price,
            'position_size': position_size,
            'stop_loss_price': stop_loss_price,
            'highest_price': entry_price,
            'entry_date': df.index[-1],
            'partial_exit_done': False,
            'status': 'open'
        }

        self.positions[stock_code] = position_info

        return position_info

    def update_position(self, stock_code: str, df: pd.DataFrame, current_price: float) -> Dict[str, Any]:
        """
        更新持仓状态

        Parameters:
        -----------
        stock_code : str
            股票代码
        df : pd.DataFrame
            股票数据
        current_price : float
            当前价格

        Returns:
        --------
        Dict[str, Any]
            更新后的持仓信息
        """
        if stock_code not in self.positions:
            return {'error': 'Position not found'}

        pos = self.positions[stock_code]
        entry_price = pos['entry_price']

        # 更新最高价
        pos['highest_price'] = max(pos['highest_price'], current_price)

        # 检查止损
        stop_loss_result = self.risk_manager.check_stop_loss(
            df, entry_price, current_price, pos['stop_loss_price']
        )

        # 检查止盈
        take_profit_result = self.risk_manager.check_take_profit(
            df, entry_price, current_price, pos['highest_price']
        )

        # 更新移动止损
        if stop_loss_result['action'] == 'hold':
            new_stop = self.risk_manager.update_trailing_stop(
                df, entry_price, current_price, pos['stop_loss_price']
            )
            pos['stop_loss_price'] = new_stop

        # 判断是否需要平仓
        exit_action = None
        exit_ratio = 0

        if stop_loss_result['triggered']:
            exit_action = 'stop_loss'
            exit_ratio = 1.0
            pos['status'] = 'closed'
        elif take_profit_result['action'] == 'full_exit':
            exit_action = 'take_profit'
            exit_ratio = 1.0
            pos['status'] = 'closed'
        elif take_profit_result['action'] == 'partial_exit' and not pos['partial_exit_done']:
            exit_action = 'partial_take_profit'
            exit_ratio = self.risk_manager.partial_exit_ratio
            pos['partial_exit_done'] = True

        return {
            'position': pos,
            'stop_loss_result': stop_loss_result,
            'take_profit_result': take_profit_result,
            'exit_action': exit_action,
            'exit_ratio': exit_ratio,
            'pnl_percent': stop_loss_result['pnl_percent']
        }


if __name__ == "__main__":
    # 测试代码
    print("Anti-量化买卖信号生成模块已加载")
    print("功能：")
    print("1. BuySignalGenerator - 买入信号生成")
    print("2. RiskManager - 风控管理（止损止盈）")
    print("3. PositionManager - 持仓管理")
