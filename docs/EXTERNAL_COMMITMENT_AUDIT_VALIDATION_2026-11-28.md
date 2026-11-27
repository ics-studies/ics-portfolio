# External Commitment Audit Validation

Date: 2026-11-28

Status: PASS against the adopted external-sample quality gate

## Purpose

This validation checks whether the commitment extractor and CRV evidence
aggregator remain reliable on complete real reports rather than only synthetic
tests. It distinguishes:

- current and future commitments;
- historical achievements and time-range statistics;
- commentary, definitions and footnotes;
- target tables whose progress and target columns share a page;
- evidence that belongs to the commitment from report-wide boilerplate.

## Samples

### Regression sample

Microsoft, *2026 Environmental Sustainability Report*, 66 pages.

- Public source: `https://aka.ms/SustainabilityReport2026`
- PDF SHA-256:
  `20918e9fc4a02241f55d12f1f5b6228a832b706499f9963a1a3f91e3d3e693ba`
- Machine candidates: 12
- Unique valid commitments: 12
- Duplicates: 0
- False positives: 0
- Manual active-target reference: 12
- Targets recalled: 12
- Unique-candidate precision: 100%
- Targeted recall: 100%
- Cross-report boilerplate evidence: 0
- Expected and propagated rotated-text warnings: 6 / 6

Earlier defects removed by the repair:

- the same 2025 renewable-energy definition footnote was no longer extracted;
- carbon-negative, water-positive and operational-waste duplicates collapsed;
- the 90% operational-waste target retained its 2030 chart year;
- the 90% cloud-hardware target retained its 2025 chart year;
- report-wide legal and “revise publicly” language no longer counts as
  commitment-level binding or revision evidence.

### Holdout sample

Google, *2022 Environmental Report*, 17 pages.

- Public source:
  `https://www.gstatic.com/gumdrop/sustainability/google-2022-environmental-report.pdf`
- PDF SHA-256:
  `ee666a50db325eba073ae97344290cedb1d67ed16a29e34e366597334e9705df`
- Machine candidates: 21
- Unique valid commitments: 21
- Duplicates: 0
- False positives: 0
- Manual active-target reference: 21
- Targets recalled: 21
- Unique-candidate precision: 100%
- Targeted recall: 100%
- Cross-report boilerplate evidence: 0
- Rotated-text warnings: 0

The holdout report contains side-by-side target/progress tables. The repair
assigns table roles by geometric column instead of row proximity, which removed
historical 2021 progress statements and recovered the current targets.

## Gate thresholds

| Metric | Threshold |
|---|---:|
| Unique-candidate precision | at least 90% |
| Targeted recall | at least 85% |
| Duplicate rate | no more than 5% |
| False-positive rate | no more than 10% |
| Cross-report boilerplate evidence | 0 |
| Warning propagation | 100% |

Both samples pass.

## Claim boundary

This is a bounded manual validation of the explicit commitment and target sets
reviewed in two public reports. It is not independent research validation,
assurance, legal advice, proof of environmental performance or a guarantee that
every commitment in every report will be found.

The PDFs and machine outputs remain local test artifacts. They are not part of
the public software package.
