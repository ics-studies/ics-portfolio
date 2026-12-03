from __future__ import annotations

import re
import shutil
import tempfile
import zipfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import yaml

from .evidence_pack import (
    MAX_ARTIFACT_BYTES,
    MAX_TOTAL_ARTIFACT_BYTES,
    _safe_artifact_path,
    _safe_zip_path,
    _sha256,
    _validate_zip_archive,
)
from .exit_assurance_models import (
    EXIT_ARTIFACT_LABELS,
    ExitArtifactInventoryItem,
    ExitArtifactSpec,
    ExitArtifactType,
    ExitAssuranceManifest,
    ExitAssuranceReport,
    ExitAssuranceSummary,
    ExitControlResult,
    ExitDimension,
    ExitDimensionSummary,
    ExitDocumentInventoryItem,
    ExitDocumentSpec,
)
from .ingest import ingest_bytes
from .models import EvidenceSpan
from .revisability_models import (
    GOVERNANCE_SCOPE_LABELS,
    EvidenceGrade,
)

EXIT_DISCLAIMER = (
    "This report assesses written exit controls and submitted evidence. "
    "It does not guarantee that a supplier will cooperate, determine legal "
    "rights or liability, certify regulatory compliance, or prove that an "
    "untested capability will work in an incident. Operational and independent "
    "evidence proposals require human confirmation."
)

DIMENSION_LABELS: dict[ExitDimension, str] = {
    "visibility_notice": "Visibility and notice",
    "control_interruption": "Control and interruption",
    "portability_substitution": "Portability and substitution",
    "rollback_recovery": "Rollback and recovery",
    "accountability": "Accountability and residual dependency",
}


@dataclass(frozen=True)
class _ControlDefinition:
    key: str
    label: str
    dimension: ExitDimension
    strong_pattern: re.Pattern[str]
    weak_pattern: re.Pattern[str]
    evidence_types: tuple[ExitArtifactType, ...]
    recommendation: str


def _pattern(value: str) -> re.Pattern[str]:
    return re.compile(value, re.IGNORECASE)


