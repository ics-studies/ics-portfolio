from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable
from datetime import UTC, datetime
from difflib import SequenceMatcher
from functools import lru_cache

from .models import (
    CommitmentFacts,
    CommitmentRecord,
    DocumentBlock,
    EvidenceSpan,
    IngestedDocument,
)
from .rules import load_rule_pack

YEAR_RE = re.compile(r"(?<!\d)((?:19|20)\d{2}|2100)(?!\d)")
PERCENT_RE = re.compile(
    r"(?<![\d.])(\d{1,3}(?:\.\d+)?)\s*(?:%|％|percent\b)",
    re.IGNORECASE,
)
QUANTITY_RE = re.compile(
    r"(?<![\d.])(\d+(?:\.\d+)?)\s*"
    r"(?:%|％|tco2e|tco₂e|吨二氧化碳当量|万吨|万度|mwh|gwh|吨|立方米|m³|"
    r"litres?|升|mg/l|mg/m3|gigawatts?|gw|mw|kw)",
    re.IGNORECASE,
)
SENTENCE_SPLIT_RE = re.compile(
    r"(?<=[。！？!?；;])\s*|"
    r"(?<=\.)(?:\d{1,3}|\s*[†‡*])?\s+(?=[A-Z0-9])|\n+"
)
BULLET_SPLIT_RE = re.compile(r"[\uf0a7\uf0b7■•▪◦●◆◇]")
TABLE_SECTION_SPLIT_RE = re.compile(
    r"(?=(?:减量目标|目标进展|污染防治设施|处理方式|管理制度|废物类型|"
    r"主要污染物|目标及承诺|进展\s*[：:]))"
)
NON_COMMITMENT_RE = re.compile(
    r"(?:does\s+not\s+commit|not\s+committed|no\s+commitment|"
    r"\b(?:may|might|could)\s+(?:face|be|have|include|vary|depend)|"
    r"\b(?:may|might|could)\s+(?:also\s+)?(?:reduce|lower|increase|avoid|enable)\b|"
    r"\bwill\s+require\b|\baims?\s+to\s+determine\b|"
    r"\bcommitted\s+to\s+taking\s+actions\s+that\s+support\s+this\s+goal\b|"
    r"\bplan\s+to\s+join\b|\bprogram[^.]{0,40}\bprovides\b|"
    r"\bbecame\s+an\s+assessment\s+requirement\b|"
    r"\bcommitted\s+to\s+amplifying\s+the\s+reach\b|"
    r"\bearly\s+investigations?\b|\bwe\s+believe\b|\bcan\s+reduce\b|"
    r"\bthis category represents\b|\btarget (?:includes|does not include)\b|"
    r"\bapplied to achieve our \d{4} target\b|"
    r"^based on (?:our|the) cumulative\b|"
    r"^based on [^.]{0,80}\bfrom \d{4} to \d{4}\b|"
    r"\bby\s+joining\s+in\s+our\s+goal\b|\bsome\s+vendors?\b|"
    r"\brather\s+than\s+rounding\s+down\b|"
    r"\bremain\s+committed\s+to\s+reporting\b|"
    r"\bis\s+essential\s+to\s+meeting\b[^.]{0,80}\bgoal\b|"
    r"\b(?:suppliers?|manufacturers?|vendors?)\s+have\s+committed\b|"
    r"\bcontinued\s+to\b|"
    r"\b(?:is|are)\s+essential\s+to\s+(?:our|the)\s+"
    r"(?:journey|goal|progress|efforts?)\b|"
    r"\brequirements?\s+are\s+based\s+on\b|"
    r"\bmarked\s+a\s+milestone\b|\bon\s+our\s+progress\b|"
    r"\b(?:majority|most)\s+of\s+(?:our\s+)?water\s+is\s+used\b|"
    r"\bprogram\s+facilitates\b|\bthese\s+experiences\b|"
    r"\bour\s+work\s+with\b.{0,120}\bhas\s+allowed\b|"
    r"\b(?:by\s+the\s+end\s+of|throughout)\s+(?:fiscal\s+year\s+)?20\d{2}\b|"
    r"\b(?:this\s+work|this\s+process|our\s+objectives?)\b.{0,80}"
    r"\b(?:helped|developed|involved|enhanced)\b|"
    r"\bwhile\s+we\s+still\s+have\s+a\s+long\s+way\b|"
    r"\bstill\s+progressing\b.{0,80}\bgoal\s+achieved\b|"
    r"\bwill\s+be\s+very\s+difficult\b|\ba\s+key\s+challenge\b|"
    r"\b(?:report|dashboard|website)\s+provides?\s+data\b|"
    r"\bjoined\b.{0,100}\b(?:campaign|alliance|initiative|consortium)\b|"
    r"\b(?:member|coalition|consortium)\b.{0,180}\b(?:mission|working|accelerat)\b|"
    r"\b(?:race\s+to\s+zero|campaign)\b.{0,100}\balliance\b|"
    r"☑|□|"
    r"\bmerit\s+review\b|\bperformance\s+review\b|"
    r"\bis\s+not\s+central\s+to\b|"
    r"\b[A-Z][A-Za-z0-9&.'’ -]{1,24}['’]s\s+aspiration\b|"
    r"\bthrough\s+this\s+standard\b.{0,100}\bcan\b|"
    r"\bwe['’]ve\b.{0,100}\b(?:supported|achieved|reached|implemented|"
    r"prioritized|completed)\b|"
    r"\bsought\s+to\b|\bpushing\s+these\s+efforts\b|"
    r"^well,\s+these\s+are\s+some\s+of\s+the\s+ways\b|"
    r"\befforts?\b.{0,80}\b(?:is|are)\s+essential\s+to\s+"
    r"(?:reaching|meeting|achieving|delivering)\b|"
    r"\b(?:and|or|of|to|with)\s*$|"
    r"不承诺|未承诺|不会承诺|没有承诺|可能面临|可能受到)",
    re.IGNORECASE,
)
FUTURE_HARD_RE = re.compile(
    r"\b(?:commits?|committed|pledges?|will|shall|"
    r"aim(?:s|ing)?\s+(?:to|for)|working\s+to|"
    r"plans?\s+to|intends?\s+to)\b|(?:承诺|将在|将于|致力于|"
    r"计划(?:在|到|于|将|实现)|"
    r"将(?:会|在|于|确保|推进|要求|持续|实现|完成|达到|到))",
    re.IGNORECASE,
)
ONGOING_RE = re.compile(
    r"\b(?:continue|continues|continuing|will continue)\b|"
    r"(?:持续推动|持续推进|持续完善|持续改进|不断优化|逐步推广)",
    re.IGNORECASE,
)
BOILERPLATE_RE = re.compile(
    r"\bforward-looking statements?\b|"
    r"\bprivate securities litigation reform act\b|"
    r"\bno obligation to update or revise\b|"
    r"\bthis (?:report|document) includes estimates\b|"
    r"\bendnotes?\b|"
    r"\b(?:accessed|published)\s+(?:january|february|march|april|may|june|july|"
    r"august|september|october|november|december)\b",
    re.IGNORECASE,
)
PROCUREMENT_TARGET_RE = re.compile(
    r"\b(?:request|requests|requested|require|requires|required|ask|asks|"
    r"work with suppliers?)\b[^.]{0,160}"
    r"\b(?:purchase|purchasing|procure|procurement|source|sourcing)\b"
    r"[^.]{0,120}\b(?:SAF|sustainable aviation fuel|renewable energy|"
    r"clean electricity)\b",
    re.IGNORECASE,
)
HISTORICAL_RE = re.compile(
    r"\b(?:in fy\d{2}|in fiscal year \d{4}|in 20\d{2}|reporting period|"
    r"(?:from|between)\s+20\d{2}\s+(?:to|and|through)\s+20\d{2}|"
    r"continued to|achieved|reached|completed|"
    r"obtained certification|was|were|has|have|had)\b|"
    r"(?:报告期内|截至报告期末|同比|已达成|已完成|取得|实现了|达到了|下降了|"
    r"提升了)",
    re.IGNORECASE,
)
COMPLETED_ACTION_RE = re.compile(
    r"\b(?:achieved|reached|completed|diverted|expanded|funded|launched|"
    r"installed|contributed|harvested|published|obtained|avoided|supported|"
    r"standardized|implemented|maintained|redirected|helped|"
    r"developed|enhanced|set\s+out|introduced|co-founded|restored|continued|"
    r"invested|allocated|issued|engaged)\b|"
    r"\bcommitted\s+(?:US)?\$|"
    r"(?:已达成|已完成|报告期内|制定并公开发布|完成新建)",
    re.IGNORECASE,
)
METHOD_RE = re.compile(
    r"\b(?:focuses? on|we advance this work by|we do this by|through|"
    r"by prioritizing|based on|in line with|establishes?|established?)\b|"
    r"(?:基于|通过|依据|按照|建立|建成|编制|修订|覆盖|纳入|实施)",
    re.IGNORECASE,
)
GOVERNANCE_RE = re.compile(
    r"\b(?:committee|board|oversight|responsible for|governance|management "
    r"architecture)\b|(?:董事会|委员会|负责(?!任)|监督|治理体系|管理架构)",
    re.IGNORECASE,
)
SCENARIO_RE = re.compile(
    r"\b(?:scenario|scenarios|nze 2050|rcp\s*\d|ssp\s*\d)\b|"
    r"(?:情景|情景分析|代表性浓度路径)",
    re.IGNORECASE,
)
TARGET_REFERENCE_RE = re.compile(
    r"(?:\b(?:targets?|commitments?|goals?)\b|"
    r"目标|承诺|减量目标|管理目标|碳中和目标|减排目标)"
    r"[^。；;.!?]{0,65}"
    r"(?:\d{1,3}(?:\.\d+)?\s*[%％]|(?:19|20)\d{2})|"
    r"(?:\d{1,3}(?:\.\d+)?\s*[%％]|(?:19|20)\d{2})"
    r"[^。；;.!?]{0,65}(?:\b(?:targets?|commitments?|goals?)\b|目标|承诺)",
    re.IGNORECASE,
)
TARGET_YEAR_CONTEXT_RE = re.compile(
    r"\b(?:by|before|starting|no later than)\s+"
    r"(?:the\s+)?(?:end\s+of\s+)?(?:fiscal\s+year\s+|calendar\s+year\s+)?"
    r"(?:19|20)\d{2}\b|"
    r"\b(?:19|20)\d{2}\s+(?:target|goal)\b|"
    r"\b(?:target|goal)\s+(?:for|in)\s+(?:19|20)\d{2}\b|"
    r"\b(?:target\s+year|target\s+date)\s*[:=-]\s*(?:19|20)\d{2}\b|"
    r"(?:到|于|在)\s*(?:20\d{2})\s*年?|"
    r"(?:20\d{2})\s*年?(?:前|实现|达到|完成|目标)",
    re.IGNORECASE,
)
PERCENT_TARGET_ADJACENT_RE = re.compile(
    r"\d{1,3}(?:\.\d+)?\s*[%％]\s*(?:target|goal|目标)",
    re.IGNORECASE,
)
TARGET_LIST_RE = re.compile(
    r"\b(?:targets?|goals?|commitments?)\b"
    r"[^。；;.!?]{0,140}"
    r"\b(?:eliminate|design|use|reduce|achieve|maintain|source)\b",
    re.IGNORECASE,
)
WEAK_RE = re.compile(
    r"\b(?:aspire|endeavor|strive|hope|seek|may|might|could)\b|"
    r"(?:努力|希望|争取|力求|力争|尽可能)",
    re.IGNORECASE,
)
BINDING_REQUIREMENT_RE = re.compile(
    r"\b(?:require|requires|required)\b[^。；;.!?]{0,70}"
    r"\b(?:target|commitment|reduction)\b|"
    r"(?:要求|需要)[^。；;.!?]{0,70}(?:目标|承诺|减量)",
    re.IGNORECASE,
)
CITATION_RE = re.compile(
    r"https?://|www\.|doi:|see\s+(?:page|appendix)|\breferences?\b|"
    r"资料来源|数据来源|参见|附录",
    re.IGNORECASE,
)
DEFINITION_METHOD_RE = re.compile(
    r"^(?:the\s+)?(?:percentage|figure|metric|definition|methodology|"
    r"calculation)\b|"
    r"\bis\s+defined\s+as\b|\bmeans\s+that\b|"
    r"\bis\s+determined\s+by\s+(?:dividing|calculating|multiplying)\b|"
    r"^(?:based\s+on|calculated\s+by|methodology\s*:)\b|"
    r"^(?:\[[\da-z, ]+\]|\([\d,\s]+\))\s*[‘'\"]?[^.]{0,80}"
    r"(?:means|is defined|refers to)\b|"
    r"(?:统计口径|计算方法|计算公式|定义为|口径为)",
    re.IGNORECASE,
)
THIRD_PARTY_STATISTIC_RE = re.compile(
    r"\b(?:international\s+energy\s+agency|IEA|SBTi|"
    r"science\s+based\s+targets?\s+initiative)\b.{0,160}"
    r"\b(?:estimates?|validated|approved|confirmed|reported|found)\b|"
    r"\b(?:validated|approved|confirmed)\s+by\s+(?:SBTi|"
    r"science\s+based\s+targets?\s+initiative)\b|"
    r"\b(?:research|study|survey|report)\b.{0,120}"
    r"\b(?:found|reported|estimates?)\b|"
    r"\b(?:World\s+Economic\s+Forum|United\s+Nations\s+Environment\s+"
    r"Programme|World\s+Bank|International\s+Monetary\s+Fund)\b.{0,160}"
    r"\b(?:estimates?|reports?|projects?|found)\b|"
    r"\b[A-Z][A-Za-z&.'-]+(?:\s+[A-Z][A-Za-z&.'-]+){0,3}\s+made\b"
    r".{0,100}\bprogress\s+toward\s+(?:their|its)\s+target\b|"
    r"\b(?:suppliers?|vendors?|facilities|companies)\b.{0,120}"
    r"\b\d{1,3}(?:\.\d+)?\s*[%％].{0,100}\b(?:reported|have|had)\b|"
    r"\b(?:suppliers?|vendors?|facilities|companies)\b.{0,120}"
    r"\bcommitted\s+to\b|"
    r"\b(?:australia|china|india|japan|korea|the\s+government|"
    r"european\s+union)\b(?:['’]s)?\b.{0,120}\b(?:targets?|goals?)\b|"
    r"^this\s+agreement\b|\b(?:reactor|project|deployment)\b.{0,80}"
    r"\bis\s+expected\b|"
    r"(?:国际能源署|政府|澳大利亚|中国|日本|韩国).{0,100}"
    r"(?:估计|预测|目标|报告)",
    re.IGNORECASE,
)
DESCRIPTIVE_ACTIVITY_RE = re.compile(
    r"^(?:our|we|the\s+company|the\s+group)\b.{0,160}"
    r"\b(?:supports?|helps?|works?\s+with|collaborat(?:e|es|ing)|"
    r"engag(?:e|es|ing)|participat(?:e|es|ing)|is\s+a\s+member|"
    r"joined|provides?|offers?|facilitates?)\b|"
    r"^(?:我们|公司).{0,80}(?:支持|帮助|合作|参与|加入|提供|促进)",
    re.IGNORECASE,
)
DESCRIPTIVE_ACTIVITY_UNANCHORED_RE = re.compile(
    r"\bwe\s+also\s+(?:work|support|provide|offer|help|participate|collaborate)\b|"
    r"^(?:suppliers?|vendors?|facilities|companies)\b.{0,120}"
    r"\bcan\s+(?:also\s+)?(?:access|use|receive|participate)\b|"
    r"(?:我们还|公司还).{0,60}(?:支持|提供|帮助|参与|合作)",
    re.IGNORECASE,
)
GERUND_ACTIVITY_RE = re.compile(
    r"^(?:collaborating|engaging|participating|supporting|working\s+with|"
    r"partnering|advocating|investing)\b|"
    r"^(?:合作|参与|支持|推动|投资|倡导)",
    re.IGNORECASE,
)
CONSUMER_ACTION_RE = re.compile(
    r"^(?:protect|recycle|reuse|return|choose|visit|shop)\b"
    r".{0,120}\b(?:you|your)\b|"
    r"^(?:请|您可以).{0,80}(?:回收|重复使用|退回|选择|访问)",
    re.IGNORECASE,
)
CONTENTS_FRAGMENT_RE = re.compile(
    r"^(?:contents|table\s+of\s+contents|关于本报告|目录)\b|"
    r"(?:\.{3,}|…{2,})\s*\d+\s*$|"
    r"^(?:appendix|附录)\s+[a-z0-9]+(?:\s*[:.-].*)?$",
    re.IGNORECASE,
)
TOC_ITEM_FRAGMENT_RE = re.compile(
    r"\b(?:Corporate\s+Governance|Directors(?:’|')?\s+report|"
    r"Annual\s+Financial\s+Statements?|Financial\s+Statements?|"
    r"Operating\s+and\s+Financial\s+Review|Additional\s+Information)\b"
    r".{0,120}\b(?:Annual\s+Financial\s+Statements?|Financial\s+Statements?|"
    r"Directors(?:’|')?\s+report|Additional\s+Information)\b|"
    r"(?:公司治理|董事报告|年度财务报表|财务报表|附加信息).{0,80}"
    r"(?:财务报表|董事报告|附加信息)",
    re.IGNORECASE,
)
SUMMARY_TARGET_REFERENCE_RE = re.compile(
    r"\bin\s+line\s+with\b.{0,80}\b(?:targets?|goals?|commitments?)\b|"
    r"(?:符合|根据|按照).{0,40}(?:目标|承诺)",
    re.IGNORECASE,
)
PAST_PERIOD_RE = re.compile(
    r"^(?:in|during|throughout)\s+(?:fy\s*)?(?:\d{2}|20\d{2})\b|"
    r"\b(?:recently|previously)\b|"
    r"^(?:since|after)\s+(?:the\s+)?(?:launch|start|beginning)\b|"
    r"(?:报告期内|截至报告期末|近年来|此前)",
    re.IGNORECASE,
)
PAST_LEAD_ACTION_RE = re.compile(
    r"^(?:achieved|reached|completed|diverted|expanded|funded|launched|"
    r"installed|contributed|harvested|published|obtained|avoided|supported|"
    r"prioritized|standardized|implemented|maintained|redirected|helped|"
    r"developed|enhanced|introduced|co-founded|restored|continued|invested|"
    r"allocated|issued)\b|"
    r"^(?:已达成|已完成|制定并公开发布|完成新建)",
    re.IGNORECASE,
)
LIVE_PROGRESS_TARGET_RE = re.compile(
    r"\b(?:progressing|working)\s+towards?\b.{0,100}"
    r"\b(?:target|goal|commitment)\b|"
    r"\bon\s+track\b.{0,100}\b(?:target|goal|commitment)\b|"
    r"(?:正在|持续).{0,40}(?:实现|迈向).{0,40}(?:目标|承诺)",
    re.IGNORECASE,
)
METHOD_ACTIVITY_RE = re.compile(
    r"^(?:to\s+)?(?:identify|assess|measure|calculate|determine|align|verify)\b"
    r".{0,180}\b(?:annually|undertakes?|assesses?|measures?|calculates?|"
    r"aligns?|follows?|verif(?:y|ies))\b|"
    r"\bto\s+identify\s+and\s+assess\b.{0,180}\b(?:annually\s+)?undertakes?\b|"
    r"\bsince\s+(?:the\s+)?launch\b.{0,160}\b(?:followed|follows|requires?)\b|"
    r"\b(?:strive\s+to\s+align\s+(?:the\s+)?measurement|"
    r"measurement\b.{0,100}\b(?:align|aligned|follow|followed))\b|"
    r"(?:核算方法|统计方法|测量方法|口径).{0,80}(?:采用|依据|遵循)",
    re.IGNORECASE,
)
NOMINAL_DESCRIPTIVE_RE = re.compile(
    r"^(?:specific|general|ongoing|regular)\b.{0,120}"
    r"\b(?:training|programme?|initiative|tools?|resources?|guidance|support)\b|"
    r"(?:专项|一般|常规).{0,60}(?:培训|项目|工具|资源|指南)",
    re.IGNORECASE,
)
VAGUE_PROGRAM_DESCRIPTION_RE = re.compile(
    r"^(?:zero[\s-]+waste|water|carbon|energy|climate)\b.{0,100}"
    r"\b(?:minimizing|working\s+to|supporting|facilitating|helping)\b|"
    r"(?:零废弃|水资源|碳|能源|气候).{0,60}(?:尽量减少|致力于|支持|促进)",
    re.IGNORECASE,
)
PROGRESS_LABEL_RE = re.compile(
    r"^(?:our\s+progress|progress|进展|目标进展)\b[:\s-]*",
    re.IGNORECASE,
)
TARGET_DESCRIPTION_RE = re.compile(
    r"^(?:achieving|reducing|reaching|meeting|delivering)\b.{0,140}"
    r"\b(?:is|are|was|were)\b.{0,60}\b(?:targets?|goals?|commitments?)\b|"
    r"^(?:实现|减少|达到|完成).{0,80}(?:是|属于).{0,40}(?:目标|承诺)",
    re.IGNORECASE,
)
QUOTE_CASE_RE = re.compile(
    r"[”\"’]\s*[—–-]\s*[A-Z][^.]{0,100}"
    r"\b(?:CEO|CFO|COO|President|Officer|Director|Chair|Trustee)\b|"
    r"^(?:according\s+to|as\s+[A-Z][^.]{0,60}\s+(?:said|stated|noted))\b|"
    r"(?:案例研究|成功案例|引述|受访者表示)",
    re.IGNORECASE,
)
EXTERNAL_SECTION_RE = re.compile(
    r"\b(?:UN\s+Sustainable\s+Development\s+Goals?|SDGs?|Appendix|"
    r"Regulatory\s+Requirements?|Legal\s+Requirements?)\b|"
    r"(?:联合国可持续发展目标|附录|法律法规要求)",
    re.IGNORECASE,
)
EXTERNAL_INSTRUMENT_RE = re.compile(
    r"^(?:Local\s+Law\s+\d+|Law\s+\d+|Regulation\s+\d+|Directive\s+\d+|"
    r"(?:The|This)\s+[A-Z][^.]{0,80}\b(?:Act|Law|Regulation|Directive)\b)|"
    r"^(?:地方法规|法规|监管要求|法律)\b|"
    r"^(?:Australia|Chile|China|Brazil|Canada|Japan|Korea|India|"
    r"the\s+United\s+States|the\s+EU)\s*[–—-]\s*has\s+committed\b|"
    r"^(?:for\s+example,?\s*)?(?:New\s+York\s+State|California|"
    r"the\s+State\s+of\s+[A-Z][A-Za-z ]+)"
    r"\s+has\s+committed\b|"
    r"\bA\s+(?:New\s+York\s+City|state|federal|national|EU)\s+law\b",
    re.IGNORECASE,
)
EXTERNAL_STRATEGY_RE = re.compile(
    r"^(?:the\s+)?(?:IMO|UN|UNEP|OECD|IEA|SBTi|NGFS|TCFD|NZBA|"
    r"[A-Z][A-Za-z&.-]+(?:\s+[A-Z][A-Za-z&.-]+){0,5})\s+"
    r"(?:Revised\s+)?(?:GHG\s+)?(?:Strategy|Standard|Framework|Initiative|"
    r"Guidance|Principles?)\b|"
    r"^(?:and\s+)?\((?:i{1,3}|iv|v|vi|vii|viii|ix|x)\)\s*|"
    r"(?:国际海事组织|欧盟|联合国).{0,40}(?:战略|标准|框架|倡议)",
    re.IGNORECASE,
)
EXTERNAL_SECTOR_TARGET_RE = re.compile(
    r"\bfor\s+the\s+(?:energy|steel|transport|building|agriculture)\s+sector\b|"
    r"\b(?:NDC|Nationally\s+Determined\s+Contribution)\b.{0,120}"
    r"\b(?:target|goal|renewable|emission)\b|"
    r"(?:能源行业|钢铁行业|交通行业).{0,80}(?:目标|可再生|排放)",
    re.IGNORECASE,
)
EXTERNAL_INITIATIVE_REPORTING_RE = re.compile(
    r"\breport\s+against\b.{0,160}\b(?:EITI|VPSHR|UN\s+Global\s+Compact|"
    r"Extractive\s+Industries\s+Transparency\s+Initiative)\b|"
    r"\bmake\s+an\s+annual\s+submission\s+under\b|"
    r"(?:依据|按照).{0,80}(?:全球契约|透明度倡议).{0,60}(?:报告|提交)",
    re.IGNORECASE,
)
SDG_TARGET_RE = re.compile(
    r"\b(?:global\s+energy\s+mix|all\s+sectors|number\s+of\s+people\s+suffering|"
    r"global\s+ambition|developing\s+countries|least\s+developed\s+countries)\b"
    r".{0,160}\b\d{1,2}\.\d{1,2}[.;]?\s*$|"
    r"^(?:by\s+2030,?\s+)?(?:substantially|significantly|increase|reduce|ensure)\b"
    r".{0,220}\b\d{1,2}\.\d{1,2}[.;]?\s*$|"
    r"(?:全球能源结构|所有部门|全球目标).{0,100}\d{1,2}\.\d{1,2}[.;]?\s*$",
    re.IGNORECASE,
)
GOVERNANCE_PROCESS_RE = re.compile(
    r"\b(?:feedback\s+is\s+iterated|management\s+reviews?|steering\s+committee|"
    r"report\s+back\s+to\s+the\s+Board|code\s+of\s+ethics|conflict\s+of\s+interest|"
    r"data\s+collection,\s+reporting,\s+and\s+disclosure|plan\s+do\s+check\s+act|"
    r"review\s+and\s+refine|performance\s+and\s+compensation\s+framework|"
    r"sustainability\s+and\s+climate\s+risk\s+management\s+framework|"
    r"Group\s+Risk\s+Report|Executive\s+Board\s+members\s+received|"
    r"Governance\s+considerations|performance\s+scorecards?|"
    r"compensation\s+process|quarterly\s+report\s+included|"
    r"divisional\s+and\s+legal\s+entity\s+breakdowns|"
    r"regulatory\s+developments|reports\s+quarterly\s+to\s+the\s+Board|"
    r"meets\s+at\s+least\s+annually\s+with\b.{0,80}\bCommittee)\b|"
    r"(?:反馈迭代|管理评审|指导委员会|向董事会报告|道德准则|利益冲突|计划执行检查处理)",
    re.IGNORECASE,
)
PATHWAY_DESCRIPTION_RE = re.compile(
    r"^(?:the\s+)?(?:elimination|reduction|transition|investment|procurement|"
    r"adoption|use)\b.{0,120}\bwill\s+"
    r"(?:contribute|support|help|enable|accelerate|drive)\b|"
    r"^(?:消除|减少|转型|投资|采购|采用).{0,80}(?:将|会)(?:支持|帮助|促进|推动)",
    re.IGNORECASE,
)
PROJECT_DESCRIPTION_RE = re.compile(
    r"^Additionally,\s+it\s+will\b|"
    r"^(?:此外|另外)，?(?:该|此)(?:项目|设施).{0,40}(?:将|会)",
    re.IGNORECASE,
)
PROJECT_LIST_RE = re.compile(
    r"^important\s+considerations\s+include\b|"
    r"(?:important|key)\s+(?:features|initiatives)\s+include\b|"
    r"(?:重要考虑|主要举措).{0,80}(?:包括|包含)",
    re.IGNORECASE,
)
PROJECT_MANAGEMENT_DESCRIPTION_RE = re.compile(
    r"\b(?:assessment|management\s+plan|review)\b.{0,120}"
    r"\bwill\s+be\s+followed\s+up\s+with\b|"
    r"^(?:at|in)\s+[A-Z][A-Za-z0-9 .-]{2,40},\s+a\s+biodiversity\s+assessment\b|"
    r"(?:评估|管理计划|复核).{0,80}(?:随后|后续).{0,40}(?:年度审查|跟踪)",
    re.IGNORECASE,
)
REFERENCE_NAV_RE = re.compile(
    r"^for\s+an\s+overview\b.{0,120}\bsee\s+(?:our|the)\s+Annual\s+Report\b|"
    r"\bmore\s+information\b.{0,120}\b(?:Annual\s+Report|20-F|10-K)\b|"
    r"^(?:详见|参见).{0,40}(?:年度报告|年报)",
    re.IGNORECASE,
)
REPORTING_INDEX_RE = re.compile(
    r"^(?:GRI\s+\d|AR:|SR:|SASB:)|"
    r"\bGRI\s+\d+.{0,160}\bassurance\s+engagement\b|"
    r"\bAnnual\s+remuneration\s+report\b.{0,120}\bGRI\b|"
    r"(?:GRI|SASB).{0,80}(?:索引|保证业务)",
    re.IGNORECASE,
)
PIPELINE_DESCRIPTION_RE = re.compile(
    r"\b(?:pipeline\s+of\s+initiatives?|initiatives?\s+are\s+being\s+tracked|"
    r"tracked\s+to\s+help\s+ensure\s+successful\s+implementation)\b|"
    r"(?:项目管线|举措清单).{0,80}(?:跟踪|监测)",
    re.IGNORECASE,
)
CERTIFICATION_REQUIREMENT_RE = re.compile(
    r"^(?:as\s+an?\s+[^.]{0,80}\bcertification\b|"
    r"[A-Z][A-Za-z0-9&.'’ -]{1,40}\s+requires?\s+(?:a|an|the)\b)"
    r".{0,220}\b(?:score|targets?|at\s+least|meet|source)\b|"
    r"(?:认证|标准).{0,100}(?:要求|需要).{0,120}(?:分数|目标|至少|满足)",
    re.IGNORECASE,
)
HISTORICAL_ACHIEVEMENT_RE = re.compile(
    r"^the\s+achievement\s+marks\b|"
    r"^these\s+actions\s+have\s+worked\b|"
    r"\bremarkable\s+transformation\b.{0,160}\bcommitment\b|"
    r"\bshowcas(?:es|ing)\b.{0,120}\bcommitment\b|"
    r"(?:这一成就|显著转变).{0,100}(?:承诺|文化)",
    re.IGNORECASE,
)
BASE_YEAR_DEFINITION_RE = re.compile(
    r"\ball\s+(?:ghg\s+)?emission\s+scopes?\s+have\s+base\s+years?\b|"
    r"\bbase\s+years?\b.{0,100}\b(?:aligned|consistent)\b.{0,100}\bcommitment\b|"
    r"(?:所有排放范围|全部排放范围).{0,60}(?:基准年|基准线)",
    re.IGNORECASE,
)
PROGRESS_RESULT_RE = re.compile(
    r"^(?:for|in)\s+fy\s*20\d{2}.{0,180}\b(?:totall?ed|reported|achieved|"
    r"decreased|increased)\b|"
    r"\bon\s+track\s+to\s+meet\b|"
    r"\bwe\s+monitor\b|"
    r"\bas\s+of\s+20\d{2},?\s+we\s+have\s+reduced\b|"
    r"^environmental\s+is\s+our\s+progress\b|"
    r"\bprogress\s+on\s+this\s+commitment\s+in\s+20\d{2}\b|"
    r"^renewable\s+electricity\s+usage\b.{0,80}\d{1,3}\s*%|"
    r"\bprogress\s+towards?\b|"
    r"\b(?:slower|behind)\s+than\s+anticipated\b|"
    r"\bwe\s+will\s+continue\s+exploring\b|"
    r"\bkey\s+activities\s+included\s+reviewing\b|"
    r"^outcome\s*:|"
    r"(?:进展|当前进展|关键活动包括).{0,100}(?:达到|完成|评估|监测)",
    re.IGNORECASE,
)
POLICY_METHOD_STATEMENT_RE = re.compile(
    r"\bwill\s+not\s+use\b.{0,100}\b(?:credits?|offsets?)\b|"
    r"\bwe\s+plan\s+to\s+recognise\s+and\s+report\b|"
    r"\bwe\s+conduct\s+annual\s+reviews?\b|"
    r"\btargets?\s+and\s+goals?\s+are\s+monitored\b|"
    r"\bwe\s+will\s+continue\s+to\s+provide\s+updates?\b|"
    r"\bemployee\s+handbook\b.{0,120}\b(?:review|acknowledge)\b|"
    r"(?:不会使用|计划确认并报告|开展年度审查|继续提供更新)",
    re.IGNORECASE,
)
FINANCIAL_EFFECTS_RE = re.compile(
    r"^anticipated\s+financial\s+effects\b|"
    r"\bbalance\s+sheet\s+amounts?\b.{0,160}\bpower\s+purchase\s+agreements?\b|"
    r"\bincremental\s+value\s+chain\s+decarbonisation\s+spend\b|"
    r"(?:预期财务影响|资产负债表金额|价值链脱碳增量支出)",
    re.IGNORECASE,
)
RISK_SCORE_MATRIX_RE = re.compile(
    r"\bScore\s+Band\b.{0,300}\b(?:Low\s+Risk|Moderate\s+Risk|High\s+Risk|"
    r"Not\s+Rated)\b|"
    r"\bProceed\s+with\s+transaction\b.{0,220}\bProceed\s+with\s+caution\b|"
    r"(?:评分区间|风险等级).{0,200}(?:低风险|中风险|高风险|未评级)",
    re.IGNORECASE,
)
GRAPHIC_FRAGMENT_RE = re.compile(
    r"^[A-Z0-9 .&%|'’-]{20,}.{0,80}\b(?:TODAY|NEW|MAXIMIZE|PRIORITIZE|"
    r"ELECTRIFY|REDUCTION|CARBON-FREE)\b|"
    r"(?:信息图|图形).{0,60}(?:目标|减排|百分比)",
)
STRATEGY_FRAGMENT_RE = re.compile(
    r"^zero[\s-]+waste\s+(?:design\s+guidelines?|strategies|recycling)\b|"
    r"(?:零废弃|零废物).{0,60}(?:设计指南|策略|回收)",
    re.IGNORECASE,
)
REPORT_SUITE_REFERENCE_RE = re.compile(
    r"\b(?:Annual|Sustainability|Remuneration|Reserves|Tax|Economic\s+Contribution)"
    r"\s+Report\b|\bannual\s+ESG\s+report\b|\bTax\s+Strategy\b|"
    r"\bAnnual\s+Reporting\s+Suite\b|"
    r"\bESG\s+Standards\s+and\s+"
    r"Databook\b|\bCorporate\s+directory\b|\bGlossary\b|"
    r"(?:年度报告|可持续发展报告|报告套件|术语表|公司目录)",
    re.IGNORECASE,
)
CROSS_DOCUMENT_REFERENCE_RE = re.compile(
    r"\b(?:as\s+outlined\s+in|refer\s+to|see\s+our|available\s+in|"
    r"should\s+be\s+read\s+together\s+with|forms?\s+part\s+of|"
    r"for\s+information\s+on\s+how|information\s+on\s+our\s+approach)\b"
    r".{0,180}\b(?:Annual\s+Report|Sustainability\s+Report|ESG\s+Standards|"
    r"Databook|Economic\s+Contribution\s+Report|website|pages?)\b|"
    r"\bAnnual\s+Reporting\s+Suite\b|"
    r"(?:参见|详见|载于|合并阅读|报告套件).{0,120}"
    r"(?:年度报告|可持续发展报告|数据手册|网站)",
    re.IGNORECASE,
)
BHP_NONCOMMITMENT_SECTION_RE = re.compile(
    r"\b(?:chair(?:’|')s\s+review|ceo(?:’|')s\s+review|risk\s+continued|"
    r"corporate\s+governance\s+statement|remuneration\s+report|"
    r"independent\s+auditor(?:’|')s\s+report|financial\s+statements|"
    r"glossary|corporate\s+directory|economic\s+contribution\s+report|"
    r"reserves\s+annual\s+report|tax\s+strategy)\b|"
    r"(?:主席致辞|首席执行官致辞|风险管理|公司治理声明|薪酬报告|"
    r"独立审计师报告|财务报表|术语表|公司目录)",
    re.IGNORECASE,
)
METHOD_STATEMENT_RE = re.compile(
    r"\bwe\s+will\s+rely\s+on\b.{0,120}\b(?:approach|method|methodology)\b"
    r".{0,80}\breporting\b|"
    r"\b(?:time\s+lag|as-of\s+date|can\s+be\s+explained\s+by)\b|"
    r"(?:我们将|公司).{0,40}(?:采用|依赖).{0,60}(?:方法|口径).{0,40}(?:报告|披露)",
    re.IGNORECASE,
)
REPORTING_PROCEDURE_RE = re.compile(
    r"\bwill\s+publish\b.{0,180}\b(?:required|pursuant|in\s+line\s+with|"
    r"publication\s+timeline|supplement)\b|"
    r"(?:将|会).{0,40}(?:发布|披露).{0,80}(?:依据|按照|补充|时间表)",
    re.IGNORECASE,
)
TARGET_REVIEW_RE = re.compile(
    r"\bwe\s+will\s+be\s+reviewing\b.{0,120}\b(?:target|goal)\b|"
    r"(?:我们将|公司将在).{0,60}(?:审查|复核|评估).{0,60}(?:目标|承诺)",
    re.IGNORECASE,
)
TARGET_DEVELOPMENT_RE = re.compile(
    r"\b(?:aim|plan|intend)s?\s+to\s+develop\b.{0,100}\b(?:targets?|goals?)\b|"
    r"(?:计划|拟|将).{0,40}(?:制定|开发).{0,40}(?:目标|承诺)",
    re.IGNORECASE,
)
ASSESSMENT_DESCRIPTION_RE = re.compile(
    r"^[\-–—]\s*(?:assessing|reviewing|evaluating|monitoring|measuring)\b|"
    r"^[\-–—]\s*(?:评估|审查|复核|监测|测量)",
    re.IGNORECASE,
)
BASELINE_YEAR_RE = re.compile(
    r"\b(?:compared\s+(?:with|to)|against|versus|relative\s+to|from)\b"
    r"[^.]{0,70}?((?:19|20)\d{2})[^.]{0,30}?"
    r"\b(?:baseline|base\s+year|carbon\s+footprint)\b|"
    r"\b(?:compared\s+(?:with|to)|against|versus|relative\s+to)\s+"
    r"(?:(?:our|the|fiscal|calendar|year)\s+){0,4}((?:19|20)\d{2})\b|"
    r"\b((?:19|20)\d{2})\s+(?:baseline|base\s+year)\b|"
    r"\b(?:baseline|base\s+year)\s*[:=-]\s*((?:19|20)\d{2})\b",
    re.IGNORECASE,
)
PROGRESS_START_RE = re.compile(
    r"^(?:in\s+(?:fy)?\d{2,4}|as\s+of\b|\d{4}\s+progress|"
    r"截至|报告期内|202\d\s*年|20\d{2}\s*年|"
    r"achieved\b|reached\b|completed\b|reduced\b|increased\b|expanded\b|"
    r"strengthened\b|supported\b|signed\b|joined\b|allocated\b|"
    r"we(?:['’]re|\s+are)\s+(?:approaching|nearing|on\s+track)\b|"
    r"approaching\b|nearing\b|on\s+track\b|"
    r"已完成|已达成|实现了|下降了|提升了|已达到|达到)",
    re.IGNORECASE,
)
EXTERNAL_TARGET_RE = re.compile(
    r"^(?:中国|国家|政府|欧盟|美国|全球|联合国|"
    r"china|the\s+government|governments?|eu|united\s+nations|global)"
    r"[^。；;.!?]{0,60}(?:目标|target|goal)",
    re.IGNORECASE,
)
PAGE_NAV_RE = re.compile(
    r"(?:about\s+this\s+report|contents|introduction|appendix|later sections|"
    r"^for\s+more\s+information|^read\s+(?:our|the)\b|"
    r"^details?\b|关于本报告|董事长寄语|走进|附录)",
    re.IGNORECASE,
)
RUNNING_HEADER_RE = re.compile(
    r"^(?:endnotes?\s+\d+|overview\s+appendix|appendix\s+\d+|"
    r"contents\s+introduction|关于本报告)",
    re.IGNORECASE,
)
ADVOCACY_RE = re.compile(
    r"^(?:encourage|urge|called?\s+on|advocate|support\s+polic(?:y|ies)|"
    r"support\s+for|climate\s+advocate|energy\s+encourage|"
    r"鼓励|呼吁|倡导政府|支持政策|支持全球)",
    re.IGNORECASE,
)
GOAL_OUTCOME_RE = re.compile(
    r"replenish|remove\s+plastics?|recycled|reuse|recycling|renewable materials?|"
    r"eliminate waste|zero[\s-]+waste|waste\s+diversion|waste\s+prevention|"
    r"carbon[\s-]+neutral|carbon-free energy|clean electricity|"
    r"renewable electricity|source\s+100\s*%|single-use\s+plastics?|"
    r"recyclable\s+packaging|sustainable aviation fuel|\bSAF\b|"
    r"water reuse|net[\s-]+zero|certification|sustainable choices?|"
    r"减排|碳中和|零废弃|回用|再生材料|清洁能源",
    re.IGNORECASE,
)
CONCRETE_FUTURE_ACTION_RE = re.compile(
    r"\b(?:complete|require|increase|report|disclose|publish|source|train|"
    r"conduct|certify|ensure|improve|reduce|cut|transition|achieve)\b|"
    r"(?:完成|要求|提高|报告|披露|发布|采购|培训|开展|认证|确保|改善|减少|降低|"
    r"转型|实现|达到|恢复|保护|设定|建立)",
    re.IGNORECASE,
)
RECURRING_ACTION_RE = re.compile(
    r"\b(?:audit|review|assess|train|survey|interview|inspect|disclose|report|"
    r"publish|monitor|certify|sign|evaluate|communicate)\b|"
    r"(?:审核|评价|评估|培训|调研|访谈|检查|审计|披露|报告|发布|监测|认证|签署|"
    r"签订|沟通|回顾|更新|评选|召开|组织|检查)",
    re.IGNORECASE,
)
IMPERATIVE_GOAL_RE = re.compile(
    r"^(?:replenish|remove|eliminate|certify|increase|transition|achieve|"
    r"become|protect|source|reduce|maintain|zero[\s-]+waste)\b|"
    r"^(?:补充|消除|认证|提高|实现|成为|保护|采购|减少|维持|零废弃)",
    re.IGNORECASE,
)

