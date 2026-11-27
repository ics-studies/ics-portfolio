# ICS Audit Tools Refund and Cancellation Policy

Version: `1.0.0`

Effective date: 2026-11-27

Owner: Xue Zhi Xin (ICS-TEC)
Applies to: AI Alignment Revisability Audit and ESG Commitment Audit hosted plans

## English policy

### 1. First-purchase refund guarantee

The first paid subscription includes a 14-day fair-use refund guarantee. A full
refund is available when all of the following conditions are met:

1. the refund request is made within 14 days of the initial purchase;
2. no more than two non-failed audit jobs have been accepted for processing; and
3. no evidence-pack review has started.

Acceptance of a third non-failed audit job ends refund eligibility. Acceptance
of an evidence-pack review for processing also ends refund eligibility.

### 2. Definition of a non-failed audit job

An audit job becomes countable when the service reserves quota and accepts the
job for processing. It remains countable if it is queued, running, completed or
subsequently cancelled by the customer.

A job that fails because of an ICS system error does not count toward the
two-job limit. Its used quota is restored.

### 3. Cancellation

Customers may cancel future renewal at any time through Gumroad. Cancellation
stops the next renewal. Hosted access continues through the end of the paid
billing period unless the account is separately suspended for misuse, security
or legal reasons.

Cancellation is not a refund request. Refunds are assessed under this policy or
applicable mandatory law.

### 4. Evidence packs and professional services

An evidence-pack review is non-refundable once processing has started because it
combines uploaded artifacts, hash verification and reviewer-confirmation
workflows.

Bespoke audits, training, integration, legal-adjacent review and other
professional services may have separate written milestones, acceptance criteria,
cancellation terms and refund terms.

### 5. Failed service

If an audit fails because of an ICS system error, the customer may retry without
using an additional quota unit. Repeated service failures are handled through a
service credit or refund even if the ordinary fair-use threshold has been
reached, where appropriate.

### 6. Mandatory rights

Nothing in this policy excludes a refund, cancellation, conformity, withdrawal
or other right that applicable consumer law does not allow ICS-TEC to exclude.
Where mandatory law provides a stronger right, that right prevails.

### 7. Customer-facing summary

> The first paid subscription includes a 14-day fair-use refund guarantee. A
> full refund is available when no more than two non-failed audit jobs have been
> accepted and no evidence-pack review has started. Acceptance of a third
> non-failed job ends eligibility. Cancellation stops future renewal; access
> continues through the end of the paid period. Jobs that fail because of an ICS
> system error do not count toward the limit and restore the used quota.

## 中文政策

### 1. 首次购买退款保障

首次付费订阅包含 14 天公平使用退款保障。同时满足以下条件时，可申请全额退款：

1. 退款申请在首次购买后 14 天内提出；
2. 服务最多已接受两个未因系统失败而终止的审计任务；
3. 尚未开始证据包审查。

接受第三个非失败审计任务后，退款资格终止。证据包开始处理同样导致退款资格
终止。

### 2. “非失败审计任务”的认定

当服务为用户预留额度并接受任务处理时，该任务即计入数量。任务处于排队、运行、
完成或随后被用户取消状态，均仍应计入。

因 ICS 系统错误而失败的任务不计入两个任务的上限，其占用额度应恢复。

### 3. 取消订阅

用户可随时通过 Gumroad 取消下一期续费。取消仅停止下一期续费；除非账户因滥用、
安全或法律原因另行被暂停，已付账单周期内的托管访问权应继续有效。

取消订阅不等于申请退款。退款应依据本政策或适用的强制性法律判断。

### 4. 证据包与专业服务

证据包一旦开始处理，即不可按本政策退款，因为它包含上传材料、哈希核验和人工
确认流程。

定制审计、培训、系统集成、法律相邻审查及其他专业服务，可按另行签署的书面
里程碑、验收标准、取消条款和退款条款执行。

### 5. 服务故障

因 ICS 系统错误而失败的审计，客户重试时不重复扣减额度。对于重复故障，即使已经
超过普通公平使用门槛，也应根据情况提供服务抵扣或退款。

### 6. 强制性权利

本政策不排除适用消费者法律不允许 ICS-TEC 排除的退款、取消、符合性、撤回或
其他权利。强制性法律提供更强权利时，以法律为准。

### 7. 对客户的简要说明

> 首次付费订阅包含 14 天公平使用退款保障。服务最多接受两个未因系统失败而终止
> 的审计任务，并且尚未开始证据包审查时，可申请全额退款。接受第三个非失败任务
> 后，退款资格终止。取消订阅仅停止下一期续费，已付周期内仍可使用服务。因 ICS
> 系统错误而失败的任务不计入上限，并自动恢复已占用额度。

## Operator procedure

Before acting, record the provider request identifier and preserve the refund
receipt.

Check eligibility by calling GET /v1/admin/organizations/{organization_id}/refund-eligibility with the X-ESG-Admin-Token header.

Approve a refund only when the result says eligible: true. The ordinary fair-use test does not override mandatory consumer rights.

After the provider confirms the refund, deactivate hosted access by submitting POST /v1/admin/organizations/{organization_id}/deactivate with the body {"reason": "refund"}.

Keep the audit metadata needed to evidence the decision. Do not retain customer documents beyond the ordinary retention period solely for refund administration.

If the automated result is ineligible, record the reason and review service failure, duplicate charge, legal obligation or goodwill separately.

## Provider configuration

- Gumroad refund period: 14 days.
- Product text: use the customer-facing summary above.
- Support address: `members@ics-studies.org`.
- Subscription cancellation: stop future renewal; do not promise immediate termination of the current paid period.

## Scope boundary

CRE-OS is an open technical foundation, DS-EOS is an institutional pilot product
and FCP-Stack is an open protocol. This retail subscription refund policy does
not apply to those products unless a separately signed offer expressly says so.

## Change history

| Version | Date | Change |
|---|---|---|
| 1.0.0 | 2026-11-27 | Replaced the 30-day unconditional refund with a 14-day, two-job fair-use guarantee; clarified cancellation at paid-period end and system-failure quota restoration |