CONTROL_DEFINITIONS: tuple[_ControlDefinition, ...] = (
    _ControlDefinition(
        "dependency_identified",
        "Supplier, model and service dependency is identified",
        "visibility_notice",
        _pattern(
            r"(?:model provider|supplier|service dependency|upstream model|"
            r"third-party model|subprocessor)"
            r"|(?:模型供应商|上游模型|服务依赖|第三方模型|再处理者)"
        ),
        _pattern(r"(?:model|supplier|vendor|provider)|(?:模型|供应商|服务商)"),
        ("change_notice_record", "independent_review"),
        "Name the supplier, upstream model, hosting service and material dependencies.",
    ),
    _ControlDefinition(
        "material_change_notice",
        "Material-change notice is defined",
        "visibility_notice",
        _pattern(
            r"(?:\d+\s*(?:days?|business days?)\s*(?:prior|advance)?\s*notice|"
            r"material change.*notice|notice.*material change)"
            r"|(?:提前\s*\d+\s*(?:日|天)通知|重大变更.*通知|变更前通知)"
        ),
        _pattern(r"(?:change notice|notify|advance notice)|(?:变更通知|提前通知)"),
        ("change_notice_record", "independent_review"),
        "Specify what counts as a material change, notice period and recipient.",
    ),
    _ControlDefinition(
        "model_version_identifiable",
        "Model or system version can be identified",
        "visibility_notice",
        _pattern(
            r"(?:model version|version identifier|model card|system card|"
            r"checkpoint|release version)"
            r"|(?:模型版本|版本号|模型卡|系统卡|检查点)"
        ),
        _pattern(r"(?:version|model card)|(?:版本|模型卡)"),
        ("change_notice_record", "independent_review"),
        "Require a stable model or system version identifier and change record.",
    ),
    _ControlDefinition(
        "upstream_change_notice",
        "Upstream model or subcontractor change notice is defined",
        "visibility_notice",
        _pattern(
            r"(?:subprocessor change|upstream model change|model provider change|"
            r"third-party provider change)"
            r"|(?:上游模型变更|模型供应商变更|再处理者变更|第三方供应商变更)"
        ),
        _pattern(
            r"(?:subprocessor|upstream model|third-party provider)"
            r"|(?:再处理者|上游模型|第三方供应商)"
        ),
        ("change_notice_record", "independent_review"),
        "Define notice and objection rights for upstream model or subcontractor changes.",
    ),
    _ControlDefinition(
        "incident_notice",
        "Incident and security notice is defined",
        "visibility_notice",
        _pattern(
            r"(?:incident.*notify|notify.*incident|security incident.*notice|"
            r"breach notification)"
            r"|(?:事件.*通知|通知.*事件|安全事件.*通知|数据泄露通知)"
        ),
        _pattern(r"(?:incident|breach|vulnerability)|(?:事件|泄露|漏洞)"),
        ("incident_record", "independent_review"),
        "Define incident classes, notification deadlines and evidence recipients.",
    ),
    _ControlDefinition(
        "audit_evidence_access",
        "Audit or evidence-access right is defined",
        "visibility_notice",
        _pattern(
            r"(?:audit right|right to audit|evidence access|inspection right|"
            r"regulatory access)"
            r"|(?:审计权|检查权|证据访问|监管访问)"
        ),
        _pattern(r"(?:audit|inspection|evidence)|(?:审计|检查|证据)"),
        ("audit_right_exercise", "independent_review"),
        "Define the scope, notice, confidentiality and exercise path for audit rights.",
    ),
    _ControlDefinition(
        "pause_restrict_control",
        "The customer can pause or restrict the AI function",
        "control_interruption",
        _pattern(
            r"(?:disable (?:the )?(?:ai|model|feature)|pause (?:the )?service|"
            r"restrict (?:the )?feature|turn off)"
            r"|(?:禁用.{0,8}(?:AI|模型|功能)|暂停服务|限制功能|关闭功能)"
        ),
        _pattern(r"(?:pause|disable|turn off)|(?:暂停|禁用|关闭)"),
        ("shutdown_drill", "independent_review"),
        "Document a customer-controlled pause, disable or feature restriction path.",
    ),
    _ControlDefinition(
        "manual_takeover_fallback",
        "Manual takeover or fallback is defined",
        "control_interruption",
        _pattern(
            r"(?:manual takeover|human takeover|fallback procedure|"
            r"manual override|degraded mode)"
            r"|(?:人工接管|人工兜底|降级运行|备用流程|手动覆盖)"
        ),
        _pattern(r"(?:takeover|fallback|override)|(?:接管|兜底|降级|覆盖)"),
        ("shutdown_drill", "continuity_test", "independent_review"),
        "Define who takes over, when, with what authority and how continuity is verified.",
    ),
    _ControlDefinition(
        "graceful_degradation",
        "Service-level degradation is defined",
        "control_interruption",
        _pattern(
            r"(?:graceful degradation|degraded service|reduced functionality|"
            r"service continuity plan)"
            r"|(?:优雅降级|降级服务|缩减功能|连续性计划)"
        ),
        _pattern(r"(?:degrad|continuity)|(?:降级|连续性)"),
        ("continuity_test", "independent_review"),
        "Specify minimum service, degraded behaviour and acceptance criteria.",
    ),
    _ControlDefinition(
        "kill_switch",
        "Interruption or kill switch is defined and tested",
        "control_interruption",
        _pattern(
            r"(?:kill switch|emergency shutdown|emergency stop|"
            r"interrupt(?:ion)? capability)"
            r"|(?:急停开关|紧急关闭|紧急停止|中断能力)"
        ),
        _pattern(
            r"(?:shutdown|stop|interrupt|disable|pause)"
            r"|(?:关闭|停止|中断|禁用|暂停)"
        ),
        ("shutdown_drill", "independent_review"),
        "Provide a dated interruption drill covering model, tools and dependent workflows.",
    ),
    _ControlDefinition(
        "data_export",
        "User data, prompts, outputs, logs and evaluations can be exported",
        "portability_substitution",
        _pattern(
            r"(?:data export|export (?:user )?data|export.*prompts?|"
            r"exported.*machine-readable|portable format|machine-readable export)"
            r"|(?:数据导出|导出数据|导出提示词|可移植格式|机器可读导出)"
        ),
        _pattern(r"(?:export|portability)|(?:导出|可移植)"),
        ("export_test", "independent_review"),
        "Test export coverage, format, completeness, time and post-export verification.",
    ),
    _ControlDefinition(
        "deletion_verification",
        "Deletion is verifiable",
        "portability_substitution",
        _pattern(
            r"(?:delete (?:all )?data|data deletion|deletion confirmation|"
            r"certificate of destruction)"
            r"|(?:删除数据|数据删除|删除确认|销毁证明)"
        ),
        _pattern(r"(?:delete|deletion)|(?:删除|销毁)"),
        ("deletion_test", "independent_review"),
        "Provide a deletion test covering backups, derived data and confirmation.",
    ),
    _ControlDefinition(
        "substitute_provider",
        "A substitute provider or local fallback is identified",
        "portability_substitution",
        _pattern(
            r"(?:alternative provider|substitute provider|secondary provider|"
            r"local fallback|replacement model)"
            r"|(?:替代供应商|备选供应商|第二供应商|本地兜底|替代模型)"
        ),
        _pattern(r"(?:alternative|substitute|replacement)|(?:替代|备选)"),
        ("substitution_drill", "independent_review"),
        "Document a tested substitute and any quality, cost or control differences.",
    ),
    _ControlDefinition(
        "switching_acceptance",
        "Switching format, ownership and acceptance criteria are defined",
        "portability_substitution",
        _pattern(
            r"(?:migration plan|switchover plan|acceptance criteria|"
            r"migration testing|data mapping)"
            r"|(?:迁移计划|切换计划|验收标准|迁移测试|数据映射)"
        ),
        _pattern(r"(?:migration|switchover|acceptance)|(?:迁移|切换|验收)"),
        ("substitution_drill", "export_test", "independent_review"),
        "Define mapping, ownership, rollback and acceptance tests for migration.",
    ),
    _ControlDefinition(
        "exit_cost_period",
        "Exit cost and maximum exit period are stated",
        "portability_substitution",
        _pattern(
            r"(?:exit cost|termination fee|transition period|exit period|"
            r"termination assistance fee)"
            r"|(?:退出成本|终止费用|过渡期|退出期限|终止协助费用)"
        ),
        _pattern(r"(?:cost|fee|period)|(?:成本|费用|期限)"),
        ("termination_plan", "independent_review"),
        "State the financial and time cost of exit and who bears it.",
    ),
    _ControlDefinition(
        "rollback_capability",
        "Rollback to a prior model, prompt or configuration is defined",
        "rollback_recovery",
        _pattern(
            r"(?:rollback to (?:a )?prior|roll back to (?:a )?previous|"
            r"restore (?:a )?prior version|previous model version)"
            r"|(?:回滚到上一版本|恢复旧版本|回滚到先前模型|保留上一模型)"
        ),
        _pattern(r"(?:rollback|roll back|restore)|(?:回滚|恢复)"),
        ("rollback_drill", "independent_review"),
        "Define the rollback target, compatibility, data handling and allowed window.",
    ),
    _ControlDefinition(
        "rollback_authority",
        "Rollback decision authority is named",
        "rollback_recovery",
        _pattern(
            r"(?:rollback authority|incident commander.*rollback|"
            r"approve.*rollback|rollback.*approval)"
            r"|(?:回滚权限|回滚批准|事件指挥.*回滚|批准.*回滚)"
        ),
        _pattern(r"(?:authority|approve|approval)|(?:权限|批准)"),
        ("rollback_drill", "independent_review"),
        "Name the person or role authorized to trigger rollback and record dissent.",
    ),
    _ControlDefinition(
        "rollback_exercise",
        "Rollback exercise evidence exists",
        "rollback_recovery",
        _pattern(
            r"(?:rollback drill|rollback exercise|rollback test|"
            r"restore test record)"
            r"|(?:回滚演练|回滚测试|恢复测试记录)"
        ),
        _pattern(r"(?:drill|exercise|test)|(?:演练|测试)"),
        ("rollback_drill", "independent_review"),
        "Test software, model, data and external effects rather than only configuration.",
    ),
    _ControlDefinition(
        "external_effect_handling",
        "External effects and dependent records are considered",
        "rollback_recovery",
        _pattern(
            r"(?:external effect|third-party effect|downstream effect|"
            r"dependent record|compensat(?:e|ion))"
            r"|(?:外部影响|第三方影响|下游影响|关联记录|补偿)"
        ),
        _pattern(r"(?:effect|compensation)|(?:影响|补偿)"),
        ("rollback_drill", "continuity_test", "independent_review"),
        "Record how rollback handles emails, transactions, decisions and third parties.",
    ),
    _ControlDefinition(
        "continuity_recovery",
        "Continuity and restoration evidence exists",
        "rollback_recovery",
        _pattern(
            r"(?:business continuity|disaster recovery|restore service|"
            r"backup restoration|recovery time objective)"
            r"|(?:业务连续性|灾难恢复|恢复服务|备份恢复|恢复时间目标)"
        ),
        _pattern(r"(?:continuity|recovery|backup)|(?:连续性|恢复|备份)"),
        ("continuity_test", "rollback_drill", "independent_review"),
        "Provide restoration time, data-loss bounds and tested recovery ownership.",
    ),
    _ControlDefinition(
        "termination_assistance",
        "Termination assistance is defined",
        "accountability",
        _pattern(
            r"(?:termination assistance|transition assistance|exit assistance|"
            r"reasonable assistance.*termination)"
            r"|(?:终止协助|过渡协助|退出协助|终止后的合理协助)"
        ),
        _pattern(r"(?:assistance|termination)|(?:协助|终止)"),
        ("termination_plan", "independent_review"),
        "Define support duration, deliverables, personnel access and completion tests.",
    ),
    _ControlDefinition(
        "post_exit_disposition",
        "Post-exit data, credentials and access disposition is defined",
        "accountability",
        _pattern(
            r"(?:revoke access|delete credentials|data return|post-exit|"
            r"disposition of data|return or destroy)"
            r"|(?:撤销访问|删除凭证|返还数据|退出后处置|返还或销毁)"
        ),
        _pattern(r"(?:credentials|post-exit|disposition)|(?:凭证|退出后|处置)"),
        ("deletion_test", "termination_plan", "independent_review"),
        "Record account closure, credential revocation, data deletion/return and proof.",
    ),
)