CATEGORY_BOOSTS: dict[str, tuple[str, ...]] = {
    "E1": (
        "carbon negative",
        "carbon neutral",
        "net zero",
        "greenhouse gas",
        "scope 1",
        "scope 2",
        "scope 3",
        "emissions",
        "volatile organic compounds",
        "vocs",
        "carbon-free energy",
        "commuting",
        "ev charging",
        "sustainable choice",
        "living building challenge",
        "碳中和",
        "净零",
        "碳排放",
        "温室气体",
        "nox",
        "氮氧化物",
        "有机废气",
        "废气",
        "environmental audit",
        "environmental compliance",
        "环境审计",
        "环境合规",
    ),
    "E2": (
        "renewable electricity",
        "renewable energy",
        "clean energy",
        "carbon-free energy",
        "pue",
        "iso 50001",
        "green power",
        "可再生能源",
        "清洁能源",
        "绿电",
        "节能",
        "能耗",
    ),
    "E3": (
        "water positive",
        "water use",
        "water withdrawal",
        "water consumption",
        "water replenishment",
        "replenish",
        "freshwater withdrawal",
        "freshwater",
        "water usage effectiveness",
        "wue",
        "aws standard",
        "water stewardship",
        "wastewater",
        "cod",
        "废水",
        "污水",
        "总镍",
        "初期雨水",
        "取水",
        "水资源",
    ),
    "E4": (
        "ecosystem",
        "biodiversity",
        "habitat",
        "more land than",
        "生态",
        "生物多样性",
        "栖息地",
        "森林",
    ),
    "E5": (
        "zero waste",
        "waste diversion",
        "hazardous waste",
        "recycling",
        "circular",
        "plastic",
        "packaging",
        "recycled content",
        "recycled material",
        "recycled cobalt",
        "recycled tin",
        "recycled gold",
        "rare earth",
        "废弃物",
        "固体废物",
        "危险废物",
        "回收",
        "循环利用",
        "塑料",
        "包装",
        "再生材料",
        "再生钴",
        "再生锡",
        "再生金",
        "稀土",
    ),
    "S1": (
        "employee",
        "workforce",
        "安全生产",
        "员工",
        "职业健康",
        "工亡",
        "工伤",
        "职业病",
    ),
    "S2": (
        "supplier",
        "supply chain",
        "供应商",
        "供应链",
        "3tg",
        "rmap",
        "原产国追溯",
    ),
    "S3": (
        "customer",
        "privacy",
        "information security",
        "客户",
        "数据保护",
        "信息安全",
        "隐私保护",
    ),
    "S4": ("community", "社区", "公益"),
    "G1": ("board", "governance", "董事会", "公司治理"),
    "G2": ("remuneration", "executive pay", "薪酬"),
    "G3": ("anti-corruption", "bribery", "反腐败", "反贿赂"),
    "G4": ("tax transparency", "税务透明"),
}

