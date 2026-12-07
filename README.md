# TorchDragon（烛龙）

> 开眼为昼，闭眼为夜 —— 一只盯住 A 股市场的量化监控「烛龙」。

TorchDragon 是一个轻量、可扩展的 **A 股量化分析监控平台**。它把行情采集、技术指标、告警规则和 Web 看板放在一个项目里，适合作为量化研究的起点或内部监控服务。

## 功能

- **大盘概览**：上证指数、深证成指、创业板指、科创50 的最新点位与涨跌幅。
- **市场宽度**：全市场上涨 / 下跌 / 平盘家数分布。
- **自选股监控**：价格、涨跌额、涨跌幅、RSI、均线状态。
- **技术信号**：MA5/MA20 金叉、死叉，RSI，MACD。
- **告警规则**：涨跌幅阈值、均线交叉事件，可在配置中扩展。
- **Web 看板**：零外部前端依赖的 SPA，30 秒自动刷新。
- **JSON API**：FastAPI 提供 `/api/dashboard` 等接口，便于接入其它系统。
- **优雅降级**：AkShare 不可用或网络异常时自动使用可复现的演示数据，保证服务始终可运行。

> 配色遵循 A 股习惯：**涨为红，跌为绿**。

## 快速开始

```bash
git clone https://github.com/<your-account>/TorchDragon.git
cd TorchDragon

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -r requirements.txt
python -m torchdragon.cli serve
```

浏览器打开 <http://127.0.0.1:8000>。

只想跑核心服务、不装数据依赖时：

```bash
pip install fastapi uvicorn pandas numpy
python -m torchdragon.cli serve
```

此时会使用演示数据源，界面右上角会显示 `demo`。

命令行查看一次快照：

```bash
python -m torchdragon.cli check
```

## 配置

配置位于 `config/settings.json`，也可以通过环境变量 `TORCHDRAGON_CONFIG` 指定其它路径。

```json
{
  "watchlist": ["600519", "000858", "300750"],
  "indices": ["000001", "399001", "399006", "000688"],
  "refresh_interval_seconds": 30,
  "cache_ttl_seconds": 30,
  "strategies": { "ma_fast": 5, "ma_slow": 20, "rsi_period": 14 },
  "alerts": [
    { "id": "surge_up", "type": "price_pct_above", "threshold": 3.0, "label": "涨幅超过 3%" }
  ]
}
```

支持的告警类型：

| type | 说明 |
| --- | --- |
| `price_pct_above` | 涨跌幅大于等于阈值 |
| `price_pct_below` | 涨跌幅小于等于阈值 |
| `ma_golden_cross` | 快线上穿慢线 |
| `ma_death_cross` | 快线下穿慢线 |

## API

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 服务健康状态 |
| GET | `/api/config` | 当前配置 |
| GET | `/api/dashboard` | 看板聚合数据 |
| GET | `/api/market/overview` | 指数与市场宽度 |
| GET | `/api/watchlist` | 自选股快照 |
| POST | `/api/watchlist` | 添加自选股 `{"code":"600036"}` |
| DELETE | `/api/watchlist/{code}` | 移除自选股 |
| GET | `/api/signals/{code}` | 单只股票指标与走势序列 |
| GET | `/api/alerts` | 当前触发的告警 |

交互式 API 文档：<http://127.0.0.1:8000/docs>

## 目录结构

```
TorchDragon/
├── config/settings.json        # 自选股、策略与告警配置
├── torchdragon/
│   ├── api/app.py              # FastAPI 应用与路由
│   ├── analysis/               # 指标、信号、告警
│   ├── data/                   # AkShare / Demo 数据源与缓存
│   ├── cli.py                  # 命令行入口
│   ├── config.py               # 配置加载
│   └── scheduler.py            # 后台刷新线程
├── web/                        # 前端看板（原生 HTML/CSS/JS）
├── tests/                      # 单元测试
└── .github/workflows/ci.yml    # GitHub Actions
```

## 数据说明

默认数据来自 [AkShare](https://github.com/akfamily/akshare)，免费且无需 token。行情可能有延迟，请以交易所及券商终端为准。**本项目仅用于研究与学习，不构成任何投资建议。**

## Roadmap

- [ ] 更多策略：布林带、动量、量价背离
- [ ] 告警推送：邮件 / 企业微信 / Telegram
- [ ] 回测模块与绩效报告
- [ ] 数据持久化与历史告警记录
- [ ] 多用户与权限管理

## License

[MIT](LICENSE)
