# 🧠 Polymarket 贝叶斯预测交易策略

基于贝叶斯定理的预测市场量化交易策略，实现动态概率更新和机械化交易决策。

## 📐 核心理论

### 贝叶斯公式在预测市场的应用

```
P(H|E) = P(E|H) × P(H) / P(E)

P(H):   先验概率 (市场价格)
E:      新证据 (新闻/民调/数据)
P(E|H): 似然 (如果假设为真，看到该证据的概率)
P(H|E): 后验概率 (更新后的真实概率)
```

## 🎯 策略特点

- ✅ **概率化思维** - 不预测结果，而是计算概率
- ✅ **动态更新** - 新信息实时纳入，不断修正估计
- ✅ **量化决策** - 消除情绪干扰，机械化交易
- ✅ **风险控制** - 置信区间和凯利公式限制仓位
- ✅ **信息整合** - 同时处理多源异构信息

## 📁 项目结构

```
polymarket-bayesian-trader/
├── bayesian_trader.py      # 核心贝叶斯交易引擎
├── evidence_collector.py   # 证据收集器
├── run_strategy.py         # 策略主程序
├── STRATEGY.md            # 策略详细文档
├── config.example.json    # 配置示例
└── README.md              # 本文件
```

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install requests python-dotenv
```

### 2. 创建配置文件

```bash
cp config.example.json config.json
# 编辑 config.json 添加你的市场配置
```

### 3. 运行策略

**单次分析：**
```bash
python run_strategy.py --once
```

**持续监控：**
```bash
python run_strategy.py
```

**回测模式：**
```bash
python run_strategy.py --backtest historical_data.json
```

## 📊 交易策略流程

```
1. 获取先验概率 (市场价格)
      ↓
2. 收集证据并计算似然
   - 新闻/民调/社交媒体/链上数据
      ↓
3. 贝叶斯更新
   P(H|E) = P(E|H) × P(H) / P(E)
      ↓
4. 生成交易信号
   当后验概率与市场价格偏离 >5%
      ↓
5. 仓位管理 (凯利公式)
   仓位 = |偏离度| × 0.5 (最大10%)
```

## 💡 使用示例

### 手动创建证据

```python
from bayesian_trader import (
    PolymarketBayesianTrader,
    SignalType,
    create_evidence
)

# 创建交易器
trader = PolymarketBayesianTrader()

# 创建证据
evidence = create_evidence(
    signal_type=SignalType.POLL,
    description="候选人A民调领先5%",
    likelihood_if_true=0.75,
    likelihood_if_false=0.25,
    reliability=0.8,
    half_life=48
)

# 监控市场
signal = trader.monitor_market(
    token_id="YOUR_TOKEN_ID",
    evidences=[evidence]
)

if signal:
    print(f"交易信号: {signal['action']}")
    print(f"偏离度: {signal['deviation']:.2%}")
```

### 自动证据收集

```python
from evidence_collector import EvidencePipeline, MarketDataCollector

pipeline = EvidencePipeline()
pipeline.add_collector(MarketDataCollector(token_id))

evidences = pipeline.collect_all()
```

## ⚙️ 配置说明

```json
{
  "markets": [
    {
      "token_id": "市场代币ID",
      "name": "市场名称",
      "keywords": ["关键词1", "关键词2"]
    }
  ],
  "check_interval": 300,      // 检查间隔（秒）
  "min_deviation": 0.05,      // 最小偏离度（5%）
  "min_confidence": 0.6,      // 最小置信度
  "max_position": 0.1,        // 单一市场最大仓位（10%）
  "max_portfolio": 0.3,       // 总组合最大仓位（30%）
  "auto_trade": false,        // 是否自动下单
  "dry_run": true             // 模拟模式
}
```

## 📈 似然评估表

| 证据类型 | P(E\|H=Yes) | P(E\|H=No) | 权重 | 半衰期 |
|---------|------------|-----------|------|--------|
| 民调领先5%+ | 0.75 | 0.25 | 0.85 | 48h |
| 重大利好新闻 | 0.70 | 0.30 | 0.70 | 12h |
| 资金流入Yes | 0.75 | 0.25 | 0.65 | 2h |
| 社交媒体正面 | 0.60 | 0.40 | 0.55 | 4h |

## 🛡️ 风险管理

1. **置信区间** - 证据越多，置信区间越窄
2. **交叉验证** - 多源证据一致性检查
3. **时间衰减** - 证据随时间权重递减
4. **仓位限制** - 凯利公式 + 最大仓位限制

## 📚 详细文档

- [策略详细说明](STRATEGY.md) - 理论基础和实战示例
- [Polymarket API文档](https://docs.polymarket.com)

## ⚠️ 风险提示

- 本策略基于历史统计规律，不保证未来收益
- 预测市场存在尾部风险，可能损失全部本金
- 请先用小额资金测试，验证策略有效性
- 需要持续优化似然参数以适应市场变化

## 📄 许可证

MIT License
