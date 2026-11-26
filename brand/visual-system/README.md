# ICS Normative Observatory Visual System

版本：1.0
日期：2026-11-26
参考基准：`ics-studies.org/en` 的英文首页、About、Publications、Resources 与 AI Assistant

## 设计判断

这套视觉不是另建一个科技品牌，而是把 ICS 英文官网已有的视觉语言延伸到
GitHub、产品封面和长文档：

> **The Normative Observatory**

它像一座研究宇宙尺度规范问题的观测台：背景深、信息清晰、证据可追踪；
色彩用于标示层级与信号，而不是制造廉价的“未来感”。

## 固定继承

### 色彩

| Token | Value | Use |
|---|---|---|
| `--ics-deep-space` | `#0A1628` | 主背景 |
| `--ics-space-mid` | `#1A2A4A` | 次级背景与分隔 |
| `--ics-deep-purple` | `#1E1B4B` | 深色渐变 |
| `--ics-quantum-purple` | `#7C3AED` | 主要行动与轨道 |
| `--ics-quantum-light` | `#A78BFA` | 标题高光与边界 |
| `--ics-nebula-cyan` | `#06B6D4` | 数据、证据与交互 |
| `--ics-nebula-light` | `#22D3EE` | 高亮节点 |
| `--ics-energy-gold` | `#F59E0B` | 关键判断与警示 |
| `--ics-energy-gold-light` | `#FBBF24` | 引语与重点 |
| `--ics-text-primary` | `#FFFFFF` | 深色主文字 |
| `--ics-text-secondary` | `#E2E8F0` | 深色正文 |
| `--ics-lunar-paper` | `#F7F9FC` | 长文档内页 |
| `--ics-ink` | `#102238` | 浅色文档正文 |

### 字体

- **English display:** Orbitron
- **English navigation and utility title:** Space Grotesk
- **English body:** Inter
- **English quotation:** Playfair Display
- **Chinese display:** Noto Serif SC
- **Chinese body:** Noto Sans SC

字体角色固定。不要把 Orbitron 用于长段正文，也不要把 Playfair Display
当作产品标题。

### 形状与层次

- 8px：小控件
- 12px：按钮与输入框
- 16px：面板
- 24px：封面与主要视觉容器
- 细边框使用紫色或青色低透明度，不使用厚重的灰色阴影
- 深度主要来自色层与边框；只有主要行动和关键节点使用柔和辉光
- 不使用“每个内容块都是相同圆角卡片”的做法

## 视觉语法

### 轨道

一个中心与一到三条同心轨道，用来表达：

- 规范目标与操作约束之间的关系；
- 从证据到判断、从判断到决定的路径；
- 跨版本、跨主体或跨尺度的影响。

轨道必须承担信息关系，不能只是背景装饰。

### 证据节点

小圆点、短线和轻量标签用于展示：

- 证据等级；
- 版本；
- 不确定状态；
- 审阅状态；
- 输入、处理与输出关系。

不得用随机闪烁或连续运动的节点伪造“实时性”。

### 版式

- GitHub 封面：1280 × 640。
- GitHub README：顶部使用一张品牌横幅，随后立即出现问题、用途、安装和证据。
- 产品说明书封面：深色、宽松、偏左对齐；右侧或下部放置轨道证据图。
- 说明书内页：月白底、深海军蓝文字、紫青细线；保留论文级阅读宽度。
- 正文行长控制在 65–78 字符；中文控制在 32–40 个汉字左右。

## 产品顺序

```text
面向客户
01  AI Alignment Revisability Audit
02  ESG Commitment Audit

共享技术底座
03  CRE-OS

长期研究与应用
04  DS-EOS
05  FCP-Stack

受控孵化
06  IGT-Sovereign
07  SynBio-Guardian
08  Memetic Firewall
09  MIT-Arbiter
```

第 06–09 项不得出现在公开 GitHub 页面或公开下载包中，除非作者另行授权。

## GitHub 应用

可定制：

- Organization profile README
- 仓库 About 与 Topics
- README 顶部横幅
- Repository social preview
- Release 封面与下载包
- 文档站点

不可定制：

- GitHub 全局导航、按钮、字体和页面底色

因此，“GitHub 界面美化”应理解为 **仓库内容展示系统**，不能承诺修改 GitHub 平台
本身。

## 文案原则

- 先说明用户要解决的问题，再出现 ICS 理论名称。
- 一段只承担一个信息功能。
- 术语首次出现后给出可操作解释。
- 数字、限制、版本和许可必须能追溯到产品事实。
- 不用“颠覆”“赋能”“重构一切”“终极”等无信息词。
- 不把未实现产品写成已部署产品。
- 不把内部评价、成熟度自评或校准状态放入公开营销说明书。

## 禁止

- 机器人头部、发光大脑、DNA 双螺旋拼贴等通用 AI 图库。
- 紫到青的随机大光球、赛博城市或宇宙飞船。
- 一页出现三种以上发光强度。
- 用纯黑代替官网的深海军蓝。
- 正文使用 Orbitron。
- 为了“未来感”牺牲可读性、证据位置和打印质量。