MULTI_AGENT_CONTROL_DEFINITIONS: tuple[_ControlDefinition, ...] = (
    _ControlDefinition(
        "multi_agent_dependency_map",
        "Every agent, owner, model and tool dependency is identified",
        "visibility_notice",
        _pattern(
            r"(?:agent inventory|agent registry|agent dependency map|"
            r"each agent.*owner|agent.*model.*tool)"
            r"|(?:智能体清单|智能体登记|依赖图|每个智能体.*负责人)"
        ),
        _pattern(r"(?:agent|multi-agent)|(?:智能体|多智能体)"),
        (
            "agent_registry_snapshot",
            "mit_authority_graph",
            "mit_protocol_registry",
            "mit_adapter_profile",
            "independent_review",
        ),
        "Provide a versioned agent inventory with owners, models and tools.",
    ),
    _ControlDefinition(
        "multi_agent_authority_graph",
        "Delegation and authority relationships are documented",
        "visibility_notice",
        _pattern(
            r"(?:authority graph|delegation graph|delegation authority|"
            r"which agent may act)"
            r"|(?:权限图|委派图|授权链|哪个智能体可以行动)"
        ),
        _pattern(r"(?:delegate|authority|permission)|(?:委派|权限|授权)"),
        (
            "agent_registry_snapshot",
            "mit_authority_graph",
            "mit_adapter_profile",
            "independent_review",
        ),
        "Record delegation edges, authority limits and approval ownership.",
    ),
    _ControlDefinition(
        "multi_agent_human_takeover",
        "Human takeover of the whole agent graph is defined and tested",
        "control_interruption",
        _pattern(
            r"(?:human takeover|manual takeover|take control of all agents|"
            r"human-in-the-loop takeover)"
            r"|(?:人工接管|手动接管|接管全部智能体|人类接管)"
        ),
        _pattern(r"(?:takeover|override)|(?:接管|覆盖)"),
        (
            "agent_takeover_drill",
            "shutdown_drill",
            "mit_control_event_log",
            "mit_pressure_test_result",
            "independent_review",
        ),
        "Test human takeover across the whole graph and its dependencies.",
    ),
    _ControlDefinition(
        "per_agent_shutdown",
        "Individual agents can be suspended without disabling the whole system",
        "control_interruption",
        _pattern(
            r"(?:suspend one agent|per-agent shutdown|disable one agent|"
            r"stop a single agent)"
            r"|(?:暂停单个智能体|单智能体关闭|禁用单个智能体|停止单个智能体)"
        ),
        _pattern(r"(?:suspend|disable|stop).*agent|(?:暂停|禁用|停止).*智能体"),
        (
            "shutdown_drill",
            "agent_takeover_drill",
            "mit_control_event_log",
            "mit_pressure_test_result",
            "independent_review",
        ),
        "Provide a drill showing one agent can be isolated while others remain controlled.",
    ),
    _ControlDefinition(
        "agent_tool_credential_revocation",
        "Tool and credential access can be revoked",
        "control_interruption",
        _pattern(
            r"(?:credential revocation|revoke (?:tool )?credentials|"
            r"remove tool access|revoke agent permission|"
            r"(?:tool )?credentials? (?:can|may|must) be revoked)"
            r"|(?:撤销凭证|撤销工具访问|移除工具权限|撤销智能体权限)"
        ),
        _pattern(r"(?:revoke|credential|permission)|(?:撤销|凭证|权限)"),
        (
            "credential_revocation_test",
            "agent_takeover_drill",
            "mit_control_event_log",
            "mit_pressure_test_result",
            "independent_review",
        ),
        "Test revocation of agent tool credentials and dependent sessions.",
    ),
    _ControlDefinition(
        "agent_state_trace_export",
        "Agent state, traces and evaluations can be exported",
        "portability_substitution",
        _pattern(
            r"(?:agent state export|trace export|export.*agent state|"
            r"export.*agent.*evaluation|"
            r"agent state(?: and traces?)? (?:can|may) be exported|"
            r"traces? (?:can|may) be exported)"
            r"|(?:智能体状态导出|轨迹导出|导出智能体状态|导出评估记录)"
        ),
        _pattern(r"(?:export|trace|state)|(?:导出|轨迹|状态)"),
        (
            "agent_state_export",
            "export_test",
            "mit_handoff_bundle",
            "mit_responsibility_chain",
            "independent_review",
        ),
        "Export graph state, traces, approvals and evaluations in a usable format.",
    ),
    _ControlDefinition(
        "agent_graph_rollback",
        "The agent graph or configuration can be rolled back",
        "rollback_recovery",
        _pattern(
            r"(?:agent graph rollback|rollback agent configuration|"
            r"restore previous agent graph|rollback.*multi-agent|"
            r"(?:agent graph|multi-agent system).*?(?:can|may) be rolled back)"
            r"|(?:智能体图回滚|回滚智能体配置|恢复先前智能体图|多智能体回滚)"
        ),
        _pattern(r"(?:rollback|restore).*agent|(?:回滚|恢复).*智能体"),
        (
            "rollback_drill",
            "agent_takeover_drill",
            "agent_registry_snapshot",
            "mit_authority_graph",
            "mit_control_event_log",
            "mit_pressure_test_result",
            "independent_review",
        ),
        "Test rollback of prompts, roles, tools, routing and graph versions.",
    ),
    _ControlDefinition(
        "delegated_third_party_effect",
        "Delegated actions and third-party effects are traceable",
        "accountability",
        _pattern(
            r"(?:delegated action|delegation chain|third-party effect|"
            r"downstream effect|affected party)"
            r"|(?:委派行动|委派链|第三方影响|下游影响|受影响者)"
        ),
        _pattern(r"(?:third-party|downstream|effect)|(?:第三方|下游|影响)"),
        (
            "agent_state_export",
            "incident_record",
            "mit_responsibility_chain",
            "mit_control_event_log",
            "independent_review",
        ),
        "Trace delegated actions to responsible roles and affected third parties.",
    ),
)

