# Antibiotic stewardship research prototype

This package contains a cleaned 2025 WHO AWaRe lookup, 24 source-checked ICMR susceptibility observations, 12 year-over-year comparisons, ICMR 2025 screening for already assessed presentations, and an internal audit of the supplied Maier workbook. The source spreadsheets were left intact.

## Run locally

```text
python -m pip install openpyxl pandas streamlit
python -m streamlit run stewardship_app.py
```

The SQLite database and CSVs are already included. To regenerate them from the original WHO workbook:

```text
python build_stewardship.py path/to/B09489-eng.xlsx . --maier-source path/to/NIHMS76168-supplement-Supplementary_table_3.xlsx
```

## Data audit

| Layer | Work completed | Open items |
|---|---|---|
| WHO classification | Imported the main 2025 classification tab, preserving original names, ATC codes, and source rows. The six focus drugs are two Access and four Watch. | Fixed-dose combinations in the separate Not recommended sheet are outside the current lookup. |
| ICMR | Filled the three missing 2025 Typhi tested and susceptible counts in the cleaned dataset from Table 4.1. Used the 2025 report's historical tables for selected 2024 comparisons. Preserved the reported percentages and separately calculated percentages from counts. | Broader extracted tables, regional entries, and bonus comparators still need reconciliation. |
| Step 0 | Reconciled all 10 draft entries against the 2025 ICMR site. The combined pharyngitis/sinusitis draft was split into two entries. Generic symptom thresholds in the draft were replaced with source-specific context. | Uses clinician-selected presentations and section links. Faculty or clinician review is pending. |
| Infection map | Reviewed the 12 draft rows against the WHO AWaRe antibiotic book 2022 web annex. Otitis media and sinusitis are now separate, giving 13 adult entries. The app shows the WHO pathway context and links to ICMR 2025 sections where available. | Clinical review and patient-specific integration remain pending. The prototype covers adult pathways. |
| Dysbiosis | The supplied original Maier Table S3a matched 240 adjusted p-values in the teammate workbook. This build imports directly from S3a and shows the verified inhibition counts and percentages. Cefotaxime is shown separately. Direct ceftriaxone data are absent. | The in vitro percentage measures the breadth of growth inhibition in the study. The clinical gut disruption score, strain roles, exposure adjustments and GMrepo weights remain unverified. |
| One Health and integrated score | Identified mismatched organism and specimen contexts in the combined score. | Source each sector-level evidence claim and justify weighting. Keep any combined score exploratory. |

## Interpretation

The trend uses changes in reported susceptibility, in percentage points. The complement of reported susceptibility is labeled non-susceptible. The ICMR surveillance network changed between years, and the values describe participating facilities. The mixed-specimen series excludes faeces and urine. Cefotaxime and ceftriaxone are kept as distinct drugs.

The 2025 historical table gives 824/841 for 2024 ceftriaxone susceptibility in Typhi. The supplied regional workbook says 97.7%, while those counts give 98.0% to one decimal place. The database retains the 98.0% reported by the historical table and cites that edition.

For the 2025 K. pneumoniae urine–nitrofurantoin observation the database uses 1,131/4,480 from the species-wise urine table. The yearly trend table reports 1,132/4,487. Both report 25.2%. These values should retain their individual source context.

The explorer provides classification, surveillance, guideline screening for clinician-selected presentations, and verified Maier inhibition counts.

## Gut bacteria affected

The Dysbiosis evidence tab can list the strains that met the inhibition cutoff for the selected antibiotic. Uncheck the filter to see the complete 40-strain panel. The database and `gut_strain_evidence.csv` contain 240 original adjusted p-values across six measured drugs, including cefotaxime. Ceftriaxone has no direct result. Seven species have linked notes describing gut functions and what a decline could change. The other strains show their lab results and indicate when a role note is unavailable. These are species-level notes, while Maier tested specific strains in vitro. A build using only the teammate workbook keeps the summary counts and has no original-source strain table rows.

## Medicine access and cost

The six focus antibiotics are linked to the NLEM 2022 care levels and sections for their listed formulations. The Nov 2026 third-party Jan Aushadhi catalogue snapshot supplies nine example packs. The calculator rounds the entered number of prescribed tablets or vials up to whole packs and multiplies by the snapshot MRP. Facility stock, current prices, and exact formulation coverage should be checked against the linked sources. The calculator does not infer a dose, duration, or course quantity.

## Prescribing-audit simulation

The Kolkata outreach audit reported antibiotics in 139 of 222 baseline encounters selected for non-specific URTI without a documented antibiotic indication. The simulation multiplies those 139 encounters by the assumed flag rate and then by the assumed action rate. The simulated prescribing rate divides the remaining antibiotic encounters by all 222 audit encounters. This models a scenario in the published cohort. It provides no direct estimate of app effectiveness or national prescribing.

Patient-specific treatment recommendations, validated dysbiosis scores, patient adjustments, the integrated case review flow, and One Health displays are pending.
