#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
证据收集器 - 自动获取并分类市场相关信息
用于贝叶斯预测系统的证据输入
"""

import re
import json
import time
import requests
from datetime import datetime
from typing import List, Dict, Optional
from dataclasses import asdict

from bayesian_trader import Evidence, SignalType, create_evidence


class EvidenceCollector:
    """证据收集器基类"""
    
    def collect(self) -> List[Evidence]:
        raise NotImplementedError


class NewsCollector(EvidenceCollector):
    """新闻收集器"""
    
    def __init__(self, keywords: List[str]):
        self.keywords = keywords
    
    def collect(self) -> List[Evidence]:
        """
        收集与关键词相关的新闻
        实际应用中应连接新闻API（如NewsAPI、GDELT等）
        """
        evidences = []
        
        # 示例：模拟新闻数据
        # 实际实现应调用新闻API
        
        return evidences
    
    def analyze_sentiment(self, text: str) -> float:
        """简单情感分析 (-1到1)"""
        positive_words = ['win', 'victory', 'lead', 'support', 'gain', 'rise', 'positive', 'strong']
        negative_words = ['lose', 'defeat', 'fall', 'drop', 'decline', 'negative', 'weak', 'scandal']
        
        text_lower = text.lower()
        pos_count = sum(1 for word in positive_words if word in text_lower)
        neg_count = sum(1 for word in negative_words if word in text_lower)
        
        total = pos_count + neg_count
        if total == 0:
            return 0
        
        return (pos_count - neg_count) / total


class PollCollector(EvidenceCollector):
    """民调数据收集器"""
    
    def __init__(self, race_id: str):
        self.race_id = race_id
    
    def collect(self) -> List[Evidence]:
        """
        收集民调数据
        可连接：FiveThirtyEight API、RCP等
        """
        evidences = []
        
        try:
            # 示例：FiveThirtyEight 数据
            # url = f"https://projects.fivethirtyeight.com/polls/data/{self.race_id}"
            # response = requests.get(url)
            # data = response.json()
            
            # 解析民调数据并转换为证据
            pass
            
        except Exception as e:
            print(f"民调数据获取失败: {e}")
        
        return evidences
    
    def calculate_likelihood(self, candidate_a_pct: float, candidate_b_pct: float) -> tuple:
        """
        根据民调数据计算似然概率
        
        Returns:
            (P(民调|A赢), P(民调|B赢))
        """
        # 简单的贝叶斯似然估计
        # 如果A领先x%，那么看到此民调的概率
        
        lead = candidate_a_pct - candidate_b_pct
        
        # 领先越多，看到此民调越支持A
        p_poll_given_a = 0.5 + lead * 0.02  # 每领先1%，增加2%的概率
        p_poll_given_b = 0.5 - lead * 0.02
        
        return (
            min(0.95, max(0.05, p_poll_given_a)),
            min(0.95, max(0.05, p_poll_given_b))
        )


class MarketDataCollector(EvidenceCollector):
    """市场数据收集器"""
    
    def __init__(self, token_id: str):
        self.token_id = token_id
    
    def collect(self) -> List[Evidence]:
        """从Polymarket获取市场数据"""
        evidences = []
        
        try:
            # 获取价格历史
            response = requests.get(
                f"https://clob.polymarket.com/prices-history",
                params={"token_id": self.token_id, "interval": "1h", "limit": 24},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # 分析价格趋势
                prices = [p['price'] for p in data.get('history', [])]
                if len(prices) >= 2:
                    trend = (prices[-1] - prices[0]) / prices[0] if prices[0] > 0 else 0
                    
                    # 如果价格趋势明显，作为证据
                    if abs(trend) > 0.05:  # 5%以上的变化
                        direction = "上涨" if trend > 0 else "下跌"
                        
                        evidences.append(create_evidence(
                            SignalType.MARKET,
                            f"过去24小时价格{trend:+.1%}{direction}",
                            likelihood_if_true=0.65 if trend > 0 else 0.35,
                            likelihood_if_false=0.35 if trend > 0 else 0.65,
                            reliability=0.6,
                            half_life=6
                        ))
            
            # 获取订单簿深度
            book_response = requests.get(
                f"https://clob.polymarket.com/book/{self.token_id}",
                timeout=10
            )
            
            if book_response.status_code == 200:
                book = book_response.json()
                
                # 分析买卖盘失衡
                bid_volume = sum(float(b['size']) for b in book.get('bids', [])[:5])
                ask_volume = sum(float(a['size']) for a in book.get('asks', [])[:5])
                
                if bid_volume > ask_volume * 1.5:  # 买盘明显更强
                    evidences.append(create_evidence(
                        SignalType.MARKET,
                        f"订单簿买盘力量强劲 (比率: {bid_volume/ask_volume:.1f})",
                        likelihood_if_true=0.70,
                        likelihood_if_false=0.30,
                        reliability=0.65,
                        half_life=2
                    ))
                elif ask_volume > bid_volume * 1.5:  # 卖盘明显更强
                    evidences.append(create_evidence(
                        SignalType.MARKET,
                        f"订单簿卖盘压力较大 (比率: {ask_volume/bid_volume:.1f})",
                        likelihood_if_true=0.30,
                        likelihood_if_false=0.70,
                        reliability=0.65,
                        half_life=2
                    ))
        
        except Exception as e:
            print(f"市场数据获取失败: {e}")
        
        return evidences


class SocialMediaCollector(EvidenceCollector):
    """社交媒体数据收集器"""
    
    def __init__(self, keywords: List[str]):
        self.keywords = keywords
    
    def collect(self) -> List[Evidence]:
        """
        收集Twitter/X等社交媒体数据
        需要使用Twitter API或其他数据服务
        """
        evidences = []
        
        # 示例：应连接Twitter API或第三方服务
        # 分析提及量、情感、影响力等
        
        return evidences
    
    def calculate_social_score(self, mentions: int, sentiment: float, influencers: int) -> float:
        """计算社交媒体证据得分"""
        # 加权计算
        mention_weight = min(mentions / 1000, 1) * 0.3  # 提及量权重30%
        sentiment_weight = abs(sentiment) * 0.5  # 情感强度权重50%
        influencer_weight = min(influencers / 10, 1) * 0.2  # KOL权重20%
        
        return mention_weight + sentiment_weight + influencer_weight


class EvidencePipeline:
    """证据流水线 - 整合所有收集器"""
    
    def __init__(self):
        self.collectors: List[EvidenceCollector] = []
        self.evidence_cache: List[Evidence] = []
    
    def add_collector(self, collector: EvidenceCollector):
        self.collectors.append(collector)
    
    def collect_all(self) -> List[Evidence]:
        """收集所有证据"""
        all_evidence = []
        
        for collector in self.collectors:
            try:
                evidence = collector.collect()
                all_evidence.extend(evidence)
                print(f"✅ {collector.__class__.__name__} 收集到 {len(evidence)} 条证据")
            except Exception as e:
                print(f"❌ {collector.__class__.__name__} 失败: {e}")
        
        # 去重（基于描述）
        seen = set()
        unique_evidence = []
        for e in all_evidence:
            if e.description not in seen:
                seen.add(e.description)
                unique_evidence.append(e)
        
        self.evidence_cache = unique_evidence
        return unique_evidence
    
    def get_evidence_by_type(self, evidence_type: SignalType) -> List[Evidence]:
        """按类型获取证据"""
        return [e for e in self.evidence_cache if e.type == evidence_type]
    
    def save_to_file(self, filepath: str):
        """保存证据到文件"""
        data = [asdict(e) for e in self.evidence_cache]
        for d in data:
            d['timestamp'] = d['timestamp'].isoformat()
            d['type'] = d['type'].value
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
        
        print(f"💾 证据已保存到 {filepath}")
    
    def load_from_file(self, filepath: str) -> List[Evidence]:
        """从文件加载证据"""
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        evidences = []
        for d in data:
            e = Evidence(
                type=SignalType(d['type']),
                timestamp=datetime.fromisoformat(d['timestamp']),
                description=d['description'],
                likelihood_if_true=d['likelihood_if_true'],
                likelihood_if_false=d['likelihood_if_false'],
                reliability=d['reliability'],
                half_life_hours=d['half_life_hours']
            )
            evidences.append(e)
        
        self.evidence_cache = evidences
        return evidences


def run_collection_demo():
    """运行收集演示"""
    print("=" * 60)
    print("🔍 证据收集流水线")
    print("=" * 60)
    
    pipeline = EvidencePipeline()
    
    # 添加收集器
    token_id = "21742633143463906290569050155826241533067272736897614950488156847949938836455"
    
    pipeline.add_collector(MarketDataCollector(token_id))
    pipeline.add_collector(NewsCollector(["election", "candidate"]))
    pipeline.add_collector(SocialMediaCollector(["#Election2024"]))
    
    # 收集证据
    print("\n📡 正在收集证据...\n")
    evidences = pipeline.collect_all()
    
    print(f"\n📊 总计收集到 {len(evidences)} 条独特证据")
    
    # 显示证据
    for i, e in enumerate(evidences[:5], 1):  # 只显示前5条
        print(f"\n{i}. [{e.type.value.upper()}]")
        print(f"   描述: {e.description}")
        print(f"   似然比: {e.likelihood_if_true:.2f} / {e.likelihood_if_false:.2f}")
        print(f"   可信度: {e.reliability:.0%}")
        print(f"   时效: {e.half_life_hours}h")
    
    # 保存
    pipeline.save_to_file("evidence_cache.json")
    
    return evidences


if __name__ == "__main__":
    run_collection_demo()