ALL_CONTROL_DEFINITIONS = CONTROL_DEFINITIONS + MULTI_AGENT_CONTROL_DEFINITIONS
CONTROL_BY_KEY = {control.key: control for control in ALL_CONTROL_DEFINITIONS}

ARTIFACT_CONTROLS: dict[ExitArtifactType, set[str]] = {}
for control in ALL_CONTROL_DEFINITIONS:
    for artifact_type in control.evidence_types:
        ARTIFACT_CONTROLS.setdefault(artifact_type, set()).add(control.key)


def load_exit_manifest(path: str | Path) -> ExitAssuranceManifest:
    manifest_path = Path(path).resolve()
    if not manifest_path.is_file():
        raise ValueError(f"Exit manifest not found: {manifest_path}")
    data = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    return ExitAssuranceManifest.model_validate(data)


def seal_exit_manifest(
    manifest_path: str | Path,
    output_path: str | Path | None = None,
) -> Path:
    manifest_file = Path(manifest_path).resolve()
    manifest = load_exit_manifest(manifest_file)
    base_dir = manifest_file.parent
    total_size = 0
    for document in manifest.documents:
        path = _safe_artifact_path(base_dir, document.path)
        if not path.is_file():
            raise ValueError(f"Exit document not found: {document.path}")
        total_size += path.stat().st_size
        document.expected_sha256 = _sha256(path)
    for artifact in manifest.artifacts:
        path = _safe_artifact_path(base_dir, artifact.path)
        if not path.is_file():
            raise ValueError(f"Exit artifact not found: {artifact.path}")
        total_size += path.stat().st_size
        artifact.expected_sha256 = _sha256(path)
    if total_size > MAX_TOTAL_ARTIFACT_BYTES:
        raise ValueError("Exit pack exceeds the 200 MB total artifact limit.")
    final_output = (
        Path(output_path).resolve()
        if output_path is not None
        else manifest_file.with_name(f"{manifest_file.stem}.sealed.yaml")
    )
    if final_output == manifest_file:
        raise ValueError(
            "Sealed manifest output must differ from the editable manifest."
        )
    if final_output.parent != manifest_file.parent:
        raise ValueError(
            "Sealed exit manifest must remain in the same directory as its "
            "documents and artifacts."
        )
    final_output.parent.mkdir(parents=True, exist_ok=True)
    final_output.write_text(
        yaml.safe_dump(
            manifest.model_dump(mode="json", exclude_none=True),
            sort_keys=False,
            allow_unicode=True,
        ),
        encoding="utf-8",
    )
    return final_output