THEME_PATTERNS: dict[str, re.Pattern[str]] = {
    "carbon_neutral": re.compile(r"carbon[ -]?neutral|碳中和", re.IGNORECASE),
    "carbon_negative": re.compile(r"carbon[ -]?negative|负碳", re.IGNORECASE),
    "carbon_2030": re.compile(
        r"(?:carbon[ -]?neutral|carbon[ -]?negative|75\s+percent)"
        r"[^.]{0,100}2030|2030[^.]{0,100}(?:carbon|emissions)",
        re.IGNORECASE,
    ),
    "net_zero": re.compile(r"net[ -]?zero|净零", re.IGNORECASE),
    "water_positive": re.compile(r"water[ -]?positive|水正效益", re.IGNORECASE),
    "water_replenish": re.compile(
        r"replenish[^.]{0,80}water|freshwater withdrawals|水回补|回补",
        re.IGNORECASE,
    ),
    "supplier_water_reuse": re.compile(
        r"supplier[^.]{0,100}water[^.]{0,100}reuse|"
        r"water\s+reuse\s+rate",
        re.IGNORECASE,
    ),
    "aws_water_standard": re.compile(
        r"Alliance for Water Stewardship|AWS Standard|AWS认证",
        re.IGNORECASE,
    ),
    "waste_diversion": re.compile(
        r"waste diversion rate|waste sent to landfill|废弃物平均转化率",
        re.IGNORECASE,
    ),
    "recycled_materials": re.compile(
        r"recycled cobalt|recycled tin|recycled gold|rare earth|"
        r"recycled materials?|recycled content",
        re.IGNORECASE,
    ),
    "zero_waste": re.compile(r"zero[ -]?waste|零废弃", re.IGNORECASE),
    "plastics_removal": re.compile(
        r"remove\s+plastics?|single-use\s+plastics?|fiber-based\s+packaging|"
        r"去除塑料|塑料包装",
        re.IGNORECASE,
    ),
    "ecosystem_land": re.compile(
        r"protect(?:ing)? more land|ecosystem|biodiversity|生态|生物多样性",
        re.IGNORECASE,
    ),
    "cod": re.compile(r"\bcod\b|化学需氧量", re.IGNORECASE),
    "nox": re.compile(r"\bnox\b|氮氧化物", re.IGNORECASE),
    "hazardous_waste": re.compile(r"hazardous waste|危险废物", re.IGNORECASE),
    "voc": re.compile(r"\bvoc s?\b|挥发性有机物", re.IGNORECASE),
}


