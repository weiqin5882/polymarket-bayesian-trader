#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
贝叶斯策略主程序
运行完整的预测交易流程
"""

import os
import sys
import json
import time
import argparse
from datetime import datetime
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

from bayesian_trader import (
    PolymarketBayesianTrader, 
    BayesianPredictor, 
    MarketState,
    SignalType,
    create_evidence
)
from evidence_collector import (
    EvidencePipeline,
    MarketDataCollector,
    NewsCollector,
    SocialMediaCollector
)


class BayesianStrategyRunner:
    """策略运行器"""
    
    def __init__(self, config_file: str = None):
        self.config = self.load_config(config_file)
        self.trader = PolymarketBayesianTrader()
        self.pipeline = EvidencePipeline()
        self.running = False
        
        # 初始化收集器
        self.setup_collectors()
    
    def load_config(self, config_file: str) -> dict:
        """加载配置文件"""
        default_config = {
            "markets": [],
            "check_interval": 300,  # 5分钟
            "min_deviation": 0.05,  # 5%
            "min_confidence": 0.6,
            "max_position": 0.1,    # 10%
            "max_portfolio": 0.3,   # 30%
            "auto_trade": False,    # 是否自动下单
            "dry_run": True         # 模拟模式
        }
        
        if config_file and os.path.exists(config_file):
            with open(config_file, 'r') as f:
                user_config = json.load(f)
                default_config.update(user_config)
        
        return default_config
    
    def setup_collectors(self):
        """设置证据收集器"""
        # 为每个市场设置收集器
        for market in self.config.get("markets", []):
            token_id = market.get("token_id")
            keywords = market.get("keywords", [])
            
            self.pipeline.add_collector(MarketDataCollector(token_id))
            self.pipeline.add_collector(NewsCollector(keywords))
            self.pipeline.add_collector(SocialMediaCollector(keywords))
    
    def run_single_cycle(self):
        """运行单次循环"""
        print(f"\n{'='*60}")
        print(f"🔄 策略循环 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print('='*60)
        
        # 1. 收集证据
        print("\n📡 收集证据...")
        evidences = self.pipeline.collect_all()
        
        if not evidences:
            print("⚠️  没有新证据，跳过本次循环")
            return
        
        # 2. 处理每个市场
        signals = []
        for market in self.config.get("markets", []):
            token_id = market.get("token_id")
            
            # 过滤该市场的相关证据
            market_evidences = [
                e for e in evidences 
                if token_id in str(e.description) or e.type == SignalType.MARKET
            ]
            
            if not market_evidences:
                continue
            
            print(f"\n📊 处理市场: {market.get('name', token_id[:20])}")
            
            # 监控市场
            signal = self.trader.monitor_market(token_id, market_evidences)
            
            if signal:
                signals.append(signal)
                
                # 是否自动交易
                if self.config.get("auto_trade") and not self.config.get("dry_run"):
                    self.execute_trade(signal)
                elif self.config.get("dry_run"):
                    print(f"\n💡 模拟模式: 不会实际下单")
        
        # 3. 输出组合建议
        if signals:
            portfolio = self.trader.get_portfolio_recommendation()
            self.display_portfolio(portfolio)
        else:
            print("\n📭 本次循环未发现交易机会")
    
    def execute_trade(self, signal: dict):
        """执行交易"""
        print(f"\n🚀 执行交易:")
        print(f"   方向: {signal['action']}")
        print(f"   数量: {signal['position_size']:.2%}")
        
        # 这里应该调用实际的交易API
        # 示例代码：
        # from py_clob_client.client import ClobClient
        # client = ClobClient(...)
        # client.create_and_post_order(...)
        
        print("   状态: ✅ 已下单 (模拟)")
    
    def display_portfolio(self, portfolio: dict):
        """显示投资组合"""
        print(f"\n📊 投资组合建议:")
        print(f"   总机会数: {portfolio['total_opportunities']}")
        print(f"   推荐交易: {len(portfolio['recommended_trades'])} 个")
        print(f"   总敞口: {portfolio['total_exposure']:.1%}")
        print(f"   预期组合收益: {portfolio['expected_portfolio_return']:.2%}")
        
        print("\n   推荐交易列表:")
        for i, trade in enumerate(portfolio['recommended_trades'], 1):
            print(f"\n   {i}. {trade['market'][:50]}")
            print(f"      方向: {trade['action']} | "
                  f"仓位: {trade['position_size']:.1%} | "
                  f"偏离: {trade['deviation']:+.1%}")
    
    def run_continuous(self):
        """持续运行"""
        self.running = True
        interval = self.config.get("check_interval", 300)
        
        print("\n" + "="*60)
        print("🚀 贝叶斯预测交易策略启动")
        print("="*60)
        print(f"\n配置:")
        print(f"  监控市场: {len(self.config.get('markets', []))} 个")
        print(f"  检查间隔: {interval} 秒")
        print(f"  最小偏离: {self.config.get('min_deviation', 0.05):.1%}")
        print(f"  模拟模式: {'是' if self.config.get('dry_run') else '否'}")
        print(f"  自动交易: {'是' if self.config.get('auto_trade') else '否'}")
        print("\n按 Ctrl+C 停止\n")
        
        try:
            while self.running:
                self.run_single_cycle()
                
                print(f"\n⏱️  等待 {interval} 秒...")
                time.sleep(interval)
                
        except KeyboardInterrupt:
            print("\n\n👋 策略停止")
            self.running = False
    
    def run_backtest(self, historical_file: str):
        """回测模式"""
        print(f"\n📈 回测模式")
        print(f"   数据文件: {historical_file}")
        
        # 加载历史数据
        with open(historical_file, 'r') as f:
            data = json.load(f)
        
        # 模拟历史交易
        total_trades = 0
        winning_trades = 0
        total_pnl = 0
        
        for event in data:
            # 处理历史事件
            pass
        
        print(f"\n回测结果:")
        print(f"  总交易: {total_trades}")
        print(f"  胜率: {winning_trades/total_trades*100 if total_trades else 0:.1f}%")
        print(f"  总盈亏: {total_pnl:.2f} USDC")


def create_example_config():
    """创建示例配置文件"""
    config = {
        "markets": [
            {
                "token_id": "21742633143463906290569050155826241533067272736897614950488156847949938836455",
                "name": "BTC Price Prediction",
                "keywords": ["bitcoin", "crypto", "BTC"]
            }
        ],
        "check_interval": 300,
        "min_deviation": 0.05,
        "min_confidence": 0.6,
        "max_position": 0.1,
        "max_portfolio": 0.3,
        "auto_trade": False,
        "dry_run": True
    }
    
    with open("config.example.json", "w") as f:
        json.dump(config, f, indent=2)
    
    print("✅ 已创建示例配置文件: config.example.json")


def main():
    parser = argparse.ArgumentParser(description="贝叶斯预测交易策略")
    parser.add_argument("--config", "-c", help="配置文件路径")
    parser.add_argument("--backtest", "-b", help="历史数据文件路径（回测模式）")
    parser.add_argument("--init", action="store_true", help="创建示例配置")
    parser.add_argument("--once", action="store_true", help="只运行一次")
    
    args = parser.parse_args()
    
    if args.init:
        create_example_config()
        return
    
    # 创建运行器
    runner = BayesianStrategyRunner(args.config)
    
    if args.backtest:
        runner.run_backtest(args.backtest)
    elif args.once:
        runner.run_single_cycle()
    else:
        runner.run_continuous()


if __name__ == "__main__":
    main()
