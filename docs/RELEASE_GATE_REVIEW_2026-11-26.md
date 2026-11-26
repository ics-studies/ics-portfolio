# ICS 产品组合发布闸门复核

日期：2026-11-26
范围：本地代码、自动测试、验收脚本、格式检查与构建；不包含外部发布

## 结论

CRE-OS、DS-EOS 和 FCP-Stack 已通过本地结构实现与集成验收，可以作为本地参考产品
继续测试、演示和审查。当前结论不等于可以公开上线、收费销售或宣称已通过科学验证。

GitHub、Cloudflare 和 Gumroad 的外部发布冻结继续有效。

## 本次复验结果

| 检查 | 结果 |
|---|---|
| Python 自动测试 | 272 passed |
| CRE-OS 平台验收 | 17/17 |
| DS-EOS 验收 | 6/6 |
| FCP-Stack 验收 | 7/7 |
| Ruff 静态检查 | passed |
| Ruff 格式检查 | passed |
| Cloudflare Worker TypeScript | passed |
| 五款产品独立本地包 | 3 Wheels + 2 plugin ZIPs |
| 干净虚拟环境安装 | passed |

构建产物：

```text
dist-independent-2026-11-26/
├── wheels/
│   ├── ics_cre_os-1.0.0-py3-none-any.whl
│   ├── ics_ds_eos-0.2.0-py3-none-any.whl
│   └── ics_fcp_stack-0.1.0-py3-none-any.whl
├── plugins/
│   ├── ai-alignment-revisability-audit-0.6.2-plugin.zip
│   └── esg-commitment-audit-0.6.2-plugin.zip
├── MANIFEST.json
└── MANIFEST.md
```

测试中的唯一警告是环境中 FastAPI/Starlette 测试客户端关于未来
`httpx` 接口调整的弃用提示。该警告未造成测试失败，但应在后续依赖升级时处理。

## 产品闸门

| 产品 | 本地结构 | 本地验收 | 科学或专业验证 | 商业发布 |
|---|---|---|---|---|
| CRE-OS | 完成 | 通过 | 六个指标均为临时公开来源案例校准；尚无独立构念验证 | 不允许 |
| DS-EOS | 完成 | 通过 | 尚无独立领域专家验收 | 不允许 |
| FCP-Stack | 完成 | 通过 | 仍属参考协议，尚无科学验证 | 不允许 |
| AI Alignment Revisability Audit | 已有运行产品 | 通过技术检查 | 尚缺外部真实用户试点 | 不扩大发布 |
| ESG Commitment Audit | 已有运行产品 | 通过技术检查 | 本地法律文本复核已完成；尚缺执业律师和外部用户复核 | 不扩大发布 |

## CRE-OS 指标状态

| 指标 | 状态 |
|---|---|
| CRV | 二十案例临时来源裁定校准 |
| UCS | 二十案例临时来源裁定结构校准 |
| RFD | 二十案例临时来源裁定结构校准 |
| CDI | 二十案例临时来源裁定结构校准 |
| MBCL | 二十案例临时来源裁定分类校准 |
| CSIA | 二十案例临时来源裁定结构校准 |

五级专业尺度、上下界和证据等级不能仅因程序测试通过就被解释为已获得实证效度。
校准记录必须保留案例来源、适用边界、裁定依据、分歧和版本。

## 尚未关闭的外部闸门

1. `ics-studies.org` 的 GitHub 域名验证需要修改 Cloudflare DNS，当前冻结。
2. 仓库建立后，需要在各仓库设置默认分支保护、禁止强制推送和禁止分支删除。
3. 审计产品需要完成真实用户试用，不能把内部脚本测试等同于市场验证。
4. 本地英文隐私政策、服务条款和退款说明已经复核；正式发布前仍需核对 Gumroad 实际文案、经营主体、税务和执业律师意见。
5. 英文产品说明书是唯一允许公开的说明版本；中文版本只用于作者审阅和受控分发。

## 决定

- `local_technical_release`: passed
- `scientific_completion`: false
- `market_validation`: pending
- `external_publication`: frozen
- `paid_service_launch`: not authorized

解除外部发布冻结需要同时满足：作者确认产品完成闸门、仓库结构与发布顺序继续获得批准、
域名与生产部署复核完成，并由作者发出新的明确授权。
