# Shadowrocket Personal Rules

个人 Shadowrocket 分流配置。仓库采用 JSON 模块化维护，构建后生成一份完整的 `dist/Shadowrocket.conf`，供 iPhone Shadowrocket 导入。

当前默认配置：`iphone-default` · v1.2.0

## 使用方式

1. 在 Shadowrocket 中准备自己的节点或订阅。
2. 下载 [dist/Shadowrocket.conf](dist/Shadowrocket.conf)。
3. 导入配置并选择该配置。
4. 将全局路由设为「配置」，开启连接。
5. 在策略组中确认地区节点可用；国际金融使用前，先在 `SG-Stable` 中手动选择可信节点。
6. 查看连接日志，确认实际命中的规则和出口。

本项目只提供分流配置，不提供节点、机场订阅或账号凭据。节点名称匹配不等于真实出口地区验证。

## 分流需求

| 业务 | 默认策略 | 说明 |
|---|---|---|
| 国内服务与局域网 | DIRECT | 国内核心域名、精确例外、China_Domain 和 GEOIP CN 兜底 |
| 香港金融 | DIRECT | 可手动切换 HK-Stable |
| 国际金融 | SG-Stable | 独立于主代理，支持手动 DIRECT |
| 海外 AI | AI-US | 美国自动测速，可切换 US-Stable |
| 海外通讯与社交 | Social-HK | 香港自动测速，包含 Telegram IPv4/IPv6 CIDR |
| 普通海外 | 🚀 节点选择 | X、YouTube、Reddit、GitHub 等跟随主策略 |
| Spotify | Spotify-V1 | 独立 DIRECT / 香港节点 |
| Apple | 专用策略组 | 特殊服务、一般服务和推送分别管理 |
| WebRTC/STUN | WebRTC-Privacy | 指定 UDP 端口控制，国内兼容例外优先 |

### DNS 与隐私

- 代理 DNS 使用 Cloudflare DoH，备用 Google DoH；系统 DNS 和代理 DNS 的使用路径按配置区分。
- `hijack-dns = :53` 处理进入隧道的传统 DNS 53 请求，不代表拦截应用 DoH、DoT 或 HTTPDNS。
- QUIC 按 `block-quic` 设置控制。
- WebRTC 模块仅覆盖明确列出的 UDP 端口及规则范围，不是全局防泄露保证。
- IPv6 配置项不代表设备所有网络路径均被禁用。

## 模块化结构

```text
config/
  profile.json          # 唯一构建配置：模块启用、代理组顺序、规则顺序
  general.json          # [General]
  hosts.json            # [Host]
  regions.json          # 地区节点名称索引

modules/
  base/                 # 主策略、地区自动测速、稳定节点组
  lan/                  # 局域网规则
  domestic/             # 国内直连、China_Domain、GEOIP CN
  finance-hk/           # 香港金融
  finance-global/       # 国际金融
  ai-us/                # 海外 AI
  social-hk/            # 海外通讯、Telegram CIDR
  spotify/              # Spotify 独立分流
  apple/                # Apple 特殊、一般及推送规则
  privacy-webrtc/       # WebRTC/STUN
  global-fallback/      # 普通海外、FINAL
  */module.json         # 模块元数据和依赖
  */proxy-groups.json   # 模块策略组（如有）
  */rules.json          # 结构化规则及远程来源引用（如有）

sources/
  manifest.json         # 上游来源、更新模式和安全约束
  lock.json             # 固定 Commit、SHA-256、数量和 Telegram CIDR

scripts/
  build.py              # 唯一构建入口
  model.py              # 编译、依赖和规则语义验证
  predicates.py         # AND 规则解析及覆盖分析
  update.py             # 上游候选更新
  validate.py           # 自动化验证

dist/
  Shadowrocket.conf     # 最终导入文件
```

## 构建与验证

需要 Python 3.10 或更新版本；常规构建不需要第三方 Python 依赖。

```bash
python scripts/validate.py
python scripts/build.py
python scripts/build.py --dry-run
python scripts/build.py --check
python scripts/build.py --profile iphone-default
```

构建器按 `profile.json` 中的 `module_order`、`proxy_group_order` 和 `rule_order` 工作，不依赖文件名排序。修改规则后应先运行验证，再在 iPhone 上检查策略组和连接日志。

## 上游来源与维护

远程规则使用 `sources/manifest.json` 声明来源，`sources/lock.json` 锁定不可变 Commit、SHA-256 和数量。自动更新只生成可审查的候选，不会自动把社交或 Spotify 候选导入正式规则。

第三方规则来源与许可说明见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

## 版本

当前模块化迁移以 Shadowrocket v1.2.0 的输出为行为基准。迁移期间不改变业务分流策略；Mihomo 不属于本次 Shadowrocket JSON 重构范围。

## 交互式构建

```powershell
python scripts/build.py --interactive
python scripts/build.py --disable spotify --dry-run
python scripts/build.py --disable spotify
python scripts/build.py --profile my-iphone
```

交互菜单支持数字切换、A 全选、M 最小组合。Base、LAN、Domestic、Global-Fallback 必选。自定义选择保存在 profiles/*.json（本地忽略），输出为 dist/Shadowrocket-Custom.local.conf，不覆盖正式配置。默认构建及 CI 继续执行完整回归；自定义构建只执行启用模块的离线路由用例，跳过项会明确显示。上游检查和写入需分别确认，仍使用默认配置的严格验证。

### 双语键盘菜单与上游锁对比

交互启动时先选择 English / 简体中文。支持方向键、空格切换、A 全选、M 最小组合、Enter 确认、Q 退出；不支持键盘控制的终端自动使用编号输入。上游阶段比较 lock.json 中全部五个已锁定来源（包括 Apple），而非 Shadowrocket 客户端缓存。逐来源展示数量与变更样例，汇总新增/删除。相同内容不更新 lock；确认后应用同一次已验证的快照，不重新抓取。独立命令：`python scripts/update.py --all-locked --lang zh`。

## 个人规则模板

Windows: `copy templates\custom-module.txt custom\Netflix-US.txt`，编辑后运行 `python scripts/build.py --interactive`。也可使用 JSON 模板。支持 PROXY、DIRECT、REJECT、HK/TW/JP/US/SG/KR/DE/UK/NL/OTHER 和 HK/SG/US-STABLE。默认构建不读取个人目录；交互、已保存 Profile 或 `--enable Netflix-US` 自动加载个人模板。`python scripts/import_module.py --refresh` 刷新个人远程锁定快照。远程仅支持 raw GitHub URL，下载后展开为静态规则，缓存 Commit URL、SHA256、内容和数量；不输出可变 URL。不支持的规则语法报错。个人文件与缓存不提交。普通 Global 精确重复项在启用个人规则时移除，关闭后恢复；其他冲突由构建器拒绝。个人远程更新独立于官方 lock.json。