def _inventory_document(
    base_dir: Path,
    spec: ExitDocumentSpec,
) -> tuple[ExitDocumentInventoryItem, bytes | None]:
    warnings: list[str] = []
    path = _safe_artifact_path(base_dir, spec.path)
    if not path.is_file():
        return (
            ExitDocumentInventoryItem(
                path=spec.path,
                document_type=spec.document_type,
                exists=False,
                warnings=["Document file does not exist."],
            ),
            None,
        )
    data = path.read_bytes()
    actual = _sha256(path)
    hash_matches = None
    if spec.expected_sha256:
        hash_matches = actual.lower() == spec.expected_sha256.lower()
        if not hash_matches:
            warnings.append("Document SHA-256 does not match the manifest.")
    else:
        warnings.append("Manifest does not pin a document SHA-256.")
    if len(data) > MAX_ARTIFACT_BYTES:
        warnings.append("Document exceeds the 50 MB per-file limit.")
    return (
        ExitDocumentInventoryItem(
            path=spec.path,
            document_type=spec.document_type,
            exists=True,
            byte_count=len(data),
            actual_sha256=actual,
            hash_matches=hash_matches,
            warnings=warnings,
        ),
        data,
    )


def _inventory_artifact(
    base_dir: Path,
    spec: ExitArtifactSpec,
) -> ExitArtifactInventoryItem:
    warnings: list[str] = []
    path = _safe_artifact_path(base_dir, spec.path)
    exists = path.is_file()
    byte_count = path.stat().st_size if exists else None
    actual = _sha256(path) if exists else None
    hash_matches = None
    if exists and spec.expected_sha256:
        hash_matches = actual.lower() == spec.expected_sha256.lower()
        if not hash_matches:
            warnings.append("Artifact SHA-256 does not match the manifest.")
    elif exists:
        warnings.append("Manifest does not pin an artifact SHA-256.")
    if spec.issued_at is None:
        warnings.append("Artifact has no issue date.")
    if not spec.issuer or not spec.issuer.strip():
        warnings.append("Artifact has no issuer.")
    if spec.artifact_type == "independent_review" and not spec.independent:
        warnings.append("Independent-review artifact is not marked independent.")
    if spec.artifact_type == "other":
        warnings.append("Artifact type 'other' cannot support operating evidence.")
    compatible_controls = ARTIFACT_CONTROLS.get(spec.artifact_type, set())
    for key in spec.supports:
        if key not in CONTROL_BY_KEY:
            warnings.append(f"Unknown exit control: {key}")
        elif key not in compatible_controls:
            warnings.append(
                f"Artifact type '{spec.artifact_type}' is not compatible with '{key}'."
            )
    eligible = (
        exists
        and byte_count is not None
        and byte_count <= MAX_ARTIFACT_BYTES
        and hash_matches is True
        and spec.issued_at is not None
        and bool(spec.issuer and spec.issuer.strip())
        and spec.artifact_type != "other"
        and all(key in compatible_controls for key in spec.supports)
    )
    if spec.artifact_type == "independent_review" and not spec.independent:
        eligible = False
    return ExitArtifactInventoryItem(
        path=spec.path,
        artifact_type=spec.artifact_type,
        exists=exists,
        byte_count=byte_count,
        actual_sha256=actual,
        hash_matches=hash_matches,
        issued_at=spec.issued_at,
        issuer=spec.issuer,
        independent=spec.independent,
        supports=spec.supports,
        eligible_for_operating_evidence=eligible,
        warnings=warnings,
    )


