# Claims: approved wording and what is still pending

Every claim on a slide is either Approved (reuse the wording below exactly) or Pending (allowed on the slide, logged in the change file for sign-off by Mat, the CSO or the lab director). Nothing is marked Pending on the slide itself. If the claims document in the project is newer than this list, it wins; tell Mat this file is out of date.

## Approved wording (clinic deck v1, PER2-183)

**Across tests**
- "Three tests, one biopsy"
- "Results in 2 to 3 weeks" / "Results usually come back in 2 to 3 weeks."
- We are required to keep embryo data for at least 2 years, so tests can be added later without the need to rebiopsy.

**PGT-M**
- "No traditional setup phase needed" / "No traditional setup phase."
- "Patients can start their cycle at case acceptance."
- "Never need discarded embryos."
- "We read the whole genome of the parents and embryos, so there is no family-specific test to build first."
- Cases are "typically accepted within 24 to 48 hours" of receiving the TRF and the mutation report.
- "PGT-M results in 2 to 3 weeks from receipt of samples and documentation. Packages that include PGT-P take 4 to 6 weeks."
- "Both biological parents. No waiting on other relatives."
- "Rarely, a sample from another relative may be needed due to limited reference data for some ancestry groups or mixed ancestry."
- "Some labs need extra embryos to set up the test, which in some cases may require another IVF cycle."
- "PGT-M accuracy: 99.86 to 99.96%." Always with: "Covers only the accepted target variant(s)." and "Offer prenatal confirmation (CVS or amniocentesis)."
- Every PGT-M case includes PGT-A, PGT-SR and NeuroRisk.

**PGT-A**
- "2x whole-genome sequencing. ~400x more sequencing data than standard PGT-A."
- "Standard NGS-based PGT-A reads under 1% of the genome."
- Included at no extra cost: PGT-SR, the top-8 microdeletion panel (1p36, Wolf-Hirschhorn, Cri-du-chat, Williams-Beuren, Prader-Willi/Angelman, Miller-Dieker, Smith-Magenis, 22q11.2 deletion/DiGeorge), triploidy detection.
- Segmental aneuploidies and de novo CNVs to 4 Mb, "vs. about 10 Mb in standard PGT-A". Microdeletions to 2 Mb, "not offered in standard PGT-A".
- Mosaicism reported "as a percentage or in tiers".

**NeuroRisk**
- "Embryo screening for risk of neurodevelopmental disorders, such as autism."
- "PGT-P measures common variants with small effects. NeuroRisk looks for rare variants with large effects. Together they give a fuller picture."
- "~3,100 highly sensitive genes." "Highly sensitive genes are genes that healthy people rarely carry damage in."
- "One score per embryo."
- Always with: "NeuroRisk is not a diagnosis. A higher score does not mean a child will be affected, and a lower score does not rule out autism or other conditions."
- Evidence figures (odds ratios, 31% vs 12%, 1 in 80, the example-family risks) only with their footnote: "Ahangari et al., 2026, preprint" and, for the example, "Hypothetical example… primarily European ancestry. Not a diagnosis."

**Onboarding and contacts**
- Five steps: Meet, Onboard, Kickoff, Kits, Dry run (optional, 4+ weeks before the first sample).
- client@herasight.com (onboarding and results), lab@herasight.com and +1-984-209-5783 (kits, shipping, samples), gc@herasight.com (PGT-M case review), www.herasight.com.

**Legal line, verbatim, on the last slide**
"Herasight is CAP/CLIA certified. Not FDA-cleared. Not medical advice or a diagnosis. Screening reduces but does not eliminate risk."

## Pending (log in the change file whenever used)

| Claim | Where it lives | Note |
|---|---|---|
| Conventional PGT-M setup takes "3 to 10 weeks, typically" | `pgtm/pgtm`, `pgtm/setup` | Mat has also said 4 to 10 weeks. Confirm one figure. |
| Carrier screening covers 2,794 genes | `carrier`, `working/journey` notes | The intro deck says 2,794 on three slides and 2,974 on one. |
| Carrier comparison: ">10% vs ~1%" findings rate and the whole "Others" column | `carrier/carriervs` | From the intro deck; no source on file. |
| Parental sequencing takes 6 to 8 weeks; the embryo simulator generates 500 virtual embryos | `carrier/wgsunlocks` | From the intro deck. |
| PGT-P comparison table and "21 diseases" | `pgtp/pgtpvs` | From the intro deck. |
| Everything in the `science` module | `science/*` | Borrowed as-is from the live intro deck. Review each slide you use. |

## Retired: do not bring back

- Any price, fee, "no setup or batch fees", "test optimization fee", "per-embryo pricing", "extra fee" in a comparison table.
- Parents-only lines without the "Rarely, a sample from another relative…" qualifier.
- XGEN.
- Hyphenated ranges ("2-3 weeks", "4-6 weeks").