def _term_occurs(text: str, term: str) -> bool:
    clean = term.strip()
    if not clean:
        return False
    if re.search(r"[\u3400-\u9fff]", clean):
        return clean.casefold() in text.casefold()
    words = re.split(r"\s+", clean.casefold())
    escaped = r"\s+".join(re.escape(word) for word in words)
    if clean.casefold() == "board":
        pattern = rf"(?<![a-z0-9]){escaped}(?![a-z0-9])"
    else:
        pattern = (
            rf"(?<![a-z0-9]){escaped}"
            r"(?:s|es|ed|ing|ization|ize|ized)?(?![a-z0-9])"
        )
    return bool(re.search(pattern, text, re.IGNORECASE))


def _contains_any(text: str, phrases: Iterable[str]) -> list[str]:
    return [phrase for phrase in phrases if _term_occurs(text, phrase)]


def _sentence_parts(text: str) -> list[str]:
    return [
        part.strip() for part in SENTENCE_SPLIT_RE.split(text) if part and part.strip()
    ]


def _commitment_units(text: str) -> list[str]:
    units: list[str] = []
    for bullet_group in BULLET_SPLIT_RE.split(text):
        for section in TABLE_SECTION_SPLIT_RE.split(bullet_group):
            units.extend(_sentence_parts(section))
    return [unit.strip(" ■•▪◦●◆◇") for unit in units if unit.strip(" ■•▪◦●◆◇")]


@lru_cache(maxsize=50000)
def _category_matches(text: str) -> tuple[tuple[str, str, float], ...]:
    pack = load_rule_pack()
    matches: list[tuple[str, str, float]] = []
    for category_id, category in pack["categories"].items():
        general_count = sum(1 for term in category["terms"] if _term_occurs(text, term))
        boost_count = sum(
            1
            for term in CATEGORY_BOOSTS.get(category_id, ())
            if _term_occurs(text, term)
        )
        score = general_count + (boost_count * 4.0)
        if score:
            matches.append((category_id, category["label"], score))
    return tuple(matches)


def _choose_category(text: str) -> tuple[str, str]:
    pack = load_rule_pack()
    matches = _category_matches(text)
    by_id = {
        category_id: (category_id, category["label"])
        for category_id, category in pack["categories"].items()
    }
    priority_patterns = (
        ("E1", r"sustainable aviation fuel|\bSAF\b"),
        ("G4", r"tax transparency|税务透明|税收策略"),
        (
            "G3",
            (
                r"anti[- ]?corruption|bribery|whistleblower|"
                r"商业道德|反腐败|反贿赂|廉洁|举报"
            ),
        ),
        ("G2", r"remuneration|executive pay|高管薪酬|薪酬挂钩"),
        ("G1", r"\bboard\b|independent director|董事会|独立董事"),
        ("S3", r"information security|data protection|privacy|信息安全|隐私|数据保护"),
        ("E3", r"water|wastewater|freshwater|水资源|用水|取水|废水|污水"),
        (
            "E5",
            (
                r"recycled|recycling|rare earth|zero waste|waste diversion|"
                r"\bwaste\b|plastic|packaging|circular|"
                r"再生|回收|稀土|废弃物|塑料|包装|循环"
            ),
        ),
        (
            "E1",
            (
                r"emission|greenhouse|net zero|carbon|scope [123]|"
                r"温室气体|排放|净零|碳中和|碳足迹|减碳|减排"
            ),
        ),
        (
            "E2",
            (
                r"renewable energy|clean energy|clean electricity|"
                r"renewable electricity|energy efficiency|"
                r"可再生能源|清洁能源|绿电|节能|能效"
            ),
        ),
        ("E4", r"biodiversity|ecosystem|habitat|生物多样性|生态系统|栖息地"),
        (
            "S1",
            (
                r"employee|workforce|injury|training|occupational health|"
                r"员工|工伤|职业健康|培训|多元化|女性董事"
            ),
        ),
        ("S2", r"supplier|supply chain|human rights|3tg|供应商|供应链|人权|强迫劳动"),
        ("S4", r"community|philanthropy|社区|公益"),
    )
    for category_id, pattern in priority_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            return by_id[category_id]
    if matches:
        category_id, label, _ = max(matches, key=lambda item: (item[2], item[0]))
        return category_id, label
    return by_id["E1"]


def _verb_strength(text: str) -> tuple[str, float]:
    verbs = load_rule_pack()["commitment_verbs"]
    strong = _contains_any(text, verbs["strong"])
    medium = _contains_any(text, verbs["medium"])
    weak = _contains_any(text, verbs["weak"])
    if strong:
        return "strong", 0.90
    if weak:
        return "weak", 0.55
    if medium:
        return "medium", 0.75
    return "weak", 0.0


