# Mihomo 地区组复用

与 Shadowrocket 共用 config/regions.json，但分别生成客户端配置。Shadowrocket 使用 policy-regex-filter；Mihomo 使用 filter 与 exclude-filter。当前产物 dist/mihomo-regions.yaml 是 JSON 形式的 YAML 片段，**不是完整可运行配置**，不包含订阅 URL、DNS、监听端口或业务规则。

## 生成与使用

```bash
python scripts/build_mihomo.py
python scripts/build_mihomo.py --check
python scripts/build_mihomo.py --provider my-sub --output /tmp/mihomo-regions.yaml
```

将产物 proxy-groups 列表中的地区组合并到已有 Mihomo 配置的 proxy-groups 中（不要覆盖现有业务组）。use 必须指向已有 proxy-providers 的名称，默认 my-sub。主 PROXY 组可按需引用 HK-AUTO、US-AUTO、SG-AUTO、JP-AUTO、TW-AUTO、KR-AUTO、DE-AUTO、UK-AUTO、NL-AUTO 和 OTHER-AUTO。金融或 AI 组可引用 HK-Stable、SG-Stable、US-Stable，手选可信节点。原有业务规则和 DNS/TUN 配置保留不动。

所有地区自动组排除其他地区别名，OTHER-AUTO 排除所有已知地区。多地区名称不进入这些地区组；原有直接引用 provider 的主组仍可能包含这些节点。空组配置为 REJECT；手选组含 REJECT 占位。节点名称不是实际出口验证。

## 兼容性

Mihomo 当前源码的策略组使用 regexp2，而非 Go 标准 regexp；支持前瞻和后行断言。参考：
- https://github.com/MetaCubeX/mihomo/blob/Meta/adapter/outboundgroup/groupbase.go
- https://wiki.metacubex.one/config/proxy-groups/
- https://github.com/dlclark/regexp2

Python 回归验证两种生成形式的分类逻辑，不等同于客户端内核实测。Shadowrocket 闭源，完整表达式需在实际版本验证。Mihomo 部署前应执行：

```bash
mihomo -v
mihomo -t -f /path/to/merged-config.yaml
```

然后通过已有控制面板或 API 核对实际组成员、空组行为、真实出口，尤其是金融与 AI。不要将订阅凭据上传仓库。本项目未直接修改 ECS 或 Clash Verge 的运行配置。
