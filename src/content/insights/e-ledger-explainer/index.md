---
title: "E-ledger explainer"
summary: "Kaplan and Ramanna’s carbon accounting as double-entry bookkeeping. Step through nine transactions, from a steel mill’s emissions to a CO₂ leak, and see every debit and credit land in its T‑account."
date: 2026-12-22
lang: en
---

## What the explainer adds to the standard

The E-ledger explainer is based on the E-liability proto-standard (v2.2.1, August 2025), the E-asset proto-standard (v1.2.5, June 2026) and Kaplan & Ramanna's papers on E-ledgers (2025, 2026). Where those documents are silent or general, the explainer fills the gaps as described below. It also offers two variants that deliberately depart from the standard.

### Additions and interpretations in the Standard version

These follow the standard's logic but are not written out in it.

#### GCE emissions column

The E-asset standard names only two subaccounts of geological carbon equity (GCE): “tradable” and “nettable”. The E-liability standard just says direct emissions are debited to “the GCE account”. The separate **GCE emissions** column is our label, used to keep emissions apart from removals in the picture.

#### Netted amounts stay with the netting entity

When Steel Co. sells its products, only the net E-liability (100 − 40 = 60 t) is transferred to Country X. The gross 40 t and the matching contra account stay on Steel Co.'s books. The standards do not spell out how netted amounts are treated when products are sold. We chose this so that a later reversal has a netting entry to undo.

#### The leaked tonnes pass down the value chain (step 9)

The E-asset standard says that if a netted E-asset is impaired, the netting is reversed and the E-liability reappears on the entity that did the netting. It does not say what happens next. We show Steel Co. allocating the 10 t to its next products and transferring them to Country X when it sells those products. This applies the E-liability standard's general rules on allocation to outputs and transfer on sale (principles 7 and 10). Earlier sales are not restated.

The E-liability standard has two rules for similar cases (page 30). Emissions from extraordinary events, such as a large accidental leak, must be fully allocated to the entity's outputs. Emissions found to be higher after a sale can be put in a “smoothing balance” and allocated to future outputs. Neither rule mentions reversed netting, so step 9 applies them by analogy.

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

- Gross emissions and the removals used no longer show as balances; they can only be found in the transaction history. This departs from the E-liability standard too: its definition of an E-ledger (page 11) says users can determine the emissions netted out with E-assets and any later impairments, and that the ledger gives both gross and net positions.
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

- Kaplan and Ramanna, [E-ledgers Carbon Accounting](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5376839), 2025, Table 1, and their 2026 paper.
- [E-liability proto-standard](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5427956), version 2.2.1, 20 August 2025.
- [E-asset proto-standard](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6925499), version 1.2.5, June 2026. Journal entries on pages 26–28.
- Code, MIT licence: [jjborje/eledger-explainer](https://github.com/jjborje/eledger-explainer).