def _classify_statement(
    text: str,
    *,
    section: str | None = None,
    source_type: str = "paragraph",
    table_role: str | None = None,
    block_text: str | None = None,
) -> bool:
    clean = " ".join(text.split())
    clean = re.sub(r"(?<=\d)\s+(?=\d\s*[%％])", "", clean)
    section_context = " ".join((section or "", (block_text or "")[:900]))
    if table_role != "target" and BHP_NONCOMMITMENT_SECTION_RE.search(section_context):
        return False
    hard_future = bool(FUTURE_HARD_RE.search(clean))
    ongoing = bool(ONGOING_RE.search(clean))
    live_progress_target = bool(LIVE_PROGRESS_TARGET_RE.search(clean))
    target_context_years = {
        int(year_match.group(1))
        for target_match in TARGET_YEAR_CONTEXT_RE.finditer(clean)
        for year_match in YEAR_RE.finditer(target_match.group(0))
    }
    has_live_future_target = any(
        year >= datetime.now(UTC).year for year in target_context_years
    )
    if len(clean) > 1500 or CITATION_RE.search(clean):
        return False
    if RUNNING_HEADER_RE.search(clean):
        return False
    if PAGE_NAV_RE.search(clean) and len(clean) > 120:
        return False
    if CONTENTS_FRAGMENT_RE.search(clean):
        return False
    if TOC_ITEM_FRAGMENT_RE.search(clean):
        return False
    if CONSUMER_ACTION_RE.search(clean):
        return False
    if THIRD_PARTY_STATISTIC_RE.search(clean):
        return False
    if (
        PAST_PERIOD_RE.search(clean)
        and COMPLETED_ACTION_RE.search(clean)
        and not live_progress_target
    ):
        return False
    if (
        PAST_LEAD_ACTION_RE.search(clean)
        and not live_progress_target
    ):
        return False
    if (
        COMPLETED_ACTION_RE.search(clean)
        and not live_progress_target
        and not hard_future
    ):
        return False
    if METHOD_ACTIVITY_RE.search(clean) and not hard_future:
        return False
    if METHOD_STATEMENT_RE.search(clean) and not PERCENT_RE.search(
        clean
    ) and not QUANTITY_RE.search(clean):
        return False
    if REPORTING_PROCEDURE_RE.search(clean) and not PERCENT_RE.search(clean):
        return False
    if TARGET_REVIEW_RE.search(clean) and not PERCENT_RE.search(clean):
        return False
    if TARGET_DEVELOPMENT_RE.search(clean) and not PERCENT_RE.search(clean):
        return False
    if ASSESSMENT_DESCRIPTION_RE.search(clean):
        return False
    if PROGRESS_LABEL_RE.search(clean) and not live_progress_target:
        return False
    if TARGET_DESCRIPTION_RE.search(clean) and not hard_future:
        return False
    if QUOTE_CASE_RE.search(clean):
        return False
    if section and EXTERNAL_SECTION_RE.search(section):
        return False
    if EXTERNAL_INSTRUMENT_RE.search(clean):
        return False
    if EXTERNAL_STRATEGY_RE.search(clean):
        return False
    if EXTERNAL_SECTOR_TARGET_RE.search(clean) and not re.search(
        r"\b(?:Ternium|company|we|our)\b.{0,60}\b(?:aim|target|commit|goal)\b|"
        r"(?:公司|我们).{0,40}(?:目标|承诺)",
        clean,
        re.IGNORECASE,
    ):
        return False
    if PROJECT_DESCRIPTION_RE.search(clean):
        return False
    if PROJECT_LIST_RE.search(clean):
        return False
    if PROJECT_MANAGEMENT_DESCRIPTION_RE.search(clean):
        return False
    if REFERENCE_NAV_RE.search(clean):
        return False
    if REPORTING_INDEX_RE.search(clean) and not PERCENT_RE.search(clean):
        return False
    if EXTERNAL_INITIATIVE_REPORTING_RE.search(clean) and not PERCENT_RE.search(clean):
        return False
    if PIPELINE_DESCRIPTION_RE.search(clean) and not PERCENT_RE.search(clean):
        return False
    if CERTIFICATION_REQUIREMENT_RE.search(clean) and not re.search(
        r"\b(?:we|our|company)\b.{0,60}\b(?:commit|target|goal|aim)\b|"
        r"(?:我们|公司).{0,40}(?:承诺|目标)",
        clean,
        re.IGNORECASE,
    ):
        return False
    if HISTORICAL_ACHIEVEMENT_RE.search(clean):
        return False
    if BASE_YEAR_DEFINITION_RE.search(clean):
        return False
    explicit_progress_target = bool(
        live_progress_target
        and TARGET_YEAR_CONTEXT_RE.search(clean)
        and (PERCENT_RE.search(clean) or QUANTITY_RE.search(clean))
    )
    if PROGRESS_RESULT_RE.search(clean) and not explicit_progress_target:
        return False
    if POLICY_METHOD_STATEMENT_RE.search(clean):
        return False
    if FINANCIAL_EFFECTS_RE.search(clean):
        return False
    if RISK_SCORE_MATRIX_RE.search(clean):
        return False
    if GRAPHIC_FRAGMENT_RE.search(clean):
        return False
    if (
        STRATEGY_FRAGMENT_RE.search(clean)
        and not PERCENT_RE.search(clean)
        and not TARGET_YEAR_CONTEXT_RE.search(clean)
    ):
        return False
    if CROSS_DOCUMENT_REFERENCE_RE.search(clean):
        return False
    if REPORT_SUITE_REFERENCE_RE.search(clean) and not re.search(
        r"\b(?:commit|committed|target|goal|aim|plan)\b.{0,80}"
        r"\bby\s+(?:fy|cy)?\s*20\d{2}\b|"
        r"(?:承诺|目标|计划).{0,80}(?:到|于)\s*20\d{2}",
        clean,
        re.IGNORECASE,
    ):
        return False
    if re.search(r"\bglobal\s+energy\s+mix\b", clean, re.IGNORECASE) and not re.search(
        r"\b(?:we|our|company|Ternium)\b",
        clean,
        re.IGNORECASE,
    ):
        return False
    if SDG_TARGET_RE.search(clean):
        return False
    if (
        GOVERNANCE_PROCESS_RE.search(clean)
        and not has_live_future_target
        and not PERCENT_RE.search(clean)
        and not QUANTITY_RE.search(clean)
    ):
        return False
    if PATHWAY_DESCRIPTION_RE.search(clean) and not re.search(
        r"\b(?:we|our|company)\b.{0,40}\b(?:commit|aim|target|goal|will\s+reduce)\b|"
        r"(?:我们|公司).{0,30}(?:承诺|目标|将减少)",
        clean,
        re.IGNORECASE,
    ):
        return False
    if _is_toc_or_running_header(clean):
        return False
    if _looks_serialized_table_dump(
        clean,
        source_type=source_type,
        table_role=table_role,
    ):
        return False
    if (
        NOMINAL_DESCRIPTIVE_RE.search(clean)
        and not hard_future
        and not live_progress_target
        and not has_live_future_target
        and not PERCENT_RE.search(clean)
        and not QUANTITY_RE.search(clean)
    ):
        return False
    if (
        VAGUE_PROGRAM_DESCRIPTION_RE.search(clean)
        and not live_progress_target
        and not has_live_future_target
        and not PERCENT_RE.search(clean)
        and not QUANTITY_RE.search(clean)
    ):
        return False
    if (
        target_context_years
        and max(target_context_years) < datetime.now(UTC).year
        and not re.search(r"\b(?:every\s+year\s+after|annual|annually)\b|每年", clean)
    ):
        return False
    if (
        DEFINITION_METHOD_RE.search(clean)
        and not hard_future
        and not ongoing
        and table_role != "target"
    ):
        return False
    if (
        re.search(
            r"\b(?:consistent\s+with|reported\s+performance\s+includes|"
            r"performance\s+includes)\b|(?:与实际业绩口径一致|业绩包括)",
            clean,
            re.IGNORECASE,
        )
        and not hard_future
        and table_role != "target"
    ):
        return False
    if (
        SUMMARY_TARGET_REFERENCE_RE.search(clean)
        and not PERCENT_RE.search(clean)
        and not QUANTITY_RE.search(clean)
        and not hard_future
    ):
        return False
    if (
        DESCRIPTIVE_ACTIVITY_UNANCHORED_RE.search(clean)
        and not has_live_future_target
        and not live_progress_target
        and not PERCENT_RE.search(clean)
        and not QUANTITY_RE.search(clean)
    ):
        return False
    if (
        DESCRIPTIVE_ACTIVITY_RE.search(clean)
        and not hard_future
        and not ongoing
        and not live_progress_target
    ):
        return False
    if (
        GERUND_ACTIVITY_RE.search(clean)
        and not hard_future
        and not ongoing
        and not live_progress_target
    ):
        return False
    if (
        re.search(
            r"\b(?:in|during|throughout)\s+(?:fy|fiscal\s+year\s+)?"
            r"(?:\d{2}|20\d{2})\b",
            clean,
            re.IGNORECASE,
        )
        and COMPLETED_ACTION_RE.search(clean)
        and not hard_future
        and not ongoing
    ):
        return False
    if (
        re.search(
            r"\b(?:launched|announced|introduced|set|sets)\b.{0,100}"
            r"\b(?:commitments?|targets?|goals?)\b",
            clean,
            re.IGNORECASE,
        )
        and not hard_future
        and not PROGRESS_START_RE.search(clean)
        and (
            not (years := [int(match.group(1)) for match in YEAR_RE.finditer(clean)])
            or max(years) < datetime.now(UTC).year
        )
    ):
        return False
    if (
        PROGRESS_START_RE.search(clean)
        and not hard_future
        and not ongoing
        and table_role != "target"
        and not TARGET_YEAR_CONTEXT_RE.search(clean)
        and not (
            TARGET_REFERENCE_RE.search(clean)
            and (PERCENT_RE.search(clean) or QUANTITY_RE.search(clean))
            and re.search(
                r"\b(?:progressing\s+toward|toward|towards)\b",
                clean,
                re.IGNORECASE,
            )
        )
    ):
        return False
    if ADVOCACY_RE.search(clean) and not re.search(
        r"\b(?:we|our company|company)\b|(?:公司|我们)",
        clean,
        re.IGNORECASE,
    ):
        return False
    if EXTERNAL_TARGET_RE.search(clean):
        return False
    if NON_COMMITMENT_RE.search(clean):
        return False
    if not _category_matches(clean):
        return False
    if SCENARIO_RE.search(clean) and not re.search(
        r"\b(?:we|microsoft|company)\b.{0,30}\b(?:commit|will|target)\b|"
        r"(?:公司|我们).{0,20}(?:承诺|将|目标)",
        clean,
        re.IGNORECASE,
    ):
        return False

    target_reference = bool(TARGET_REFERENCE_RE.search(clean))
    completed = bool(COMPLETED_ACTION_RE.search(clean))
    historical = bool(HISTORICAL_RE.search(clean))
    method = bool(METHOD_RE.search(clean))
    governance = bool(GOVERNANCE_RE.search(clean))
    weak = bool(WEAK_RE.search(clean))
    binding_requirement = bool(BINDING_REQUIREMENT_RE.search(clean))
    table_target = table_role == "target"
    table_quantified = table_target and bool(
        re.search(
            r"\d{1,3}(?:\.\d+)?\s*[%％]|达到|下降|提高|降低|减少|"
            r"累计节能|不低于|不少于|每年至少|三分之一|二分之一|一半|"
            r"所有产品|零工亡|零职业病",
            clean,
        )
    )
    goal_outcome = bool(GOAL_OUTCOME_RE.search(clean))
    table_year_outcome = table_target and bool(YEAR_RE.search(clean)) and goal_outcome
    table_recurring = table_target and bool(
        re.match(
            r"^(?:定期|每年|年度|开展|构建|建立|完善|强化|推动|保持|聘请)",
            clean,
        )
    )
    explicit_reduction = bool(
        re.search(
            r"\b(?:reduc(?:e|es|ed|ing|tion)|cut(?:s|ting)?|"
            r"lower(?:s|ed|ing)?|decreas(?:e|es|ed|ing))\b|"
            r"减少|降低|削减|下降",
            clean,
            re.IGNORECASE,
        )
    )
    explicit_outcome_target = bool(
        TARGET_YEAR_CONTEXT_RE.search(clean)
        and re.search(
            r"carbon[ -]?neutral|carbon[ -]?negative|net[ -]?zero|"
            r"water[ -]?positive|zero[ -]?waste|replenish|remove\s+plastics?|"
            r"transition[^.]{0,80}(?:recycled|renewable)|"
            r"protect(?:ing)?\s+more\s+land|recycled|waste\s+diversion|certify|"
            r"protect|restore|ecosystem|biodiversity|"
            r"increase\s+supplier|clean\s+(?:electricity|energy)|"
            r"renewable\s+(?:electricity|energy)|reduce|reduction|"
            r"碳中和|碳减排|减少|降低|零废弃|水正效益",
            clean,
            re.IGNORECASE,
        )
    )
    concrete_recurring = bool(
        re.search(
            r"\b(?:annual|annually|each year|every year|quarterly|"
            r"semi-?annual|monthly|every\s+\d+\s+years?)\b|"
            r"(?:每年|年度|每季度|每半年|每\s*\d+\s*年)",
            clean,
            re.IGNORECASE,
        )
    )
    year_count = len(set(YEAR_RE.findall(clean)))
    percent_count = len(PERCENT_RE.findall(clean))
    data_dump = (
        (year_count >= 4 or percent_count >= 4) and not hard_future and not table_target
    )
    if data_dump:
        return False

    historical_result = (
        historical
        and not hard_future
        and not table_target
        and not target_reference
        and not explicit_outcome_target
        and not TARGET_LIST_RE.search(clean)
    )
    completed_result = (
        completed
        and not hard_future
        and not table_target
        and not target_reference
        and not explicit_outcome_target
    )
    if historical_result or completed_result:
        return False

    has_target_signal = bool(
        target_reference
        or explicit_outcome_target
        or binding_requirement
        or (YEAR_RE.search(clean) and (goal_outcome or explicit_reduction))
        or (
            TARGET_YEAR_CONTEXT_RE.search(clean)
            and (
                PERCENT_RE.search(clean)
                or QUANTITY_RE.search(clean)
                or CONCRETE_FUTURE_ACTION_RE.search(clean)
            )
        )
        or (
            (PERCENT_RE.search(clean) or QUANTITY_RE.search(clean))
            and (goal_outcome or explicit_reduction)
        )
    )

    if table_target and (table_quantified or table_recurring or table_year_outcome):
        return True
    if (
        table_target
        and len(clean) >= 20
        and not historical_result
        and not completed_result
        and (
            goal_outcome
            or CONCRETE_FUTURE_ACTION_RE.search(clean)
            or IMPERATIVE_GOAL_RE.search(clean)
        )
    ):
        return True
    if TARGET_LIST_RE.search(clean) and goal_outcome:
        return True
    if (
        target_reference
        and goal_outcome
        and PERCENT_RE.search(clean)
        and not re.search(r"\b(?:no|not)\b[^.]{0,40}\btarget\b", clean, re.IGNORECASE)
    ):
        return True
    if (
        target_reference
        and not re.search(
            r"\bexceed(?:ed|ing)?\b|超过|优于",
            clean,
            re.IGNORECASE,
        )
        and (
            hard_future
            or explicit_outcome_target
            or explicit_reduction
            or goal_outcome
            or TARGET_YEAR_CONTEXT_RE.search(clean)
            or PERCENT_TARGET_ADJACENT_RE.search(clean)
        )
    ):
        return True
    if explicit_outcome_target and not completed:
        return True
    if (
        binding_requirement
        and not completed
        and (hard_future or TARGET_YEAR_CONTEXT_RE.search(clean) or table_target)
    ):
        return True
    if (
        PROCUREMENT_TARGET_RE.search(clean)
        and TARGET_YEAR_CONTEXT_RE.search(clean)
        and not completed
    ):
        return True
    if (
        hard_future
        and has_target_signal
        and (
            TARGET_YEAR_CONTEXT_RE.search(clean)
            or PERCENT_RE.search(clean)
            or table_target
        )
    ):
        return True
    if (
        ongoing
        and concrete_recurring
        and has_target_signal
        and not (method and not target_reference)
    ):
        return True
    if concrete_recurring and RECURRING_ACTION_RE.search(clean):
        return True
    if (method or governance) and not hard_future and not table_target:
        return False
    if IMPERATIVE_GOAL_RE.search(clean) and goal_outcome:
        return True
    return bool(
        weak and re.search(r"未来|future", clean, re.IGNORECASE) and explicit_reduction
    )


