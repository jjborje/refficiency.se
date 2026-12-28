---
title: "E-ledger explainer"
summary: "Kaplan and Ramanna’s carbon accounting as double-entry bookkeeping. Step through nine transactions, from a steel mill’s emissions to a CO₂ leak, and see every debit and credit land in its T‑account."
date: 2026-12-22
lang: en
---

## What the explainer adds to the standard

The E-ledger explainer is based on the E-liability proto-standard (v2.2.1, August 2025), the E-asset proto-standard (v1.2.5, June 2026) and Kaplan & Ramanna's papers on E-ledgers (2025, 2026). Where those documents are silent or general, the explainer fills the gaps as described below. It also offers two variants that deliberately depart from the standard.

### Additions and interpretations in the Standard version

These follow the standards' logic, but the two proto-standards do not write them out in full.

#### GCE emissions column

The E-asset standard names only two subaccounts of geological carbon equity (GCE): “tradable” and “nettable”. The E-liability standard just says direct emissions are debited to “the GCE account”. The separate **GCE emissions** column is our label, used to keep emissions apart from removals in the picture.

#### Netted amounts stay with the netting entity

When Steel Co. sells its products, only the net E-liability (100 − 40 = 60 t) is transferred to Country X. The gross 40 t and the matching contra account stay on Steel Co.'s books. The proto-standards do not spell this out, but Kaplan and Ramanna do (2026, page 8): the net amount is assigned to products and passed on to customers, while the contra accounts preserve the gross amounts so that a netting can be reversed.

A netted E-asset stays tied to that netting. It cannot be traded or used again (E-asset standard, pages 12 and 20), so the same removal is never counted twice.

#### The leaked tonnes pass down the value chain (step 9)

The E-asset standard says that if a netted E-asset is impaired, the entity that did the netting, not its customers, must reverse it (page 36). It must then either replace the lost coverage with new E-assets or carry the E-liability forward, to be allocated to future products (page 37).

We show the second route. Steel Co. allocates the 10 t to its next products and transfers them to Country X when it sells those products, in line with principles 7 and 10 of the E-liability standard. Neither standard writes out a journal entry for this case, so we use the same one as for the sale in step 6. Earlier sales are not restated.

#### Simplifications

- Opening balances are zero.
- Mass-period units (one unit per storage year, with at least 1,000 years of coverage required for netting) are collapsed into a single figure.
- Steel Co.'s product-level E-liability accounts are merged into one account.
- Removal Co.'s own operating emissions are left out.
- The GCE is a single account and is not split into rock, soil, ocean and forest stores.
- All of Steel Co.'s sales go to consumers in Country X.

### Variant “Nettable only” (departs from the standard)

- The **tradable class of E-asset is removed**. A removal is recognised as an E-asset only once the CO₂ is actually stored, and it can then be used for netting straight away.
- No reclassification is needed, so **step 4 has no entry**.

**What is lost**

- Removals cannot be recognised, financed or traded on the E-ledger before they are stored.

### Variant “Simplified” (departs from the standard)

- **No tradable class**, as in Nettable only.
- **No contra accounts** for netting. Settlement is a plain `Dr E-liabilities / Cr E-assets`. A leak is credited straight back to the netting entity's E-liabilities, against the GCE.
- **A new account, “(E-liabilities transferred out)”.** Sales to the value chain are debited here instead of to E-liabilities. This gives a running total of what has been passed on. It is not a named account in the standard, but it matches the E-liability standard's requirement that an E-ledger show the “emissions transferred out to other entities' E-ledgers” for the period.

**What is lost**

- Gross emissions and the removals used no longer show as balances; they can only be found in the transaction history. This departs from both standards: they say an E-ledger lets users determine the emissions netted out and any later impairments, and gives both gross and net positions (E-liability page 11, E-asset page 15).
- A leak is no longer tied to a specific netting entry.
- Year-by-year coverage, where netting can lapse for some storage years and not others, cannot be shown.

### The three versions side by side

<div class="stack">

| Feature | Standard | Nettable only | Simplified |
| --- | --- | --- | --- |
| E-asset classes | Tradable and nettable | One | One |
| Recognised when | Removal is probable and entitled | CO₂ is stored | CO₂ is stored |
| Netting recorded in | Contra accounts | Contra accounts | Directly against E-liabilities and E-assets |
| Leak booked as | Impairment plus reversal of netting | Impairment plus reversal of netting | Credit back to E-liabilities |
| Sales recorded in | E-liabilities | E-liabilities | E-liabilities transferred out |
| Steel Co. accounts | 5 | 4 | 3 |

</div>

All three versions balance after every step, and their master ledgers end in the same place:

Net E-assets 10 = net E-liabilities 100 + GCE (−90)

## Sources and code

- Kaplan and Ramanna, [E-ledgers Carbon Accounting](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5376839), working paper, August 2025, Table 1.
- Kaplan and Ramanna, [E-ledgers Carbon Accounting](https://doi.org/10.1287/mnsc.2025.03520), Management Science, published online 18 August 2026. The peer-reviewed version, with new example figures in Table 1.
- [E-liability proto-standard](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5427956), version 2.2.1, 20 August 2025.
- [E-asset proto-standard](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6925499), version 1.2.5, 12 June 2026. Journal entries on pages 26–28.
- Code, MIT licence: [jjborje/eledger-explainer](https://github.com/jjborje/eledger-explainer).
