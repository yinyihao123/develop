import talib
#import MyTT

def init(context):   
    context.security = '600839.SH'  # 股票代码
    # MACD参数（默认参数）
    g.Short = 12   # 短周期
    g.Long = 26    # 长周期
    g.M = 9        # 信号周期
    # KDJ参数（标准参数）
    g.KDJ_N = 9    # RSV计算周期
    g.KDJ_M1 = 3   # K值平滑周期
    g.KDJ_M2 = 3   # D值平滑周期
    set_benchmark('000300.SH')  # 基准指数

def handle_bar(context, bar_dict): 
    # 获取MACD和KDJ指标数据
    DIF, DEA, _ = get_macd(context.security)  # 提取DIF和DEA
    K, D, J = get_kdj(context.security)       # 提取K D J
    price = history(context.security, ['close'], 1, '1d', True, 'pre', is_panel=1)['close'].values
    
    #执行卖出逻辑
    # 获取当前价格
    current_price = bar_dict[context.security].close
    macd_dead_cross = DIF[-1] < DEA[-1] and DIF[-2] >= DEA[-2]
    # 检查持仓
    if context.security in context.portfolio.positions:
        position = context.portfolio.positions[context.security]
        cost_price = position.cost_basis
        
        # 计算收益率
        # 收益率止盈
        if macd_dead_cross:
            order_target_value(context.security,0)
            log.info("MACD死叉卖出")
        # if position.profit_rate > 0.15:
        #     order_target_value(context.security, 0)
        #     log.info("止盈卖出")
        # if position.profit_rate < -0.05:
        #     order_target_value(context.security, 0)
        #     log.info("止亏卖出")
                
    
    # 买入信号：MACD金叉（DIF上穿DEA） + KDJ金叉（K上穿D）
    macd_golden_cross = DIF[-1] > DEA[-1] and DIF[-2] <= DEA[-2]
    #kdj_golden_cross = K[-1] > D[-1] and K[-2] <= D[-2]  # KDJ死叉
    kdj_jkd = J[-1] > K[-1] > D[-1] and J[-2] < J[-1]
    
    buy_signal = macd_golden_cross and kdj_jkd
    
    # 执行买入逻辑
    # 检查持仓状态
    current_positions = list(context.portfolio.stock_account.positions.keys())
    has_position = len(current_positions) > 0
    if buy_signal and not has_position:
        order_value(context.security, context.portfolio.available_cash)
        log.info("买入 %s：MACD金叉与KDJ趋势向上" % context.security)

def get_macd(stock):
    """计算MACD指标，返回DIF、DEA和MACD柱状图"""
    price = history(stock, ['close'], 500, '1d', True, 'pre', is_panel=1)['close']
    DIF, DEA, MACD_hist = talib.MACD(
        price.values, 
        fastperiod=g.Short, 
        slowperiod=g.Long, 
        signalperiod=g.M
    )
    return DIF, DEA, MACD_hist
    
def get_kdj(stock):
    """计算KDJ指标，返回K、D、J值"""
    data = history(stock, ['high', 'low', 'close'], 500, '1d', True, 'pre', is_panel=1)
    high = data['high'].values
    low = data['low'].values
    close = data['close'].values
    #使用TA-Lib的STOCH函数计算KDJ
    K, D = talib.STOCH(
        high, low, close,
        fastk_period=g.KDJ_N,
        slowk_period=2 * g.KDJ_M1 - 1,
        slowk_matype=1,  # 0表示简单移动平均
        slowd_period=2 * g.KDJ_M2 - 1,
        slowd_matype=1
    )
    J = 3 * K - 2 * D  # 计算J值
    return K, D, J