def _is_toc_or_running_header(text: str) -> bool:
    if len(text) < 180:
        return False
    page_tokens = len(re.findall(r"(?<![\d.])\d{1,3}(?![\d.%])", text))
    section_cues = len(
        re.findall(
            r"\b(?:introduction|vision|goals?|progress|environmental|social|"
            r"governance|people|places|appendix|contents|renewable|water|"
            r"waste|results|management|development)\b|"
            r"(?:目录|引言|目标|进展|环境|社会|治理|附录)",
            text,
            re.IGNORECASE,
        )
    )
    running_header_hits = len(
        re.findall(
            r"\b(?:sustainability|corporate responsibility|esg)\s+report\s+"
            r"(?:19|20)\d{2}\b|(?:可持续发展报告|社会责任报告)\s*(?:19|20)\d{2}",
            text,
            re.IGNORECASE,
        )
    )
    return (
        page_tokens >= 10
        and section_cues >= 6
        and running_header_hits >= 1
    ) or (
        running_header_hits >= 3
        and page_tokens >= 15
        and section_cues >= 4
    )


def _looks_serialized_table_dump(
    text: str,
    *,
    source_type: str,
    table_role: str | None,
) -> bool:
    if source_type == "table" and table_role == "target":
        return False
    if len(text) < 220:
        return False
    numeric_tokens = re.findall(
        r"(?<![\d.])\d[\d,]*(?:\.\d+)?\s*(?:%|％|mwh|gwh|kwh|mtco2e|sf)?",
        text,
        re.IGNORECASE,
    )
    progress_labels = len(
        re.findall(
            r"\b(?:goal|target|progress|achieved)\b|(?:目标|进展|已达成)",
            text,
            re.IGNORECASE,
        )
    )
    years = set(YEAR_RE.findall(text))
    percent_count = len(PERCENT_RE.findall(text))
    return (
        len(numeric_tokens) >= 12
        or (
            progress_labels >= 2
            and len(numeric_tokens) >= 4
            and (len(years) >= 2 or percent_count >= 2)
        )
    )


def _likelihood(text: str) -> float:
    strength, verb_confidence = _verb_strength(text)
    if verb_confidence == 0.0:
        verb_confidence = 0.55 if FUTURE_HARD_RE.search(text) else 0.35

    category_matches = _category_matches(text)
    has_quantity = bool(QUANTITY_RE.search(text) or PERCENT_RE.search(text))
    has_year = bool(YEAR_RE.search(text))
    score = 0.20 + (verb_confidence * 0.24)
    if strength == "strong":
        score += 0.12
    elif strength == "weak":
        score -= 0.03
    if category_matches:
        score += 0.12
    if has_quantity:
        score += 0.12
    if has_year:
        score += 0.08
    if re.search(r"scope\s*[123]|范围[一二三123]", text, re.IGNORECASE):
        score += 0.04
    return round(min(1.0, max(0.0, score)), 4)


def _excerpt(text: str, limit: int = 360) -> str:
    clean = " ".join(text.split())
    return clean if len(clean) <= limit else clean[: limit - 1].rstrip() + "…"


def _evidence(
    block: DocumentBlock, text: str, unit_index: int | None = None
) -> EvidenceSpan:
    return EvidenceSpan(
        block_id=block.block_id,
        paragraph_index=block.paragraph_index,
        unit_index=unit_index,
        page_number=block.page_number,
        section=block.section,
        source_type=block.source_type,
        table_role=block.table_role,
        text=text,
        excerpt=_excerpt(text),
    )


def _find_nearby_year(
    text: str, anchors: Iterable[str], radius: int = 36
) -> int | None:
    lower = text.casefold()
    for anchor in anchors:
        start = 0
        anchor_lower = anchor.casefold()
        while True:
            index = lower.find(anchor_lower, start)
            if index < 0:
                break
            window = text[max(0, index - radius) : index + len(anchor) + radius]
            years = [int(match.group(1)) for match in YEAR_RE.finditer(window)]
            if years:
                return years[0]
            start = index + len(anchor)
    return None


def _select_context_blocks(
    document: IngestedDocument,
    primary_index: int,
    primary: DocumentBlock,
) -> list[DocumentBlock]:
    selected: dict[str, DocumentBlock] = {}

    for offset in range(-3, 4):
        index = primary_index + offset
        if index < 0 or index >= len(document.blocks) or index == primary_index:
            continue
        block = document.blocks[index]
        if block.is_heading:
            continue
        same_page = (
            primary.page_number is not None and block.page_number == primary.page_number
        )
        same_text_section = (
            primary.page_number is None
            and primary.section is not None
            and block.section == primary.section
        )
        if (same_page or same_text_section) and not BOILERPLATE_RE.search(block.text):
            selected[block.block_id] = block
    return list(selected.values())


def _evidence_for_terms(
    primary_text: str,
    primary_evidence: EvidenceSpan,
    context_blocks: list[DocumentBlock],
    terms: Iterable[str],
    *,
    primary_only: bool = False,
) -> list[EvidenceSpan]:
    sources: list[EvidenceSpan] = []
    if _contains_any(primary_text, terms):
        sources.append(primary_evidence)
    if primary_only:
        return sources
    for block in context_blocks:
        for unit_index, unit in enumerate(_commitment_units(block.text), start=1):
            if _contains_any(unit, terms):
                sources.append(_evidence(block, unit, unit_index=unit_index))
    return _dedupe_evidence(sources)[:4]


def _dedupe_evidence(evidence: list[EvidenceSpan]) -> list[EvidenceSpan]:
    seen: set[tuple[str, int | None, str]] = set()
    result: list[EvidenceSpan] = []
    for item in evidence:
        key = (item.block_id, item.unit_index, item.text[:120])
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result


def _infer_context_target_year(
    text: str,
    context_blocks: list[DocumentBlock],
    target_percentages: list[float],
    excluded_years: set[int] | None = None,
    page_blocks: list[DocumentBlock] | None = None,
) -> int | None:
    primary_goals = _goal_keys(text)
    primary_percentages = set(target_percentages)
    candidates: list[int] = []
    for block in context_blocks:
        if BOILERPLATE_RE.search(block.text):
            continue
        if re.search(
            r"\b(?:progress|status|report|environmental report|page)\b|进展|状态",
            block.text,
            re.IGNORECASE,
        ):
            continue
        shared_goal = bool(primary_goals & _goal_keys(block.text))
        block_percentages = {
            float(match.group(1)) for match in PERCENT_RE.finditer(block.text)
        }
        shared_percentage = bool(primary_percentages & block_percentages)
        if not shared_goal and not shared_percentage:
            continue
        for unit in _commitment_units(block.text):
            if not TARGET_YEAR_CONTEXT_RE.search(unit):
                continue
            candidates.extend(
                int(match.group(1))
                for match in YEAR_RE.finditer(unit)
                if int(match.group(1)) not in (excluded_years or set())
            )
    if not candidates and page_blocks:
        for index, block in enumerate(page_blocks):
            if re.search(
                r"\b(?:progress|status|report|environmental report|page)\b|"
                r"进展|状态",
                block.text,
                re.IGNORECASE,
            ):
                continue
            if not re.fullmatch(
                r"(?:FY)?\d{2,4}",
                block.text.strip(),
                re.IGNORECASE,
            ):
                continue
            years = [
                int(match.group(1))
                for match in YEAR_RE.finditer(block.text)
                if int(match.group(1)) not in (excluded_years or set())
            ]
            if not years:
                continue
            window = page_blocks[max(0, index - 8) : index + 9]
            has_target_marker = any(
                item.text.strip().casefold() in {"target", "targets", "目标"}
                for item in window
            )
            has_shared_goal = any(
                primary_goals & _goal_keys(item.text) for item in window
            )
            if has_target_marker and has_shared_goal:
                candidates.extend(years)
    return max(candidates) if candidates else None


def _target_percentages(text: str) -> list[float]:
    scored: dict[float, int] = {}
    for match in PERCENT_RE.finditer(text):
        value = float(match.group(1))
        if not 0 <= value <= 1000:
            continue
        before = text[max(0, match.start() - 70) : match.start()]
        after = text[match.end() : min(len(text), match.end() + 120)]
        score = 0
        if re.search(r"\btargets?\b|\bgoals?\b", after[:45], re.IGNORECASE):
            score += 4
        if re.search(
            r"\b(?:aim(?:s|ing)?\s+(?:for|to|at)|expected|ensure|require|"
            r"commitment)\b",
            before[-60:] + after[:60],
            re.IGNORECASE,
        ):
            score += 3
        if re.search(
            r"\b(?:by|before|no later than)\s+(?:the\s+)?(?:end\s+of\s+)?"
            r"(?:19|20)\d{2}\b",
            before[-80:] + after[:120],
            re.IGNORECASE,
        ):
            score += 2
        if score:
            scored[value] = max(scored.get(value, 0), score)
    if scored:
        best = max(scored.values())
        return sorted(value for value, score in scored.items() if score == best)

    values: set[float] = set()
    reduction_context = re.compile(
        r"(?:reduce|cut|lower|decrease|减少|降低|削减|下降)"
        r"[^。；;.!?]{0,48}?(\d{1,3}(?:\.\d+)?)\s*"
        r"(?:%|％|percent\b)",
        re.IGNORECASE,
    )
    for match in reduction_context.finditer(text):
        value = float(match.group(1))
        if 0 <= value <= 1000:
            values.add(value)
    if values:
        return sorted(values)

    for match in PERCENT_RE.finditer(text):
        value = float(match.group(1))
        window = text[max(0, match.start() - 60) : min(len(text), match.end() + 60)]
        if 0 <= value <= 1000 and re.search(
            r"target|goal|aim|expected|ensure|require|commit|reduce|cut|"
            r"recycled|renewable|waste|water|emission|footprint|scope|"
            r"energy|circular|packaging|SAF|减排|目标|降低|回收|可再生|"
            r"废弃物|水|能源|循环|包装",
            window,
            re.IGNORECASE,
        ):
            values.add(value)
    return sorted(values)


