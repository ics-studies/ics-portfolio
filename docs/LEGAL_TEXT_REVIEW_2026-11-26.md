# Legal Text Review

> Historical review. The current refund and cancellation terms are superseded by
> `docs/COMMERCIAL_REFUND_POLICY_2026-11-27.md`.

Date: 2026-11-26
Scope: public privacy policy, terms of service and purchase-facing language for
the two hosted audit products
Status: documentary review completed; not a legal opinion

## 1. Conclusion

The prior pages were correctly labelled as drafts and were not suitable for
unchanged use after a paid launch. The principal problems were:

- the English product pages linked to Chinese draft text;
- the controller, service role and international-processing description were
  too thin;
- lawful-basis, child, cookie, automated-analysis and complaint language was
  incomplete;
- cancellation, mandatory consumer rights, warranty, liability and dispute
  provisions were incomplete;
- the pages did not clearly separate customer-controlled uploaded content from
  account and billing data;
- business customers had no stated route to request a data-processing
  agreement; and
- the seller had no final public wording on governing law and forum.

Those issues have been corrected in the local English source for `/privacy` and
`/terms`. No external deployment was performed.

## 2. Review references

The review used the following legal and regulatory sources as reference points:

- [Regulation (EU) 2016/679 (GDPR)](https://eur-lex.europa.eu/eli/reg/2016/679/oj),
  especially Articles 6, 12-22, 28, 32 and 44-49;
- UK GDPR and Data Protection Act 2018;
- Personal Information Protection Law of the People's Republic of China,
  especially the processing-basis, notice, sensitive-information, cross-border,
  individual-rights and processor provisions;
- [California Consumer Privacy Act](https://oag.ca.gov/privacy/ccpa) as amended
  by the CPRA, including notice and deletion/correction/opt-out principles;
- [EU Consumer Rights Directive 2011/83/EU](https://eur-lex.europa.eu/eli/dir/2011/83/oj)
  and [UK Consumer Contracts Regulations 2013](https://www.legislation.gov.uk/uksi/2013/3134/contents);
- People's Republic of China Consumer Rights Protection Law and E-commerce Law;
- [Regulation (EU) 2024/1689 (AI Act)](https://eur-lex.europa.eu/eli/reg/2024/1689/oj)
  for claim boundaries; the current audit product is not described as a
  high-risk AI conformity assessment;
- [Gumroad's terms](https://gumroad.com/terms) for checkout, license and seller
  references; and
- the project's product pages, delivery limits, retention design and claims
  boundary.

This review is a documentary and product-risk review. It is not a legal opinion,
does not establish compliance in every market and does not replace advice from a
qualified lawyer or tax professional.

## 3. Corrections applied locally

### Privacy policy

- Added the operator identity, effective date and privacy contact;
- separated ICS-TEC's controller role for account data from its processor or
  service-provider role for customer-submitted documents;
- listed account, uploaded-content, billing, technical and support data;
- stated purposes and the contract, legal-obligation, legitimate-interest and
  consent bases without treating any one basis as universal;
- retained the prohibition on sale, behavioural-advertising sharing and general
  AI training on customer documents;
- separated upload, report, metadata, billing and legal-hold retention;
- identified Cloudflare, Gumroad and payment or payout providers and explained
  international processing and safeguards;
- described security controls and the limits of internet security;
- stated that the current workbench uses essential session storage rather than
  advertising cookies;
- added access, correction, deletion, restriction, portability, objection,
  consent-withdrawal and complaint routes;
- clarified that document analysis is not an automated high-impact decision
  about an individual;
- restricted the service to organisations and professional users aged 18 or
  over; and
- added a data-processing-agreement request route for business customers.

### Terms of service

- identified the operator and acceptance mechanism;
- added eligibility and authority-to-bind language;
- stated the service and professional-advice boundaries;
- added organisation, license-key and API-key responsibilities;
- added customer ownership, a limited processing licence and upload
  representations;
- required human review of findings before reliance or publication;
- listed prohibited misuse;
- clarified the role of Gumroad, Cloudflare and other third parties;
- documented monthly renewal, cancellation, taxes and the 30-day full-refund
  offer;
- preserved non-waivable consumer rights;
- added availability, suspension and termination rules;
- separated open-source and hosted-product intellectual property;
- added warranty disclaimers and a bounded liability provision;
- selected PRC law while preserving mandatory consumer protections; and
- added dispute and contact routes.

### Product-facing pages

- removed the public labels "Privacy draft" and "Terms draft";
- linked the English product pages to the English privacy and terms pages; and
- retained the statements that an audit is not assurance, legal advice,
  compliance certification or proof of greenwashing.

## 4. Issues that remain for launch

The following items cannot be finally closed by source-code editing alone:

1. Verify that the Gumroad product description, receipt and checkout identify
   the seller and contain the same 30-day refund wording.
2. Confirm Gumroad's actual merchant, tax and refund role in the relevant
   customer jurisdictions; do not describe it more narrowly or broadly than its
   live terms support.
3. Publish a public support address and a reliable response route. The current
   address is `franka328162810@gmail.com`; a branded domain mailbox is preferable
   for the final commercial version.
4. Obtain local counsel review for PRC law, cross-border personal-information
   processing, tax and consumer disputes.
5. If EU/EEA customers are actively targeted, assess whether an Article 27
   representative is required.
6. If Chinese personal information is processed at scale or transferred abroad,
   assess whether a PIPL cross-border mechanism, separate consent or personal
   information protection impact assessment is required.
7. Provide a data-processing agreement and current subprocessor list for
   business customers that upload personal information.
8. Confirm the final legal entity or sole-proprietor registration and use the
   same identity in the website, Gumroad listing, receipts and support pages.

## 5. Claims boundary

The product may say that it reviews written governance or commitment structure
with source-linked evidence and explicit uncertainty. It must not say that it:

- certifies legal compliance or AI safety;
- provides audit or assurance opinions;
- determines truthfulness, greenwashing or future performance;
- determines whether an individual is employable, insurable, creditworthy,
  politically trustworthy or legally liable;
- replaces a lawyer, auditor, domain expert, regulator or institutional
  decision-maker; or
- has been externally validated merely because its internal test suite passes.
