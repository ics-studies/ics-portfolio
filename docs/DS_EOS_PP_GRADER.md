# DS-EOS PP-Grader Research Prototype

The complete DS-EOS five-module local reference is documented in
[`DS_EOS_SYSTEM.md`](DS_EOS_SYSTEM.md). PP-Grader remains the planetary-
protection module and is not the whole DS-EOS product.

Status: local research prototype, not a compliance certification.

`ics_ds_eos` implements the narrow DS-EOS module agreed for initial
validation: planetary-protection triage for a target body and mission profile.
It does not decide whether a mission is legally permitted.

## Inputs and outputs

Inputs:

- target-body habitability, life probability, uncertainty, ecological
  fragility, biosignatures and special-region status;
- mission type, contact depth, bioburden, sterilization, sample return and
  containment information.

Outputs:

- an ICS nine-level classification (`PP-0` to `PP-8`);
- a broad COSPAR category analogue;
- applied-rule trace and redline findings;
- required evidence and warnings;
- MIT/C-IRB review thresholds;
- a `PortableAuditRecord` with the same evidence-grade structure used by the
  AI and ESG audit products.

The nine-level scale is an ICS research method. It is not a replacement for
the official COSPAR categories or a planetary-protection officer's judgment.

## Run locally

```powershell
python -m ics_ds_eos --input examples\pp_grader_mars_sample.json
python -m ics_ds_eos `
  --input examples\pp_grader_mars_sample.json `
  --format core
```

After editable installation, the packaged entry point is:

```powershell
ds-eos-pp-grader --input examples\pp_grader_mars_sample.json
```

## Evidence boundary

The calculator is conditional on asserted input facts. It does not prove that
the target has a particular life probability, that sterilization occurred, or
that a containment facility is valid. When converting to a portable audit
record, missing input evidence remains `asserted`; documented or operational
grades require supplied evidence records.

## Mandatory claim boundary

This module must not be described as:

- a COSPAR compliance certificate;
- an automatic launch or sample-return approval;
- an operational planetary-protection decision system;
- evidence that input data or biosignature claims are true;
- a product ready for NASA, ESA, COSPAR or insurer reliance.

Before any paid or external use, the rule corpus, public cases and thresholds
must receive domain-expert review.
