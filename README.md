# Shadowrocket Personal Rules

面向 iPhone 的 Shadowrocket 分流配置：国内直连、海外分流、金融与 AI 独立策略。采用模块化设计，可按需选择业务模块，也可通过 TXT / JSON 模板扩展个人规则。

## 使用方式

**正式版 v1.2.0：** [下载 Shadowrocket.conf](https://raw.githubusercontent.com/shuangping080-cmd/Shadowrocket_Personal_Rule/main/dist/Shadowrocket.conf)

```text
https://raw.githubusercontent.com/shuangping080-cmd/Shadowrocket_Personal_Rule/main/dist/Shadowrocket.conf
```

1. 在 Shadowrocket 中添加自己的节点或订阅。
2. 复制上方 URL 添加远程配置，或下载 CONF 后导入。
3. 选中配置，将全局路由设为「配置」，开启连接。

本项目不提供代理节点或订阅。国际金融使用前，请先在 SG-Stable 中选择可信的新加坡节点。

## 分流需求

| 业务 | 默认出口 | 说明 |
| --- | --- | --- |
| 国内及局域网 | DIRECT | 微信、支付宝、美团、国内 AI 等 |
| 香港金融 | DIRECT | ZA Bank、HSBC，可切换香港稳定节点 |
| 国际金融 | SG-Stable | Wise、Binance、TradingView 等 |
| 海外 AI | US | ChatGPT、Claude、Gemini 等 |
| 海外通讯 | HK | Telegram、WhatsApp、Discord、Instagram 等 |
| 普通海外 | PROXY | YouTube、X、Reddit、GitHub、Netflix 等 |
| Spotify | DIRECT | 可独立切换香港节点 |
| Apple | 独立策略 | 普通服务、特殊服务、推送分别管理 |
| WebRTC | REJECT | 指定 STUN UDP 端口，保留国内兼容例外 |

地区节点支持 HK、TW、JP、US、SG、KR、DE、UK、NL、OTHER；另有香港、新加坡、美国手动稳定节点组。地区按节点名称筛选，不代表真实出口位置。DNS、QUIC 和 WebRTC 设置不保证完全防泄露。

## 模块化使用

模块化工具位于 [开发分支](https://github.com/shuangping080-cmd/Shadowrocket_Personal_Rule/tree/refactor/shadowrocket-json-modules)，main 仅提供正式配置与使用说明。

需要 Git 和 Python 3.10+，无需额外 Python 依赖。

### 1. 下载开发分支

```bash
git clone -b refactor/shadowrocket-json-modules https://github.com/shuangping080-cmd/Shadowrocket_Personal_Rule.git
cd Shadowrocket_Personal_Rule
```

### 2. 选择模块并构建

```bash
python scripts/build.py --interactive
```

选择语言 → 选择业务模块 → 检查上游规则 → 确认构建。

方向键移动，空格选中或取消，A 全选，M 最小组合，Enter 确认，Q 退出。

生成文件：`dist/Shadowrocket-Custom.local.conf`，导入 Shadowrocket 即可。可保存个人 Profile，之后直接使用 `python scripts/build.py --profile my-iphone`（名称替换为实际保存的 Profile）。

### 3. 添加个人模块（可选）

将 [TXT 模板](https://github.com/shuangping080-cmd/Shadowrocket_Personal_Rule/blob/refactor/shadowrocket-json-modules/templates/custom-module.txt) 或 [JSON 模板](https://github.com/shuangping080-cmd/Shadowrocket_Personal_Rule/blob/refactor/shadowrocket-json-modules/templates/custom-module.json) 复制到 `custom/`，例如 Windows CMD：

```cmd
copy templates\custom-module.txt custom\Netflix-US.txt
```

编辑模块名称、出口和规则，例如：

```ini
[Module]
name = Netflix-US
description = Netflix streaming
enabled = true

[Proxy Group]
type = select
policies = US,JP,HK,PROXY,DIRECT,REJECT
default = US

[Rule]
netflix.com
nflxvideo.net
```

支持域名、IPv4/IPv6、CIDR 和受支持的 GitHub Raw 规则集。再次运行交互式构建，程序会自动识别个人模块，无需修改官方 JSON。

### 4. 常用命令

| 命令 | 用途 |
| --- | --- |
| `python scripts/build.py` | 生成默认 CONF |
| `python scripts/build.py --interactive` | 自定义构建 |
| `python scripts/build.py --enable Netflix-US` | 启用个人模块 |
| `python scripts/import_module.py --check` | 检查个人模板 |
| `python scripts/update.py --all-locked --lang zh` | 检查官方上游锁定规则 |
| `python scripts/import_module.py --refresh` | 刷新个人远程规则快照 |

## 开发分支目录

| 目录 | 用途 |
| --- | --- |
| config/ | 全局配置、地区及策略索引 |
| modules/ | 内置业务模块 |
| templates/ | 个人模块模板 |
| custom/ | 用户个人规则 |
| sources/ | 官方上游来源及锁定版本 |
| scripts/ | 导入、构建与更新工具 |
| dist/ | 生成的 CONF |

正式配置与个人配置独立维护；个人模板、Profile 和缓存默认不提交。第三方规则来源及许可见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