def _extract_facts(
    text: str,
    primary_evidence: EvidenceSpan,
    context_blocks: list[DocumentBlock],
    primary_block_text: str | None = None,
    page_blocks: list[DocumentBlock] | None = None,
) -> tuple[CommitmentFacts, dict[str, list[EvidenceSpan]]]:
    pack = load_rule_pack()
    years = [int(match.group(1)) for match in YEAR_RE.finditer(text)]
    baseline_match = BASELINE_YEAR_RE.search(text)
    baseline_is_explicit = baseline_match is not None
    baseline_year = (
        next(
            (
                int(value)
                for value in baseline_match.groups()
                if value is not None
            ),
            None,
        )
        if baseline_match
        else _find_nearby_year(
            text,
            ("baseline", "base year", "基准年", "基准线", "以", "compared with", "较"),
        )
    )
    if baseline_year is None:
        baseline_contexts = [
            *([primary_block_text] if primary_block_text and primary_block_text != text else []),
            *(block.text for block in context_blocks),
        ]
        for baseline_context in baseline_contexts:
            context_baseline = BASELINE_YEAR_RE.search(baseline_context)
            if context_baseline:
                baseline_is_explicit = True
                baseline_year = next(
                    (
                        int(value)
                        for value in context_baseline.groups()
                        if value is not None
                    ),
                    None,
                )
                if baseline_year is not None:
                    break
    if baseline_year not in years and not baseline_is_explicit:
        baseline_year = None

    target_year_matches = list(TARGET_YEAR_CONTEXT_RE.finditer(text))
    for match in re.finditer(
        r"\b(?:targets?|goals?|aim(?:s|ing)?)\b",
        text,
        re.IGNORECASE,
    ):
        target_year_matches.append(
            re.search(
                r".{0,28}",
                text[max(0, match.start() - 28) : match.end() + 28],
            )
        )
    target_years = sorted(
        {
            int(year_match.group(1))
            for match in target_year_matches
            if match is not None
            for year_match in YEAR_RE.finditer(match.group(0))
            if int(year_match.group(1)) != baseline_year
        }
    )
    if not target_years:
        target_years = [
            year
            for year in years
            if year != baseline_year and year >= datetime.now(UTC).year
        ]
    target_year = max(target_years) if target_years else None

    target_percentages = _target_percentages(text)

    recurring_frequency = re.search(
        r"\b(?:each\s+year|every\s+year(?:\s+after)?|annual(?:ly)?|"
        r"quarterly|semi-?annual|monthly)\b|(?:每年|年度|每季度|每半年)",
        text,
        re.IGNORECASE,
    )
    if target_year is None and recurring_frequency is None:
        inference_blocks = list(context_blocks)
        if primary_block_text and primary_block_text != text:
            inference_blocks.insert(
                0,
                DocumentBlock(
                    block_id=primary_evidence.block_id,
                    text=primary_block_text,
                    paragraph_index=primary_evidence.paragraph_index,
                    page_number=primary_evidence.page_number,
                    section=primary_evidence.section,
                    source_type=primary_evidence.source_type,
                    table_role=primary_evidence.table_role,
                ),
            )
        target_year = _infer_context_target_year(
            text,
            inference_blocks,
            target_percentages,
            {baseline_year} if baseline_year is not None else None,
            page_blocks,
        )
    milestone_years = sorted(
        {year for year in years if year != baseline_year and year != target_year}
    )

    scopes = sorted(
        {
            scope
            for scope in (
                "Scope 1",
                "Scope 2",
                "Scope 3",
                "范围一",
                "范围二",
                "范围三",
                "范围1",
                "范围2",
                "范围3",
            )
            if scope.casefold() in text.casefold()
        }
    )
    standards = []
    for standard, terms in pack["standards"].items():
        if _contains_any(text, terms) or any(
            _contains_any(block.text, terms) for block in context_blocks
        ):
            standards.append(standard)

    sources: dict[str, list[EvidenceSpan]] = {}
    sources["quantitative"] = (
        [primary_evidence]
        if QUANTITY_RE.search(text) or PERCENT_RE.search(text)
        else []
    )
    sources["baseline"] = [primary_evidence] if baseline_year else []
    sources["scope"] = [primary_evidence] if scopes else []
    sources["timeframe"] = [primary_evidence] if target_year or milestone_years else []
    sources["owner"] = _evidence_for_terms(
        text, primary_evidence, context_blocks, pack["owners"]
    )
    sources["standards"] = _evidence_for_terms(
        text,
        primary_evidence,
        context_blocks,
        [term for terms in pack["standards"].values() for term in terms],
    )
    sources["assurance"] = _evidence_for_terms(
        text, primary_evidence, context_blocks, pack["assurance_terms"]
    )
    sources["reporting"] = _evidence_for_terms(
        text, primary_evidence, context_blocks, pack["reporting_terms"]
    )
    sources["binding"] = _evidence_for_terms(
        text, primary_evidence, context_blocks, pack["binding_terms"]
    )
    sources["remedy"] = _evidence_for_terms(
        text, primary_evidence, context_blocks, pack["remedy_terms"]
    )
    sources["review"] = _evidence_for_terms(
        text, primary_evidence, context_blocks, pack["review_terms"]
    )
    sources["trigger"] = _evidence_for_terms(
        text, primary_evidence, context_blocks, pack["revision_trigger_terms"]
    )
    sources["withdrawal"] = _evidence_for_terms(
        text, primary_evidence, context_blocks, pack["withdrawal_terms"]
    )
    sources["mitigation"] = _evidence_for_terms(
        text, primary_evidence, context_blocks, pack["mitigation_terms"]
    )
    sources["conditional"] = _evidence_for_terms(
        text,
        primary_evidence,
        [],
        pack["conditional_terms"],
        primary_only=True,
    )
    sources["method"] = _evidence_for_terms(
        text, primary_evidence, context_blocks, pack["method_terms"]
    )
    sources["staged"] = _evidence_for_terms(
        text, primary_evidence, context_blocks, pack["staged_terms"]
    )

    facts = CommitmentFacts(
        quantitative_expressions=[
            match.group(0) for match in QUANTITY_RE.finditer(text)
        ],
        target_percentages=sorted(set(target_percentages)),
        baseline_year=baseline_year,
        target_year=target_year,
        all_years=sorted(
            set(years)
            | ({target_year} if target_year is not None else set())
            | ({baseline_year} if baseline_year is not None else set())
        ),
        milestone_years=milestone_years,
        scopes_covered=scopes,
        reporting_standards=standards,
        responsible_bodies=_contains_any(text, pack["owners"])
        or [
            phrase
            for block in context_blocks
            for phrase in _contains_any(block.text, pack["owners"])
        ],
        assurance_terms=_contains_any(text, pack["assurance_terms"])
        or [
            phrase
            for block in context_blocks
            for phrase in _contains_any(block.text, pack["assurance_terms"])
        ],
        reporting_terms=_contains_any(text, pack["reporting_terms"])
        or [
            phrase
            for block in context_blocks
            for phrase in _contains_any(block.text, pack["reporting_terms"])
        ],
        binding_terms=_contains_any(text, pack["binding_terms"])
        or [
            phrase
            for block in context_blocks
            for phrase in _contains_any(block.text, pack["binding_terms"])
        ],
        remedy_terms=_contains_any(text, pack["remedy_terms"])
        or [
            phrase
            for block in context_blocks
            for phrase in _contains_any(block.text, pack["remedy_terms"])
        ],
        review_terms=_contains_any(text, pack["review_terms"])
        or [
            phrase
            for block in context_blocks
            for phrase in _contains_any(block.text, pack["review_terms"])
        ],
        revision_trigger_terms=_contains_any(text, pack["revision_trigger_terms"])
        or [
            phrase
            for block in context_blocks
            for phrase in _contains_any(block.text, pack["revision_trigger_terms"])
        ],
        withdrawal_terms=_contains_any(text, pack["withdrawal_terms"])
        or [
            phrase
            for block in context_blocks
            for phrase in _contains_any(block.text, pack["withdrawal_terms"])
        ],
        mitigation_terms=_contains_any(text, pack["mitigation_terms"])
        or [
            phrase
            for block in context_blocks
            for phrase in _contains_any(block.text, pack["mitigation_terms"])
        ],
        conditional_terms=_contains_any(text, pack["conditional_terms"]),
        method_terms=_contains_any(text, pack["method_terms"])
        or [
            phrase
            for block in context_blocks
            for phrase in _contains_any(block.text, pack["method_terms"])
        ],
        staged_terms=_contains_any(text, pack["staged_terms"]),
    )
    return facts, sources


def _themes(text: str) -> set[str]:
    return {name for name, pattern in THEME_PATTERNS.items() if pattern.search(text)}


def _normalized(text: str) -> str:
    return re.sub(r"\s+", " ", text.casefold()).strip(" .。;；:：")


def _clean_candidate_unit(text: str) -> str:
    clean = " ".join(text.split()).strip()
    clean = re.sub(
        r"^(?:\d+(?:\.\d+)?\s*)?(?:L|m3|m³|kWh|MWh|GWh|MW|GW)"
        r"\s*/\s*(?:kWh|MWh|GWh|year|yr),\s+(?=(?:our|we|microsoft|company)\b)",
        "",
        clean,
        flags=re.IGNORECASE,
    )
    if clean and clean[0].islower():
        clean = clean[0].upper() + clean[1:]
    return clean.strip()


def _reading_order_corruption(text: str) -> bool:
    known_labels = re.findall(
        r"\b[A-H]\s+(?:Capital Goods|Fuel- and Energy-Related Activities|"
        r"Business Travel|Employee Commuting|Use of Sold Products|"
        r"Waste Generated in Operations|Downstream Transportation)\b",
        text,
        re.IGNORECASE,
    )
    concatenated_words = re.findall(r"[a-z]{3,}[A-Z][a-z]{3,}", text)
    if len(known_labels) >= 2:
        return True
    if len(concatenated_words) >= 2:
        return True
    return bool(
        re.search(
            r"(?:GoodsWe|Activities\s*\(Market-Based\)stronger|"
            r"stronger partnerships, and access to Conduct|"
            r"our depends not only on supplier action)",
            text,
            re.IGNORECASE,
        )
    )


def _goal_keys(text: str) -> set[str]:
    patterns = {
        "net_zero": r"net[\s-]+zero|净零",
        "carbon_neutral": r"carbon[\s-]+neutral|碳中和",
        "emissions_reduction": (
            r"\b(?:reduce|reducing|reduction|cut|lower)\b[^.]{0,100}"
            r"\b(?:emissions?|carbon\s+footprint)\b|"
            r"\b(?:emissions?|carbon\s+footprint)\b[^.]{0,100}"
            r"\b(?:reduce|reducing|reduction|cut|lower)\b"
        ),
        "sustainable_choices": r"sustainable choices?",
        "one_gigaton": r"\b1\s*gigaton\b|\b1\s*GT\b",
        "absolute_emissions_reduction": (
            r"\babsolute\b.{0,100}\bemissions?\b.{0,100}\b(?:reduction|reduce)\b|"
            r"\b(?:reduction|reduce)\b.{0,100}\babsolute\b.{0,80}\bemissions?\b"
        ),
        "carbon_free_247": (
            r"(?:carbon-free energy[^.]{0,100}(?:24/7|24 hours a day|365 days)|"
            r"(?:24/7|24 hours a day|365 days)[^.]{0,100}carbon-free energy)"
        ),
        "carbon_negative": r"carbon[\s-]+negative|负碳",
        "water_positive": r"water[\s-]+positive|水正效益",
        "water_replenishment": (r"replenish[^.]{0,100}water|water[^.]{0,100}replenish"),
        "water_efficiency_target": r"water usage effectiveness|\bWUE\b",
        "zero_waste": r"zero[\s-]+waste|零废弃",
        "food_waste_landfill": r"food\s+waste.{0,80}landfill|landfill.{0,80}food\s+waste",
        "hot_rolling_emission_intensity": (
            r"(?:emission|decarboni[sz]ation)?\s*intensity.{0,120}"
            r"(?:hot[\s-]+rolled|hot[\s-]+rolling)|"
            r"(?:hot[\s-]+rolled|hot[\s-]+rolling).{0,120}"
            r"(?:emission|decarboni[sz]ation)?\s*intensity"
        ),
        "scope12_30pct_2021": (
            r"30\s*(?:%|percent)\s+(?:reduction|reduce).{0,120}"
            r"scope\s*1.{0,40}scope\s*2.{0,120}2021|"
            r"scope\s*1.{0,40}scope\s*2.{0,120}30\s*(?:%|percent)"
        ),
        "energy_efficiency_50pct_2030_2009": (
            r"energy\s+efficiency.{0,120}50\s*(?:%|percent).{0,120}"
            r"(?:2030|2009)|"
            r"(?:2030|2009).{0,120}50\s*(?:%|percent).{0,80}energy\s+efficiency"
        ),
        "hot_rolling_renewable_electricity": (
            r"renewable\s+(?:energy|electricity).{0,120}"
            r"(?:hot[\s-]+rolling|hot[\s-]+rolled)|"
            r"(?:hot[\s-]+rolling|hot[\s-]+rolled).{0,120}"
            r"renewable\s+(?:energy|electricity)"
        ),
        "new_steelmaking_renewable_electricity": (
            r"(?:new\s+steelmaking\s+facility|new\s+steel\s+plant).{0,100}"
            r"renewable|renewable.{0,100}new\s+steelmaking\s+facility"
        ),
        "operational_waste_diversion": (
            r"operational waste diversion|waste across campuses|"
            r"construction and demolition waste"
        ),
        "cloud_hardware_circularity": (
            r"reuse and recycling rate (?:for|across) "
            r"(?:servers|components|decommissioned)|cloud hardware|"
            r"decommissioned hardware"
        ),
        "ecosystem_land": (
            r"protect(?:ing)?\s+more\s+land|more\s+land\s+than\s+we\s+use|"
            r"protect\s+ecosystems?"
        ),
        "circular_rack_packaging": r"(?:rack|server)[^.]{0,80}packaging|packaging[^.]{0,80}(?:rack|server)",
        "recycled_device_content": r"devices?[^.]{0,100}recycled|recycled[^.]{0,100}devices?",
        "plastic_free_packaging": (
            r"plastic[-\s]+free.{0,80}packaging|"
            r"remove\s+plastics?.{0,80}packaging"
        ),
        "supplier_clean_energy": (
            r"supplier.{0,100}(?:clean\s+electricity|renewable\s+electricity)|"
            r"clean\s+electricity.{0,100}supplier"
        ),
        "supplier_net_zero_engagement": (
            r"(?:vendors?|suppliers?).{0,120}(?:declare|set).{0,60}"
            r"net[\s-]+zero.{0,80}\b(?:2026|2035)\b|"
            r"100\s*(?:%|percent)\s+of\s+(?:them|vendors?|suppliers?).{0,100}"
            r"net[\s-]+zero"
        ),
        "supplier_water_reuse": (
            r"supplier.{0,100}water.{0,100}reuse|water\s+reuse\s+rate"
        ),
        "aws_standard": r"aws\s+standard|alliance\s+for\s+water\s+stewardship",
        "true_certification": r"\bTRUE\s+certification\b",
        "five_gigawatt_cfe": r"\b5\s*(?:GW|gigawatts?)\b.{0,80}carbon-free energy",
        "product_clean_energy_match": (
            r"(?:match\s+(?:100\s*(?:%|percent)\s+of\s+)?(?:our\s+)?"
            r"product\s+energy\s+use.{0,80}clean\s+energy|"
            r"generate\s+enough\s+clean\s+energy\s+to\s+match.{0,100}"
            r"(?:electricity\s+consumption|product\s+energy))"
        ),
    }
    keys = {
        key
        for key, pattern in patterns.items()
        if re.search(pattern, text, re.IGNORECASE)
    }
    if re.search(r"\bnew\s+steelmaking\s+facility\b", text, re.IGNORECASE):
        keys.discard("hot_rolling_renewable_electricity")
    return keys


