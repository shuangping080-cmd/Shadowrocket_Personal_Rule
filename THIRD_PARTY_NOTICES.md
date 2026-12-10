# 第三方来源和再分发

| 内容 | 来源与处理 |
| --- | --- |
| China、Apple Domain 以及社交/Spotify 候选 | [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script)，远程 Git commit 固定。候选不自动打包 |
| Apple / ApplePush、港区金融参考 | [LingJingMaster/Shadowrocket-Rules](https://github.com/LingJingMaster/Shadowrocket-Rules)，Apple 表只引用固定版本 |
| Telegram CIDR | [Telegram 官方清单](https://core.telegram.org/resources/cidr.txt)。锁定直接抓取响应，去掉被上层网段完整覆盖的条目；不把相邻网段合并成更大的段 |
| 金融、AI、Apple、国内与社交静态规则 | 来自提供的 V1.0 配置，原配置曾参考 forecho、SynlenceLab、blackmatrix7、LingJingMaster 和本地应用信息。未对每一条记录做完整出处和许可追踪 |

完整的第三方远程列表没有随包再分发。**随包的 V1.0 衍生静态规则不因本项目的 LICENSE 改变第三方权利。** 暂未完成逐项许可证核查，建议先用私有库；公开前核对第三方要求并补充出处，或以自己有权公开的规则替换相关片段。

## 来源核查状态

历史静态规则仍未完成逐项授权核查。LICENSE 仅覆盖原创自动化代码，不重新许可第三方规则。完整第三方列表继续使用固定版本远程引用，没有全文镜像。此段根据本文件原有来源表与 LICENSE 范围重写，替代 v1.1.0 的问号乱码。

## 海外购物模块参考

商城域名及品牌专属资源参考 [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script)、[v2fly/domain-list-community](https://github.com/v2fly/domain-list-community)、[MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat) 及各品牌官方商城。采用精选域名，不镜像完整第三方列表；尚未完成逐项许可与实机覆盖核查。
