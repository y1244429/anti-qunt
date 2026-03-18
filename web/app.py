"""
Anti-量化交易策略系统 - Flask后端API
提供Web服务的后端支持
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import pandas as pd
import numpy as np
import sys
import os

# 添加策略模块路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'anti_quant_strategy'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from anti_quant_strategy import AntiQuantStrategy
from anti_quant_strategy.strategy import generate_sample_stock_data

app = Flask(__name__)
CORS(app)  # 允许跨域请求

# 全局策略实例
strategy = None


@app.route('/')
def index():
    """返回主页"""
    return send_from_directory('.', 'index.html')


@app.route('/api/backtest', methods=['POST'])
def run_backtest():
    """
    运行回测API

    请求参数:
    - initial_capital: 初始资金
    - commission_rate: 手续费率
    - slippage: 滑点
    - sawtooth_threshold: 锯齿度阈值
    - noise_threshold: 无效波动率阈值
    - smooth_threshold: 流畅度阈值
    - initial_stop_loss: 初始止损比例
    - trailing_stop: 移动止损比例
    - stocks: 股票列表

    返回:
    - 回测结果
    """
    try:
        data = request.get_json()

        # 创建策略实例
        global strategy
        strategy = AntiQuantStrategy(initial_capital=data['initial_capital'])

        # 生成股票数据
        stock_data = {}
        for stock_code in data['stocks']:
            df = generate_sample_stock_data(stock_code, days=500, trend_type='trend')
            stock_data[stock_code] = df

        # 运行回测
        results = strategy.run(stock_data)

        # 格式化返回数据
        response = {
            'success': True,
            'data': {
                'total_return': float(results['total_return']),
                'max_drawdown': float(results['max_drawdown']),
                'sharpe_ratio': float(results['sharpe_ratio']),
                'win_rate': float(results['win_rate']),
                'total_trades': int(results['total_trades']),
                'profit_factor': float(results['profit_factor']),
                'final_capital': float(results['final_capital']),
                'equity_curve': results['equity_curve'].to_dict('records') if len(results['equity_curve']) > 0 else [],
                'trades': results['trades'].to_dict('records') if len(results['trades']) > 0 else []
            }
        }

        return jsonify(response)

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/analyze', methods=['POST'])
def analyze_stock():
    """
    分析单只股票

    请求参数:
    - stock_data: 股票OHLCV数据

    返回:
    - 分析结果
    """
    try:
        data = request.get_json()

        # 转换数据格式
        df = pd.DataFrame(data['stock_data'])
        df.index = pd.to_datetime(df.index)

        # 创建策略实例
        global strategy
        if strategy is None:
            strategy = AntiQuantStrategy()

        # 分析股票
        analysis = strategy.analyze_stock(df)

        return jsonify({
            'success': True,
            'data': analysis
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/generate_sample', methods=['POST'])
def generate_sample():
    """
    生成示例数据

    请求参数:
    - num_stocks: 股票数量
    - days: 交易日数量

    返回:
    - 示例股票数据
    """
    try:
        data = request.get_json()
        num_stocks = data.get('num_stocks', 20)
        days = data.get('days', 500)

        stock_data = {}
        for i in range(num_stocks):
            stock_code = f'STOCK{str(i).zfill(3)}'
            trend_type = 'trend' if i < num_stocks * 0.6 else 'choppy'
            df = generate_sample_stock_data(stock_code, days=days, trend_type=trend_type)

            stock_data[stock_code] = {
                'code': stock_code,
                'trend_type': trend_type,
                'dates': df.index.strftime('%Y-%m-%d').tolist(),
                'open': df['open'].tolist(),
                'high': df['high'].tolist(),
                'low': df['low'].tolist(),
                'close': df['close'].tolist(),
                'volume': df['volume'].tolist(),
                'value': df['value'].tolist()
            }

        return jsonify({
            'success': True,
            'data': {
                'stocks': stock_data,
                'count': num_stocks
            }
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/upload_csv', methods=['POST'])
def upload_csv():
    """
    上传CSV文件

    请求:
    - CSV文件

    返回:
    - 解析后的股票数据
    """
    try:
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'error': '没有上传文件'
            }), 400

        file = request.files['file']

        if file.filename == '':
            return jsonify({
                'success': False,
                'error': '文件名为空'
            }), 400

        # 读取CSV文件
        df = pd.read_csv(file)

        # 验证数据格式
        required_columns = ['open', 'high', 'low', 'close', 'volume', 'value']
        for col in required_columns:
            if col not in df.columns:
                return jsonify({
                    'success': False,
                    'error': f'缺少必需列: {col}'
                }), 400

        # 转换数据格式
        stock_code = os.path.splitext(file.filename)[0]

        return jsonify({
            'success': True,
            'data': {
                'code': stock_code,
                'dates': df.index.strftime('%Y-%m-%d').tolist() if hasattr(df.index, 'strftime') else list(range(len(df))),
                'open': df['open'].tolist(),
                'high': df['high'].tolist(),
                'low': df['low'].tolist(),
                'close': df['close'].tolist(),
                'volume': df['volume'].tolist(),
                'value': df['value'].tolist()
            }
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查"""
    return jsonify({
        'status': 'ok',
        'message': 'Anti-量化交易策略系统运行正常'
    })


if __name__ == '__main__':
    print("=" * 60)
    print("Anti-量化交易策略系统 - Web服务器")
    print("=" * 60)
    print("服务器地址: http://localhost:5000")
    print("按 Ctrl+C 停止服务器")
    print("=" * 60)

    app.run(debug=True, host='0.0.0.0', port=5000)