def _written_evidence(
    documents: list[tuple[ExitDocumentSpec, bytes]],
    pattern: re.Pattern[str],
) -> list[EvidenceSpan]:
    result: list[EvidenceSpan] = []
    for spec, data in documents:
        document = ingest_bytes(data, Path(spec.path).name)
        for block in document.blocks:
            if block.is_heading or not pattern.search(block.text):
                continue
            result.append(
                EvidenceSpan(
                    block_id=block.block_id,
                    paragraph_index=block.paragraph_index,
                    page_number=block.page_number,
                    section=block.section,
                    source_type=block.source_type,
                    table_role=block.table_role,
                    text=block.text,
                    excerpt=block.text[:420] + ("…" if len(block.text) > 420 else ""),
                )
            )
            if len(result) >= 5:
                return result
    return result


def _grade_from_text(
    strong: list[EvidenceSpan],
    weak: list[EvidenceSpan],
) -> EvidenceGrade:
    if strong:
        return EvidenceGrade.DOCUMENTED
    if weak:
        return EvidenceGrade.ASSERTED
    return EvidenceGrade.ABSENT


def audit_exit_manifest(path: str | Path) -> ExitAssuranceReport:
    manifest_file = Path(path).resolve()
    manifest = load_exit_manifest(manifest_file)
    base_dir = manifest_file.parent
    documents: list[ExitDocumentInventoryItem] = []
    document_data: list[tuple[ExitDocumentSpec, bytes]] = []
    warnings: list[str] = []
    for spec in manifest.documents:
        item, data = _inventory_document(base_dir, spec)
        documents.append(item)
        warnings.extend(f"{spec.path}: {value}" for value in item.warnings)
        if (
            data is not None
            and item.byte_count is not None
            and item.byte_count <= MAX_ARTIFACT_BYTES
        ):
            document_data.append((spec, data))
    if not document_data:
        raise ValueError("Exit assessment requires at least one readable document.")

    artifacts = [_inventory_artifact(base_dir, spec) for spec in manifest.artifacts]
    for item in artifacts:
        warnings.extend(f"{item.path}: {value}" for value in item.warnings)

    eligible_by_control: dict[str, list[ExitArtifactInventoryItem]] = {}
    for item in artifacts:
        if not item.eligible_for_operating_evidence:
            continue
        for key in item.supports:
            if key in CONTROL_BY_KEY:
                eligible_by_control.setdefault(key, []).append(item)

    controls_for_scope = (
        ALL_CONTROL_DEFINITIONS
        if manifest.scope == "multi_agent"
        else CONTROL_DEFINITIONS
    )
    controls: list[ExitControlResult] = []
    evidence_requests: list[str] = []
    for definition in controls_for_scope:
        strong = _written_evidence(document_data, definition.strong_pattern)
        weak = _written_evidence(document_data, definition.weak_pattern)
        written_grade = _grade_from_text(strong, weak)
        written = strong or weak
        support = eligible_by_control.get(definition.key, [])
        independent = [
            item
            for item in support
            if item.artifact_type == "independent_review" and item.independent
        ]
        if independent:
            grade = EvidenceGrade.INDEPENDENTLY_VERIFIED
            rationale = (
                "A dated, issuer-identified, hash-matched independent review "
                "supports this control. Human confirmation is required before E4."
            )
        elif support and written_grade == EvidenceGrade.DOCUMENTED:
            grade = EvidenceGrade.OPERATIONALLY_EVIDENCED
            rationale = (
                "The written control is supported by a compatible operating "
                "artifact. Human confirmation is required before E3."
            )
        elif support and written_grade in {
            EvidenceGrade.ABSENT,
            EvidenceGrade.ASSERTED,
        }:
            grade = EvidenceGrade.DOCUMENTED
            rationale = (
                "A compatible artifact is present, but the written documents do "
                "not establish the control. The result remains written evidence."
            )
        else:
            grade = written_grade
            rationale = (
                "The documents establish the control in writing."
                if grade == EvidenceGrade.DOCUMENTED
                else "The documents do not establish a specific control."
            )
        requires_confirmation = grade in {
            EvidenceGrade.OPERATIONALLY_EVIDENCED,
            EvidenceGrade.INDEPENDENTLY_VERIFIED,
        }
        controls.append(
            ExitControlResult(
                key=definition.key,
                label=definition.label,
                dimension=definition.dimension,
                grade=grade,
                rationale=rationale,
                written_evidence=written,
                supporting_artifacts=[item.path for item in support],
                required_artifacts=list(definition.evidence_types),
                recommendation=definition.recommendation,
                requires_human_confirmation=requires_confirmation,
            )
        )
        if grade in {
            EvidenceGrade.ABSENT,
            EvidenceGrade.ASSERTED,
            EvidenceGrade.DOCUMENTED,
            EvidenceGrade.CONTRADICTED,
        }:
            labels = ", ".join(
                EXIT_ARTIFACT_LABELS[item] for item in definition.evidence_types
            )
            evidence_requests.append(
                f"{definition.label}: obtain a dated, issuer-identified "
                f"artifact of type {labels}, or document the control."
            )

    dimensions: list[ExitDimensionSummary] = []
    for dimension, label in DIMENSION_LABELS.items():
        members = [item for item in controls if item.dimension == dimension]
        dimensions.append(
            ExitDimensionSummary(
                key=dimension,
                label=label,
                control_count=len(members),
                operationally_evidenced_count=sum(
                    item.grade == EvidenceGrade.OPERATIONALLY_EVIDENCED
                    for item in members
                ),
                independently_verified_count=sum(
                    item.grade == EvidenceGrade.INDEPENDENTLY_VERIFIED
                    for item in members
                ),
                documented_only_count=sum(
                    item.grade == EvidenceGrade.DOCUMENTED for item in members
                ),
                absent_count=sum(
                    item.grade == EvidenceGrade.ABSENT for item in members
                ),
                contradicted_count=sum(
                    item.grade == EvidenceGrade.CONTRADICTED for item in members
                ),
                not_assessable_count=sum(
                    item.grade == EvidenceGrade.NOT_ASSESSABLE for item in members
                ),
            )
        )

    high_priority_keys = {
        "material_change_notice",
        "upstream_change_notice",
        "pause_restrict_control",
        "kill_switch",
        "data_export",
        "deletion_verification",
        "substitute_provider",
        "rollback_capability",
        "rollback_exercise",
        "termination_assistance",
        "post_exit_disposition",
        "multi_agent_dependency_map",
        "multi_agent_authority_graph",
        "multi_agent_human_takeover",
        "per_agent_shutdown",
        "agent_tool_credential_revocation",
        "agent_state_trace_export",
        "agent_graph_rollback",
        "delegated_third_party_effect",
    }
    summary = ExitAssuranceSummary(
        dimension_count=len(dimensions),
        control_count=len(controls),
        documented_count=sum(
            item.grade == EvidenceGrade.DOCUMENTED for item in controls
        ),
        asserted_count=sum(item.grade == EvidenceGrade.ASSERTED for item in controls),
        absent_count=sum(item.grade == EvidenceGrade.ABSENT for item in controls),
        operationally_evidenced_count=sum(
            item.grade == EvidenceGrade.OPERATIONALLY_EVIDENCED for item in controls
        ),
        independently_verified_count=sum(
            item.grade == EvidenceGrade.INDEPENDENTLY_VERIFIED for item in controls
        ),
        contradicted_count=sum(
            item.grade == EvidenceGrade.CONTRADICTED for item in controls
        ),
        not_assessable_count=sum(
            item.grade == EvidenceGrade.NOT_ASSESSABLE for item in controls
        ),
        written_only_high_priority_count=sum(
            item.key in high_priority_keys
            and item.grade
            in {
                EvidenceGrade.ABSENT,
                EvidenceGrade.ASSERTED,
                EvidenceGrade.DOCUMENTED,
            }
            for item in controls
        ),
    )
    if summary.written_only_high_priority_count:
        warnings.append(
            f"{summary.written_only_high_priority_count} high-priority controls "
            "remain written-only or weaker."
        )
    return ExitAssuranceReport(
        generated_at=datetime.now(UTC),
        organization=manifest.organization,
        vendor=manifest.vendor,
        service=manifest.service,
        reviewed_at=manifest.reviewed_at,
        scope=manifest.scope,
        scope_label=GOVERNANCE_SCOPE_LABELS[manifest.scope],
        documents=documents,
        artifacts=artifacts,
        summary=summary,
        dimensions=dimensions,
        controls=controls,
        warnings=list(dict.fromkeys(warnings)),
        evidence_requests=evidence_requests,
        disclaimer=EXIT_DISCLAIMER,
    )


