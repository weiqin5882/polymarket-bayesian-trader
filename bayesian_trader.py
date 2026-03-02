#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
贝叶斯预测交易系统 - Polymarket 策略
基于贝叶斯定理的动态概率更新和交易决策

贝叶斯公式: P(H|E) = P(E|H) * P(H) / P(E)
"""

import json
import math
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from enum import Enum
import requests


class SignalType(Enum):
    """信号类型"""
    NEWS = "news"           # 新闻/公告
    POLL = "poll"           # 民调数据
    MARKET = "market"       # 市场数据
    EXPERT = "expert"       # 专家意见
    ONCHAIN = "onchain"     # 链上数据
    SOCIAL = "social"       # 社交媒体情绪


@dataclass
class Evidence:
    """证据/信号"""
    type: SignalType
    timestamp: datetime
    description: str
    
    # 似然概率 P(E|H) - 如果假设为真，看到此证据的概率
    likelihood_if_true: float   # P(E|H=Yes)
    likelihood_if_false: float  # P(E|H=No)
    
    # 证据可信度 (0-1)
    reliability: float = 1.0
    
    # 信息时效性 (小时，超过则衰减)
    half_life_hours: float = 24.0
    
    def get_weighted_likelihood_ratio(self) -> float:
        """
        计算加权似然比: P(E|H=Yes) / P(E|H=No)
        这是贝叶斯更新的核心
        """
        # 避免除零
        if self.likelihood_if_false == 0:
            return float('inf') if self.likelihood_if_true > 0 else 1.0
        
        ratio = (self.likelihood_if_true / self.likelihood_if_false) * self.reliability
        return ratio
    
    def get_time_decay_factor(self, current_time: datetime) -> float:
        """计算时间衰减因子"""
        hours_passed = (current_time - self.timestamp).total_seconds() / 3600
        # 指数衰减: e^(-ln(2) * t / t_half)
        decay = math.exp(-math.log(2) * hours_passed / self.half_life_hours)
        return max(0.1, decay)  # 最小保留10%权重


@dataclass
class MarketState:
    """市场状态"""
    token_id: str
    market_question: str
    
    # 当前市场价格 (先验概率 P(H))
    current_price: float  # 0.0 - 1.0
    
    # 历史价格
    price_history: List[Tuple[datetime, float]] = field(default_factory=list)
    
    # 订单簿数据
    best_bid: float = 0.0
    best_ask: float = 0.0
    spread: float = 0.0
    
    # 交易量
    volume_24h: float = 0.0
    
    # 事件到期时间
    expiration: Optional[datetime] = None
    
    def get_prior_probability(self) -> float:
        """获取先验概率 (市场价格作为先验)"""
        # 使用中点价作为先验
        if self.best_bid > 0 and self.best_ask > 0:
            return (self.best_bid + self.best_ask) / 2
        return self.current_price
    
    def get_liquidity_score(self) -> float:
        """计算流动性评分 (0-1)"""
        # 价差越小、成交量越大，流动性越好
        spread_score = max(0, 1 - self.spread * 10)  # 价差<0.1得满分
        volume_score = min(1, self.volume_24h / 100000)  # 10万U成交量得满分
        return (spread_score + volume_score) / 2


class BayesianPredictor:
    """贝叶斯预测器"""
    
    def __init__(self, market: MarketState):
        self.market = market
        self.evidence_history: List[Evidence] = []
        self.posterior_history: List[Tuple[datetime, float]] = []
        
        # 初始后验概率 = 市场价格（先验）
        self.current_posterior = market.get_prior_probability()
    
    def add_evidence(self, evidence: Evidence) -> float:
        """
        添加新证据，更新后验概率
        返回更新后的概率
        """
        self.evidence_history.append(evidence)
        
        # 获取时间衰减权重
        now = datetime.now()
        time_weight = evidence.get_time_decay_factor(now)
        
        # 似然比
        likelihood_ratio = evidence.get_weighted_likelihood_ratio()
        
        # 贝叶斯更新: P(H|E) ∝ P(E|H) * P(H)
        # 使用对数空间避免数值下溢
        prior = self.current_posterior
        
        # 计算新的后验
        # P(H|E) = P(E|H) * P(H) / [P(E|H)*P(H) + P(E|~H)*P(~H)]
        p_e_given_h = evidence.likelihood_if_true * time_weight
        p_e_given_not_h = evidence.likelihood_if_false * time_weight
        
        numerator = p_e_given_h * prior
        denominator = numerator + p_e_given_not_h * (1 - prior)
        
        if denominator > 0:
            new_posterior = numerator / denominator
        else:
            new_posterior = prior
        
        # 平滑处理：不完全相信新证据，保留部分先验
        # 使用证据可信度作为混合权重
        alpha = evidence.reliability * 0.7  # 最大70%权重给新证据
        self.current_posterior = alpha * new_posterior + (1 - alpha) * prior
        
        # 记录历史
        self.posterior_history.append((now, self.current_posterior))
        
        return self.current_posterior
    
    def batch_update(self, evidences: List[Evidence]) -> float:
        """批量更新多个证据"""
        for evidence in sorted(evidences, key=lambda e: e.timestamp):
            self.add_evidence(evidence)
        return self.current_posterior
    
    def get_confidence_interval(self) -> Tuple[float, float]:
        """
        计算置信区间
        基于证据的方差
        """
        if len(self.evidence_history) < 2:
            return (self.current_posterior * 0.9, self.current_posterior * 1.1)
        
        # 简单的置信区间估计
        # 证据越多，区间越窄
        evidence_count = len(self.evidence_history)
        avg_reliability = sum(e.reliability for e in self.evidence_history) / evidence_count
        
        # 置信区间宽度与证据数量成反比
        margin = 0.2 / math.sqrt(evidence_count) * (2 - avg_reliability)
        
        lower = max(0.01, self.current_posterior - margin)
        upper = min(0.99, self.current_posterior + margin)
        
        return (lower, upper)
    
    def generate_trading_signal(self) -> Optional[Dict]:
        """
        生成交易信号
        当后验概率与市场价格有足够大的偏离时
        """
        market_price = self.market.get_prior_probability()
        posterior = self.current_posterior
        
        # 计算偏离度
        deviation = posterior - market_price
        deviation_pct = abs(deviation) / market_price if market_price > 0 else 0
        
        # 置信区间
        lower, upper = self.get_confidence_interval()
        
        # 决策阈值
        MIN_DEVIATION = 0.05  # 至少5%的偏离
        MIN_CONFIDENCE = 0.6  # 置信度至少60%
        
        # 检查是否在置信区间内
        confidence = avg_reliability if self.evidence_history else 0.5
        
        if deviation_pct >= MIN_DEVIATION and confidence >= MIN_CONFIDENCE:
            side = "BUY" if deviation > 0 else "SELL"
            
            # 计算仓位大小 (凯利公式简化版)
            edge = abs(deviation)
            position_size = min(0.1, edge * 0.5)  # 最大10%仓位
            
            return {
                "action": side,
                "token_id": self.market.token_id,
                "market": self.market.market_question,
                "current_price": market_price,
                "predicted_probability": posterior,
                "deviation": deviation,
                "confidence": confidence,
                "confidence_interval": (lower, upper),
                "position_size": position_size,
                "expected_return": abs(deviation) * (1 - 0.02),  # 扣除2%费用
                "timestamp": datetime.now().isoformat(),
                "reasoning": f"基于{len(self.evidence_history)}条证据的贝叶斯更新，"
                           f"后验概率{posterior:.2%} vs 市场价格{market_price:.2%}"
            }
        
        return None


class PolymarketBayesianTrader:
    """Polymarket 贝叶斯交易器"""
    
    def __init__(self, api_client=None):
        self.client = api_client
        self.predictors: Dict[str, BayesianPredictor] = {}
        self.active_signals: List[Dict] = []
    
    def fetch_market_data(self, token_id: str) -> MarketState:
        """获取市场数据"""
        # 这里应该调用实际的 Polymarket API
        # 示例：
        try:
            # 获取订单簿
            response = requests.get(
                f"https://clob.polymarket.com/book/{token_id}",
                timeout=10
            )
            data = response.json()
            
            bids = data.get('bids', [])
            asks = data.get('asks', [])
            
            best_bid = float(bids[0]['price']) if bids else 0
            best_ask = float(asks[0]['price']) if asks else 0
            
            # 获取市场信息
            market_response = requests.get(
                f"https://gamma-api.polymarket.com/markets?clobTokenIds={token_id}",
                timeout=10
            )
            market_data = market_response.json()
            
            if market_data:
                market = market_data[0]
                return MarketState(
                    token_id=token_id,
                    market_question=market.get('question', 'Unknown'),
                    current_price=(best_bid + best_ask) / 2 if best_bid and best_ask else 0.5,
                    best_bid=best_bid,
                    best_ask=best_ask,
                    spread=best_ask - best_bid if best_ask and best_bid else 0,
                    volume_24h=market.get('volume24hr', 0),
                    expiration=datetime.fromisoformat(market.get('endDate', '').replace('Z', '+00:00')) if market.get('endDate') else None
                )
        except Exception as e:
            print(f"获取市场数据失败: {e}")
        
        # 返回默认数据
        return MarketState(
            token_id=token_id,
            market_question="Unknown Market",
            current_price=0.5,
            best_bid=0.49,
            best_ask=0.51,
            spread=0.02
        )
    
    def monitor_market(self, token_id: str, evidences: List[Evidence]) -> Optional[Dict]:
        """
        监控单个市场，处理证据，生成信号
        """
        # 获取或创建预测器
        if token_id not in self.predictors:
            market = self.fetch_market_data(token_id)
            self.predictors[token_id] = BayesianPredictor(market)
        
        predictor = self.predictors[token_id]
        
        # 更新市场数据
        predictor.market = self.fetch_market_data(token_id)
        
        # 批量添加证据
        if evidences:
            predictor.batch_update(evidences)
        
        # 生成交易信号
        signal = predictor.generate_trading_signal()
        
        if signal:
            self.active_signals.append(signal)
            print(f"\n🎯 交易信号生成!")
            print(f"   市场: {signal['market']}")
            print(f"   方向: {signal['action']}")
            print(f"   当前价格: {signal['current_price']:.2%}")
            print(f"   预测概率: {signal['predicted_probability']:.2%}")
            print(f"   偏离度: {signal['deviation']:+.2%}")
            print(f"   建议仓位: {signal['position_size']:.1%}")
            print(f"   预期收益: {signal['expected_return']:.2%}")
        
        return signal
    
    def get_portfolio_recommendation(self) -> Dict:
        """获取投资组合建议"""
        if not self.active_signals:
            return {"message": "当前无活跃交易信号"}
        
        # 按预期收益排序
        sorted_signals = sorted(
            self.active_signals,
            key=lambda x: x['expected_return'],
            reverse=True
        )
        
        # 选择前3个最佳机会
        top_signals = sorted_signals[:3]
        
        total_position = sum(s['position_size'] for s in top_signals)
        
        # 归一化仓位
        if total_position > 0.3:  # 总仓位不超过30%
            factor = 0.3 / total_position
            for signal in top_signals:
                signal['position_size'] *= factor
        
        return {
            "total_opportunities": len(self.active_signals),
            "recommended_trades": top_signals,
            "total_exposure": sum(s['position_size'] for s in top_signals),
            "expected_portfolio_return": sum(
                s['expected_return'] * s['position_size'] for s in top_signals
            ),
            "timestamp": datetime.now().isoformat()
        }


def create_evidence(
    signal_type: SignalType,
    description: str,
    likelihood_if_true: float,
    likelihood_if_false: float,
    reliability: float = 1.0,
    half_life: float = 24.0
) -> Evidence:
    """辅助函数：创建证据"""
    return Evidence(
        type=signal_type,
        timestamp=datetime.now(),
        description=description,
        likelihood_if_true=likelihood_if_true,
        likelihood_if_false=likelihood_if_false,
        reliability=reliability,
        half_life_hours=half_life
    )


def example_usage():
    """使用示例"""
    print("=" * 60)
    print("🧠 贝叶斯预测交易系统")
    print("=" * 60)
    
    # 创建交易器
    trader = PolymarketBayesianTrader()
    
    # 示例：选举市场
    token_id = "21742633143463906290569050155826241533067272736897614950488156847949938836455"
    
    # 模拟证据流
    evidences = [
        # 民调数据显示候选人A领先
        create_evidence(
            SignalType.POLL,
            "最新民调: 候选人A支持率52%，B支持率48%",
            likelihood_if_true=0.70,    # 如果A真的领先，看到这个民调的概率
            likelihood_if_false=0.30,   # 如果A落后，看到这个民调的概率
            reliability=0.8,
            half_life=48  # 民调48小时内有效
        ),
        
        # 正面新闻报道
        create_evidence(
            SignalType.NEWS,
            "候选人A获得重要背书",
            likelihood_if_true=0.65,
            likelihood_if_false=0.35,
            reliability=0.7,
            half_life=12
        ),
        
        # 社交媒体情绪
        create_evidence(
            SignalType.SOCIAL,
            "Twitter情绪分析显示A正面情绪上升",
            likelihood_if_true=0.60,
            likelihood_if_false=0.40,
            reliability=0.6,
            half_life=6
        ),
        
        # 资金流向
        create_evidence(
            SignalType.ONCHAIN,
            "大额资金流入候选人A的Yes代币",
            likelihood_if_true=0.75,
            likelihood_if_false=0.25,
            reliability=0.75,
            half_life=4
        )
    ]
    
    # 监控市场
    signal = trader.monitor_market(token_id, evidences)
    
    # 获取投资组合建议
    portfolio = trader.get_portfolio_recommendation()
    print(f"\n📊 投资组合建议:")
    print(json.dumps(portfolio, indent=2, default=str))


if __name__ == "__main__":
    example_usage()
