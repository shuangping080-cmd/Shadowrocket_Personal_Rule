# 升级审查报告

审查日期：2026-12-04。远端实际 HEAD：`d1b3bdddf11a4c0c8d9ae2223584c6fce3ae1a9b`；VERSION=1.1.0。远端只有 main，没有 release 分支、tags 或 Releases。

## 基线与工作区保护

原工作区根目录不是 Git 仓库。原 ZIP 与 review/ 文件不作为可直接覆盖的开发区；使用 GitHub 下载的最新 main 快照建立独立目录。标准 git clone 在当前执行环境无法连接 GitHub，下载快照后 `git write-tree` 得到 `41aacbf9200cea827bf60530aeaff756f0b3809e`，与 GitHub HEAD 的 tree 完全相同。

在该目录以本地 baseline 快照提交为基线，切换至 `upgrade/v1.2.0-privacy-routing` 开发；本地 baseline 提交并非远端 d1b3bdd 本身，diff 比较的是完全相同的文件树。远端审查分支提交如上传，使用真实 d1b3bdd 为父提交。没有覆盖用户未提交内容，没有修改 Clash。

## 发现与处理

| 原问题 | 本次处理 | 残留限制 |
| --- | --- | --- |
| 逗号 split 不能解析 AND，模型无协议和端口 | 增加 predicates.py，model.py 严格调用；扩展 match/run_cases | 不模拟 iOS 内核或真实 DNS/GeoIP |
| 无常见 STUN 专用策略 | 增加三条国内例外、三条隐私组规则；保留前置业务优先 | 国内例外、TCP/TLS TURN、动态端口及旁路流量不构成绝对保护 |
| hijack-dns 仅指定 11 个地址 | 候选改成 :53，其他 General/Host 不变 | 通配和 IPv6 真实行为须验证；DoH/HTTPDNS/DoT 不受普通 53 劫持直接控制 |
| AI 只能用美国自动组 | 增加 US-Stable，自动组继续默认 | 节点名不是实际地理位置，空组/缓存需实测 |
| 韩国未进入主组选项、多地区标签交叉入组 | 增加韩国、地区正则排除歧义 | 复合名称会被排除，需人工修正标签 |
| v1.1.0 说明有问号乱码 | 按实际代码改写 CHANGELOG 和来源说明，注明重写依据 | 无法恢复原始句子，不假装逐字还原 |
| 在线依赖可能失效、业务路径不能只看本地表 | 保留原在线哈希/回归/冲突检查，增加逻辑叶子域名探针及 Microsoft 报告 | 外部服务可用性不是静态测试保证 |
| Telegram 官方清单已增加 5 个前缀 | 定向提议、范围校验与预算校验后更新 Telegram 锁至 14 个 | 不聚合相邻范围；未来变更继续通过待审提议 |

原始基线先运行 `build.py --check`、`validate.py`，8 个测试、44 离线路由用例通过。解析器第一阶段单独完成后再次运行同样命令，仍保持 457 条规则、8 个测试及原产物一致，再加入隐私模块。

既有 8 项测试全部保留；唯一有意扩展的旧断言为 AI-US 候选列表新增 US-Stable，原自动组仍在第一项，与本次明确需求一致。原路由用例未删除、未修改期望。

## 规则与策略组差异

- 457 → 468 条顶层规则：6 条隐私逻辑规则、5 个新增 Telegram CIDR；唯一末尾 FINAL 保持。
- 18 → 20 个策略组：新增 US-Stable、WebRTC-Privacy。
- AI-US：`美国自动组` → `美国自动组 / US-Stable`，默认不变。
- 主节点组增加韩国候选，PROXY 默认不变；金融、Spotify、Apple 和 Social-HK 策略默认不变。
- @HK/@TW/@JP/@US/@SG/@KR 词表不变，生成的正则排除其他地区标签，OTHER 仍排除所有已知地区。
- General 仅 hijack-dns 的候选修改；Host、TUN 排除列表、IPv6 开关和国内 DNS 能力保留。
- sources.yaml 未改；sources.lock.json 仅 Telegram-IP 更新，China/Apple 保持原提交/哈希。

## 已知边界

目标 iPhone 客户端版本尚未取得；配置语法有已发布来源和解析器测试支持，但未完成版本兼容性实机验证。没有运行 iPhone/Windows 的流量测试，没有实际节点凭据，也没有宣称 IPPure/WebRTC 检测已通过。

可选 IPPure API 工具未实现：其官方接口与授权限制尚未核实，不为增加功能伪造检测数据。发布与回滚工作流保持原职责；真实仓库的稳定版本仍需用户明确批准后发布。