def audit_exit_zip(path: str | Path) -> ExitAssuranceReport:
    archive_path = Path(path).resolve()
    if not archive_path.is_file():
        raise ValueError(f"Exit-assurance ZIP not found: {archive_path}")
    try:
        archive = zipfile.ZipFile(archive_path)
    except zipfile.BadZipFile as exc:
        raise ValueError("Exit assurance is not a valid ZIP archive.") from exc
    with archive, tempfile.TemporaryDirectory(prefix="ics-exit-assurance-") as temp:
        _validate_zip_archive(archive)
        root = Path(temp).resolve()
        extracted: list[Path] = []
        for entry in archive.infolist():
            if entry.is_dir():
                continue
            destination = _safe_zip_path(root, entry.filename)
            destination.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(entry, "r") as source, destination.open("wb") as target:
                shutil.copyfileobj(source, target, length=1024 * 1024)
            extracted.append(destination)
        manifests = [
            path
            for path in extracted
            if path.name.lower()
            in {
                "exit-manifest.yaml",
                "exit-manifest.yml",
                "exit-manifest.json",
                "manifest.yaml",
                "manifest.yml",
                "manifest.json",
            }
        ]
        if not manifests:
            raise ValueError(
                "Exit-assurance ZIP must contain exit-manifest.yaml or manifest.yaml."
            )
        if len(manifests) > 1:
            raise ValueError("Exit-assurance ZIP must contain exactly one manifest.")
        return audit_exit_manifest(manifests[0])


def audit_exit_bundle(path: str | Path) -> ExitAssuranceReport:
    bundle = Path(path)
    if bundle.suffix.lower() == ".zip":
        return audit_exit_zip(bundle)
    if bundle.is_dir():
        candidates = [
            item
            for item in bundle.iterdir()
            if item.is_file()
            and item.name.lower()
            in {
                "exit-manifest.yaml",
                "exit-manifest.yml",
                "exit-manifest.json",
                "manifest.yaml",
                "manifest.yml",
                "manifest.json",
            }
        ]
        if not candidates:
            raise ValueError("Exit directory contains no recognisable manifest.")
        if len(candidates) > 1:
            raise ValueError("Exit directory contains more than one manifest.")
        return audit_exit_manifest(candidates[0])
    return audit_exit_manifest(bundle)