def _scope_tokens(text: str) -> set[str]:
    scope_patterns = {
        "data_centers": r"data cent(?:er|re)s?",
        "manufacturing": r"manufactur|final assembly",
        "offices": r"\boffices?\b",
        "campuses": r"\bcampuses?\b",
        "suppliers": r"\bsuppliers?\b|supply chain",
        "packaging": r"\bpackaging\b",
        "devices": r"\bdevices?\b|consumer hardware",
        "fleet": r"\bfleet\b",
        "communities": r"\bcommunities\b",
    }
    return {
        key
        for key, pattern in scope_patterns.items()
        if re.search(pattern, text, re.IGNORECASE)
    }


def _is_duplicate(left: CommitmentRecord, right: CommitmentRecord) -> bool:
    if left.category != right.category:
        return False
    left_scopes = set(left.facts.scopes_covered)
    right_scopes = set(right.facts.scopes_covered)
    if left_scopes and right_scopes and left_scopes.isdisjoint(right_scopes):
        return False
    normalized_left = _normalized(left.text)
    normalized_right = _normalized(right.text)
    shared_goals = _goal_keys(left.text) & _goal_keys(right.text)
    left_percentages = set(left.facts.target_percentages)
    right_percentages = set(right.facts.target_percentages)
    similarity = SequenceMatcher(None, normalized_left, normalized_right).ratio()
    left_scopes_text = _scope_tokens(left.text)
    right_scopes_text = _scope_tokens(right.text)
    if (
        left_scopes_text
        and right_scopes_text
        and not left_scopes_text & right_scopes_text
    ):
        return False
    common_themes = _themes(left.text) & _themes(right.text)
    common_years = set(left.facts.all_years) & set(right.facts.all_years)
    left_target_years = {
        year
        for year in (left.facts.target_year, *left.facts.milestone_years)
        if year is not None
    }
    right_target_years = {
        year
        for year in (right.facts.target_year, *right.facts.milestone_years)
        if year is not None
    }
    timeline_compatible = (
        left.facts.target_year == right.facts.target_year
        or bool(left_target_years & right_target_years)
        or left.facts.target_year is None
        or right.facts.target_year is None
        or any(year >= datetime.now(UTC).year for year in common_years)
        or (
            left.facts.target_year is None
            and right.facts.target_year is None
            and similarity >= 0.65
        )
    )
    strong_shared_goal = any(
        goal.startswith(
            (
                "supplier_",
                "water_",
                "product_",
                "plastic_",
                "recycled_",
                "circular_",
                "five_",
                "aws_",
                "true_",
                "food_",
                "hot_rolling_",
                "new_steelmaking_",
                "scope12_",
                "energy_efficiency_",
            )
        )
        for goal in shared_goals
    )
    strong_timeline_anchored = (
        left.facts.target_year is not None
        and right.facts.target_year is not None
        and (
            left.facts.target_year == right.facts.target_year
            or bool(left_target_years & right_target_years)
        )
    )
    percentages_compatible = (
        not (left_percentages and right_percentages)
        or bool(left_percentages & right_percentages)
        or (strong_shared_goal and strong_timeline_anchored)
    )
    timeline_compatible = timeline_compatible or (
        strong_shared_goal
        and bool(left_percentages & right_percentages)
    )
    if left_percentages and right_percentages and not percentages_compatible:
        return False
    if (
        bool(shared_goals)
        and timeline_compatible
        and percentages_compatible
        and (shared_goals != {"zero_waste"} or similarity >= 0.45)
    ):
        return True

    if normalized_left in normalized_right or normalized_right in normalized_left:
        length_ratio = min(len(normalized_left), len(normalized_right)) / max(
            len(normalized_left), len(normalized_right)
        )
        if length_ratio >= 0.65:
            return True

    if (
        percentages_compatible
        and timeline_compatible
        and (
            bool(shared_goals)
            or bool(common_themes)
            or similarity >= 0.62
        )
        and bool(left_percentages and right_percentages)
    ):
        return True

    if (
        {"plastics_removal", "zero_waste"} & common_themes
        and left.facts.target_year is not None
        and left.facts.target_year == right.facts.target_year
        and similarity >= 0.25
    ):
        return True
    if (
        len(common_themes) >= 2
        and left.facts.target_year is not None
        and left.facts.target_year == right.facts.target_year
        and similarity >= 0.30
    ):
        return True
    if common_themes and common_years and similarity >= 0.55:
        return True
    if shared_goals and timeline_compatible and similarity >= 0.72:
        return True
    if common_themes and timeline_compatible and similarity >= 0.78:
        return True
    return similarity >= 0.90


def _candidate_key(document: IngestedDocument, record: CommitmentRecord) -> str:
    page = record.evidence.page_number or 0
    digest = hashlib.sha256(
        f"{document.sha256}|{page}|{_normalized(record.text)}".encode()
    ).hexdigest()[:12]
    return f"{document.sha256[:10]}-p{page:03d}-{digest}"


def _fact_completeness(record: CommitmentRecord) -> int:
    facts = record.facts
    return sum(
        (
            facts.target_year is not None,
            facts.baseline_year is not None,
            bool(facts.target_percentages),
            bool(facts.scopes_covered),
            bool(facts.milestone_years),
        )
    )


def _merge_facts(left: CommitmentFacts, right: CommitmentFacts) -> CommitmentFacts:
    list_fields = (
        "quantitative_expressions",
        "target_percentages",
        "all_years",
        "milestone_years",
        "scopes_covered",
        "reporting_standards",
        "responsible_bodies",
        "assurance_terms",
        "reporting_terms",
        "binding_terms",
        "remedy_terms",
        "review_terms",
        "revision_trigger_terms",
        "withdrawal_terms",
        "mitigation_terms",
        "conditional_terms",
        "method_terms",
        "staged_terms",
    )
    updates: dict[str, object] = {}
    for field_name in list_fields:
        updates[field_name] = list(
            dict.fromkeys(
                [
                    *getattr(left, field_name),
                    *getattr(right, field_name),
                ]
            )
        )
    for field_name in ("baseline_year", "target_year"):
        updates[field_name] = getattr(left, field_name) or getattr(right, field_name)
    return left.model_copy(update=updates)


def _deduplicate(records: list[CommitmentRecord]) -> list[CommitmentRecord]:
    unique: list[CommitmentRecord] = []
    for record in records:
        duplicate = next(
            (existing for existing in unique if _is_duplicate(existing, record)),
            None,
        )
        if duplicate is None:
            unique.append(record)
        else:
            previous_facts = duplicate.facts.model_copy(deep=True)
            previous_evidence_by_fact = {
                key: list(values) for key, values in duplicate.evidence_by_fact.items()
            }
            previous_related = list(duplicate.related_evidence)
            replace = (
                (
                    record.evidence.source_type == "table"
                    and duplicate.evidence.source_type != "table"
                )
                or (
                    _normalized(duplicate.text) in _normalized(record.text)
                    and len(record.text) > len(duplicate.text) + 15
                )
                or _fact_completeness(record) > _fact_completeness(duplicate)
            )
            if replace:
                duplicate.duplicate_evidence.append(duplicate.evidence)
                duplicate.evidence = record.evidence
                duplicate.text = record.text
                duplicate.extraction_confidence = record.extraction_confidence
                duplicate.evidence_by_fact = record.evidence_by_fact
                duplicate.related_evidence = record.related_evidence
            else:
                duplicate.duplicate_evidence.append(record.evidence)
            duplicate.facts = _merge_facts(previous_facts, record.facts)
            for key, values in previous_evidence_by_fact.items():
                duplicate.evidence_by_fact.setdefault(key, [])
                duplicate.evidence_by_fact[key] = _dedupe_evidence(
                    [*duplicate.evidence_by_fact[key], *values]
                )
            for key, values in record.evidence_by_fact.items():
                duplicate.evidence_by_fact.setdefault(key, [])
                duplicate.evidence_by_fact[key] = _dedupe_evidence(
                    [*duplicate.evidence_by_fact[key], *values]
                )
            duplicate.related_evidence = _dedupe_evidence(
                [*duplicate.related_evidence, *previous_related]
            )
            duplicate.duplicate_evidence = _dedupe_evidence(
                duplicate.duplicate_evidence
            )
    for index, record in enumerate(unique, start=1):
        record.commitment_id = f"c{index:03d}"
    return unique


def extract_commitments(document: IngestedDocument) -> list[CommitmentRecord]:
    records: list[CommitmentRecord] = []
    seen: set[str] = set()
    sequence = 0
    page_blocks: dict[int, list[DocumentBlock]] = {}
    for block in document.blocks:
        if block.page_number is not None:
            page_blocks.setdefault(block.page_number, []).append(block)

    for block_index, block in enumerate(document.blocks):
        if block.is_heading or block.table_role == "progress":
            continue
        block_target_years = {
            int(year_match.group(1))
            for target_match in TARGET_YEAR_CONTEXT_RE.finditer(block.text)
            for year_match in YEAR_RE.finditer(target_match.group(0))
        }
        if (
            block_target_years
            and max(block_target_years) < datetime.now(UTC).year
            and not re.search(
                r"\b(?:every\s+year\s+after|annual|annually)\b|每年",
                block.text,
                re.IGNORECASE,
            )
        ):
            continue
        for unit_index, unit in enumerate(_commitment_units(block.text), start=1):
            unit = _clean_candidate_unit(unit)
            if re.match(r"^(?:目标进展|进展\s*[：:])", unit):
                continue
            if (
                block.table_role != "target"
                and PROGRESS_START_RE.match(unit)
                and not FUTURE_HARD_RE.search(unit)
                and not (
                    TARGET_REFERENCE_RE.search(unit)
                    and (PERCENT_RE.search(unit) or QUANTITY_RE.search(unit))
                )
            ):
                continue
            if _reading_order_corruption(unit):
                continue
            if len(unit) < 8 or not _classify_statement(
                unit,
                section=block.section,
                source_type=block.source_type,
                table_role=block.table_role,
                block_text=block.text,
            ):
                continue
            normalized = _normalized(unit)
            if normalized in seen:
                continue
            seen.add(normalized)

            sequence += 1
            strength, _ = _verb_strength(unit)
            category, subcategory_label = _choose_category(unit)
            primary_evidence = _evidence(block, unit, unit_index=unit_index)
            context_blocks = _select_context_blocks(document, block_index, block)
            facts, evidence_by_fact = _extract_facts(
                unit,
                primary_evidence,
                context_blocks,
                block.text,
                page_blocks.get(block.page_number or -1, []),
            )
            related_evidence = _dedupe_evidence(
                [
                    source
                    for sources in evidence_by_fact.values()
                    for source in sources
                    if source.text != primary_evidence.text
                ]
            )
            records.append(
                CommitmentRecord(
                    commitment_id=f"c{sequence:03d}",
                    candidate_key="",
                    text=unit,
                    strength=strength,
                    extraction_confidence=_likelihood(unit),
                    category=category[0],
                    subcategory=subcategory_label,
                    evidence=primary_evidence,
                    related_evidence=related_evidence,
                    evidence_by_fact=evidence_by_fact,
                    facts=facts,
                )
            )

    commitments = _deduplicate(records)
    for _ in range(3):
        deduplicated = _deduplicate(commitments)
        if len(deduplicated) == len(commitments):
            break
        commitments = deduplicated
    for record in commitments:
        record.candidate_key = _candidate_key(document, record)
    return commitments
