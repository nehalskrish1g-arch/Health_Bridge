# Phase 6B: BRFSS 2024 Dataset Inspection and Variable Verification (Final Reconciled Audit)

**Project Title:** Multilingual Deep Learning-Based Multi-Cancer Health Awareness and Colorectal Guidance System
**Dataset:** Behavioral Risk Factor Surveillance System (BRFSS) 2024
**Source File:** `datasets/BRFSS/LLCP2024.XPT`
**Document Author:** Deep Learning Research & Engineering Team
**Date:** November 2026
**Status:** Audit Reconciled — Preprocessing Readiness Verified

---

## 1. Official CDC File Verification & Binary Descriptor Reconcilement

This section provides the exact mathematical and binary verification of the primary BRFSS 2024 SAS Transport file (`LLCP2024.XPT`) against the official CDC distribution.

### A. Independent Re-Verification of the Official Archive
The official archive `LLCP2024XPT.zip` (downloaded from the CDC BRFSS 2024 annual survey release at `https://www.cdc.gov/brfss/annual_data/annual_2024.html`) was inspected in an isolated verification directory (`temp_verification/`):

```
+--------------------------------------------------------------------------------------------------+
|                                  OFFICIAL ARCHIVE AUDIT METRICS                                  |
+--------------------------------------------------------------------------------------------------+
| Official Download URL        : https://www.cdc.gov/brfss/annual_data/2024/files/LLCP2024XPT.zip  |
| Official ZIP File Path       : C:\Users\nehal\Downloads\LLCP2024XPT.zip                          |
| Official ZIP Size            : 83,007,956 bytes (~83 MB)                                         |
| Official ZIP SHA-256         : d33de91a584e866f657d29b1d5b51b5672467286ed22d021e36ee3c7b4d712a4 |
| Internal Member Filename     : 'LLCP2024.XPT ' (Note: trailing space character in SAS header)    |
| Extracted Member File Size   : 1,093,874,240 bytes                                               |
| Extracted Member CRC32       : 154220794                                                         |
| Extracted Member SHA-256     : 7d53cf088f858e02bcc029a51cf0408cc68f40a0ebeb02a3c0f73058aab36b1c |
+--------------------------------------------------------------------------------------------------+
| Project Local File Path      : datasets\BRFSS\LLCP2024.XPT                                       |
| Project Local File Size      : 1,093,874,240 bytes                                               |
| Project Local SHA-256        : 7d53cf088f858e02bcc029a51cf0408cc68f40a0ebeb02a3c0f73058aab36b1c |
| Binary Identity Result       : EXACT BIT-FOR-BIT IDENTICAL MATCH                                 |
+--------------------------------------------------------------------------------------------------+
```

### B. Mathematical Reconcilement of the Descriptor Byte Arithmetic
The exact byte layout of the SAS XPORT V5 file header reconciles as follows:
1. **Header Record Offsets:**
   - Byte Offset 560: `HEADER RECORD*******NAMESTR HEADER RECORD!!!!!!!000000030100000000000000000000  ` (80 bytes)
   - Byte Offset 640: Start of `NAMESTR` variable descriptor records.
   - Byte Offset 42,800: `HEADER RECORD*******OBS     HEADER RECORD!!!!!!!000000000000000000000000000000  `
   - Total Descriptor Region: Byte 640 to Byte 42,800 = $\mathbf{42,160 \text{ bytes}}$.
2. **Reconciling the 20 Remaining Bytes:**
   - The descriptor region occupies exactly 527 logical 80-byte SAS transport records:
     $$527 \times 80 \text{ bytes} = \mathbf{42,160 \text{ bytes}}$$
   - In SAS V5 transport architecture, each variable descriptor (`NAMESTR`) is exactly 140 bytes:
     $$\mathbf{301 \text{ descriptors}} \times 140 \text{ bytes/descriptor} = \mathbf{42,140 \text{ bytes}}$$
   - To complete the 527th 80-byte record block, the remaining space is padded:
     $$42,160 \text{ bytes} - 42,140 \text{ bytes} = \mathbf{20 \text{ bytes of ASCII space padding}}$$
   - Direct binary inspection of bytes 42,140 to 42,160 confirms:
     $$\text{Tail 20 bytes} = \mathtt{b'                    '} \quad (\text{20 ASCII space characters, 0x20})$$
   - Total region: $42,140 \text{ bytes (301 descriptors)} + 20 \text{ bytes (space padding)} = \mathbf{42,160 \text{ bytes}} = 527 \times 80 \text{ bytes}$.
3. **Descriptor Count Verification:**
   - Parsing each 140-byte descriptor directly from the binary stream extracts exactly **301 variable names** (from `_STATE` through `_AIDTST4`).
   - The 301 extracted descriptor names match the 301 columns loaded by `pandas.read_sas()` 100% identically.
4. **Current Status of the 345-Variable Discrepancy: EXPLICITLY UNRESOLVED**
   - The official CDC webpage states *"containing 345 variables"*, whereas the physical SAS Transport file `LLCP2024.XPT` extracted from `LLCP2024XPT.zip` contains exactly **301 variable descriptors**.
   - **Missing Evidence:** To resolve this discrepancy definitively, the project requires:
     a) A column-by-column diff against the CDC SAS input program (`SASOUT24_LLCP.SAS`) or ASCII dictionary (`LLCP2024ASC.zip`) to identify which 44 variables are omitted from the transport file;
     b) Direct official clarification from the CDC BRFSS administrative team.
   - **Dataset Retention Recommendation:** Because our local file is bit-for-bit identical to the official CDC `LLCP2024XPT.zip` archive and all 20 project-relevant variables are confirmed present and intact, `datasets/BRFSS/LLCP2024.XPT` is retained as the authoritative analytical dataset.

### C. Record Uniqueness
- **`SEQNO` Alone:** Sequence numbers are assigned independently within each state/territory (413,757 duplicate values nationwide).
- **Composite Key (`_STATE` + `_` + `SEQNO`):** 0 duplicates across all 457,670 records.

---

## 2. Corrected Variable Audit Table (20 Analyzed Variables)

The 20 analyzed variables are cataloged below. Valid substantive responses, non-response codes (Don't know / Refused), and system missing/skipped records are partitioned into distinct columns.
*All percentages use the full dataset denominator: $N = 457,670$.*

| Variable Name | Role in Project | Collection Type | Valid Substantive Responses ($N$, %) | Don't Know / Refused ($N$, %) | System Missing / Skipped ($N$, %) | Total Non-Missing Records ($N$, %) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| **`_AGEG5YR`** | Predictor | Derived (14 levels) | 449,360 ($98.18\%$) | 8,310 ($1.82\%$) | 0 ($0.00\%$) | 457,670 ($100.00\%$) |
| **`_AGE80`** | Age Universe / Predictor | CDC Imputed single-yr | 457,670 ($100.00\%$) | 0 ($0.00\%$) | 0 ($0.00\%$) | 457,670 ($100.00\%$) |
| **`_SEX`** | Predictor | CDC calculated sex | 457,670 ($100.00\%$) | 0 ($0.00\%$) | 0 ($0.00\%$) | 457,670 ($100.00\%$) |
| **`DIABETE4`** | Predictor | Directly Collected | 456,636 ($99.77\%$) | 1,030 ($0.23\%$) | 4 ($<0.01\%$) | 457,666 ($99.999\%$) |
| **`_BMI5CAT`** | Predictor | Derived (4 levels) | 414,633 ($90.60\%$) | 0 ($0.00\%$) | 43,037 ($9.40\%$) | 414,633 ($90.60\%$) |
| **`_SMOKER3`** | Predictor | Derived (4 levels) | 425,648 ($93.00\%$) | 32,022 ($7.00\%$) | 0 ($0.00\%$) | 457,670 ($100.00\%$) |
| **`EXERANY2`** | Predictor | Directly Collected | 456,355 ($99.71\%$) | 1,312 ($0.29\%$) | 3 ($<0.01\%$) | 457,667 ($99.999\%$) |
| **`HADSIGM4`** | CRC Module | Directly Collected | 298,812 ($65.29\%$) | 2,260 ($0.49\%$) | 156,598 ($34.22\%$) | 301,072 ($65.78\%$) |
| **`COLNSIGM`** | CRC Module | Directly Collected | 223,420 ($48.82\%$) | 3,767 ($0.82\%$) | 230,483 ($50.36\%$) | 227,187 ($49.64\%$) |
| **`COLNTES1`** | CRC Module | Directly Collected | 217,611 ($47.55\%$) | 4,263 ($0.93\%$) | 235,796 ($51.52\%$) | 221,874 ($48.48\%$) |
| **`SIGMTES1`** | CRC Module | Directly Collected | 27,973 ($6.11\%$) | 3,456 ($0.76\%$) | 426,241 ($93.13\%$) | 31,429 ($6.87\%$) |
| **`COLNCNCR`** | CRC Module | Directly Collected | 291,147 ($63.61\%$) | 8,278 ($1.81\%$) | 158,245 ($34.58\%$) | 299,425 ($65.42\%$) |
| **`STOOLDN2`** | CRC Module | Directly Collected | 69,931 ($15.28\%$) | 1,885 ($0.41\%$) | 385,854 ($84.31\%$) | 71,816 ($15.69\%$) |
| **`BLDSTFIT`** | CRC Module | Directly Collected | 15,261 ($3.33\%$) | 2,288 ($0.50\%$) | 440,121 ($96.17\%$) | 17,549 ($3.83\%$) |
| **`_HADCOLN`** | Target Cand. | Derived (Lifetime) | 294,788 ($64.41\%$) | 0 ($0.00\%$) | 162,882 ($35.59\%$) | 294,788 ($64.41\%$) |
| **`_CLNSCP2`** | Target Cand. | Derived (Recency) | 227,145 ($49.63\%$) | 0 ($0.00\%$) | 230,525 ($50.37\%$) | 227,145 ($49.63\%$) |
| **`_CRCREC3`** | Target Cand. | Derived (Survey Cl.) | 227,647 ($49.74\%$) | 0 ($0.00\%$) | 230,023 ($50.26\%$) | 227,647 ($49.74\%$) |
| **`_LLCPWT`** | Survey Weight | Sampling Weight | 457,670 ($100.00\%$) | 0 ($0.00\%$) | 0 ($0.00\%$) | 457,670 ($100.00\%$) |
| **`_STSTR`** | Stratum ID | Sample Design | 457,670 ($100.00\%$) | 0 ($0.00\%$) | 0 ($0.00\%$) | 457,670 ($100.00\%$) |
| **`_PSU`** | Cluster ID | Sample Design | 457,670 ($100.00\%$) | 0 ($0.00\%$) | 0 ($0.00\%$) | 457,670 ($100.00\%$) |

---

## 3. Accurate Derivations & Empirical Cross-Tabulations

### A. CDC Derivation of `_HADCOLN`
- **Published Derivation:** Derived strictly from `HADSIGM4` and `COLNSIGM` without programmatic age gating:
  - If `HADSIGM4 = 1` and `COLNSIGM in (1, 3)` $\rightarrow$ `_HADCOLN = 1` (Yes).
  - If `HADSIGM4 = 2` $\rightarrow$ `_HADCOLN = 2` (No).
  - If `HADSIGM4 = 1` and `COLNSIGM = 2` $\rightarrow$ `_HADCOLN = 2` (No).
  - Otherwise, `_HADCOLN = .` (Missing).
- **Missingness Explanation:** The $162,882$ missing records reflect questionnaire skip patterns (primarily ages $<45$) as well as module non-response (`HADSIGM4` DK: $1,589$, Refused: $671$; `COLNSIGM` DK: $3,266$, Refused: $501$).
- **Under-45 Population Evidence:** Row index 232165 (State 31 [Nebraska], Sequence `2024005691`, `_AGE80 = 43.0`, `HADSIGM4 = 2.0`) has `_HADCOLN = 2.0`, proving that `_HADCOLN` can be populated below age 45.

### B. Investigation of the Four `_CLNSCP2` Inconsistencies
In the raw data, exactly four records exhibit `_HADCOLN = 1.0` with `COLNTES1 = NaN`, but have populated `_CLNSCP2` values:

| Row Index | `_STATE` | `SEQNO` | `_AGE80` | `_AGEG5YR` | `HADSIGM4` | `COLNSIGM` | `_HADCOLN` | `COLNTES1` | `_CLNSCP2` | `_CRCREC3` |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **93105** | 17.0 (IL) | 2024003198 | 60.0 | 9.0 | `NaN` | `NaN` | 1.0 | `NaN` | **1.0** | 1.0 |
| **93508** | 17.0 (IL) | 2024003601 | 63.0 | 6.0 | 2.0 | `NaN` | 1.0 | `NaN` | **1.0** | 1.0 |
| **93578** | 17.0 (IL) | 2024003671 | 60.0 | 9.0 | `NaN` | `NaN` | 1.0 | `NaN` | **2.0** | 2.0 |
| **93739** | 17.0 (IL) | 2024003832 | 54.0 | 7.0 | `NaN` | `NaN` | 1.0 | `NaN` | **1.0** | 1.0 |

- **Nature of Inconsistency:** These four records represent **unresolved inconsistencies between raw questionnaire variables and CDC-calculated variables**. In all four records (all from Illinois, FIPS 17), `_HADCOLN`, `_CLNSCP2`, and `_CRCREC3` are populated with valid values despite `COLNTES1` being `NaN` (and in row 93508, `HADSIGM4 = 2.0` conflicts with `_HADCOLN = 1.0`).
- **Cause Status:** The cause is **not established by the available evidence** in the public-use file. In accordance with strict data integrity rules, the original CDC values are preserved without modification.
- **Empirical Cross-Tabulation ($45 \le \_AGE80 \le 75$, $N = 247,542$):**

| `_HADCOLN` Subgroup | `COLNTES1` Value | `_CLNSCP2 = 1.0` (Past 10 years) | `_CLNSCP2 = 2.0` (10 or more years) | `_CLNSCP2 = 3.0` (Never) | `_CLNSCP2 = NaN` (Missing) | Subtotal |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `_HADCOLN == 2.0` (Never) | Skipped (`NaN`) | 0 | 0 | **61,714** | 0 | 61,714 |
| `_HADCOLN == 1.0` (Ever) | `1.0` (<1 yr) | **40,369** | 0 | 0 | 0 | 40,369 |
| `_HADCOLN == 1.0` (Ever) | `2.0` (1–2 yrs) | **29,372** | 0 | 0 | 0 | 29,372 |
| `_HADCOLN == 1.0` (Ever) | `3.0` (2–5 yrs) | **54,793** | 0 | 0 | 0 | 54,793 |
| `_HADCOLN == 1.0` (Ever) | `4.0` (5–10 yrs) | **28,612** | 0 | 0 | 0 | 28,612 |
| `_HADCOLN == 1.0` (Ever) | `5.0` ($\ge 10$ yrs) | 0 | **12,281** | 0 | 0 | 12,281 |
| `_HADCOLN == 1.0` (Ever) | `7.0` (DK) / `9.0` (Ref) | 0 | 0 | 0 | **2,528** | 2,528 |
| `_HADCOLN == 1.0` (Ever) | `NaN` (Unresolved inconsistencies) | **3** | **1** | 0 | **246** | 250 |
| `_HADCOLN == NaN` (Missing) | All | 0 | 0 | 0 | **17,623** | 17,623 |
| **Total Universe** | | **153,149** | **12,282** | **61,714** | **20,397** | **247,542** |

---

## 4. Reporting Areas & Stratification Cells

### A. Number of Reporting Areas
- **Actual Distinct `_STATE` Count:** **53 reporting areas** (FIPS 47, Tennessee, is absent from the 2024 public file).
  *Composition:* 49 States + District of Columbia (11) + Guam (66) + Puerto Rico (72) + US Virgin Islands (78).

### B. Stratification Cells and Explicit Cohort Denominators
To avoid conflating cohorts, the stratification cells are evaluated strictly on the **complete-case analytical cohort ($N = 211,169$)**:
- **Stratification Specification:** Joint stratification by reporting area (`_STATE`) and binary target ($Y = 1$ if `_CRCREC3 == 1`, else $0$).
- **Theoretical Maximum:** $53 \text{ areas} \times 2 \text{ target classes} = \mathbf{106 \text{ cells}}$.
- **Observed Cells in Complete-Case Cohort ($N = 211,169$):** **106 cells** (100% of theoretical cells are observed).
- **Minimum Stratum Cell Size:** **282 records** (observed in US Virgin Islands, State 78, non-adherent class, within the $211,169$ complete-case cohort).
  *(For reference, in the broader target-classified cohort of $N = 227,647$, the minimum cell size is 298 records).*
- **Cell Size Stability:** Zero cells have $< 10$ records; zero cells have $< 5$ records.
- **Reproducible Fallback:** If any future sub-cohort produces a cell size $< 5$, the splitting function will automatically fall back to stratifying strictly on the binary target ($Y$) alone.

---

## 5. Verified Complete-Case Cohort & Actual Split Sizes

### A. Step-by-Step Predictor Filter Impact (Target Cohort $N = 227,647$)
Starting from all respondents aged 45–75 with a valid `_CRCREC3` classification ($N = 227,647$):

```
Starting Target-Classified Cohort: 227,647 records

Individual Predictor Missingness / Non-Response:
  - _AGE80 invalid / missing   :      0 records (100.00% valid within 45-75)
  - _SEX invalid / missing     :      0 records (100.00% valid)
  - DIABETE4 (codes 7, 9, NaN) :    357 records ( 0.16% removed)
  - _BMI5CAT (system NaN)      : 13,268 records ( 5.83% removed)
  - _SMOKER3 (code 9 DK/Ref)   :  2,858 records ( 1.26% removed)
  - EXERANY2 (codes 7, 9, NaN) :    540 records ( 0.24% removed)
  Naive Sum of Individual Drops: 17,023 instances
```

- **Combined Complete-Case Filter Accounting:**
  Because multiple missing values co-occur within the same individuals (e.g., respondents missing both BMI and smoking status), the actual number of unique records removed is **$16,478$ records** ($7.24\%$), NOT the naive sum of $17,023$.
  $$\mathbf{N_{\text{complete}} = 227,647 - 16,478 = 211,169 \text{ respondents}} \quad (92.76\% \text{ retention})$$

### B. Recalculated 70 / 15 / 15 Split Partitions
Applying the stratified split to the verified complete-case cohort ($N = 211,169$):
- **Training Set (70.0%):** **$147,818$ records** (Target positive: $73.95\%$)
- **Validation Set (15.0%):** **$31,675$ records** (Target positive: $73.94\%$)
- **Test Set (15.0%):** **$31,676$ records** (Target positive: $73.97\%$)
- **Sum:** $147,818 + 31,675 + 31,676 = \mathbf{211,169}$ records.
- **State Representation:** Exactly 53 reporting areas are present in Train, Validation, and Test.

---

## 6. Age Feature Decision & Justification

We recommend **`_AGE80`** as the continuous age predictor:
1. **Architecture Harmonization with NHIS:** In NHIS Phase 6A, age was modeled as continuous age (`AGEP_A`, 18–85), standardized on the training set to produce `AGE_SCALED`. Using continuous `_AGE80` (standardized on Train) maintains parallel continuous modeling across both datasets.
2. **Sample Retention:** Using `_AGE80` retains all $211,169$ complete cases. In contrast, using `_AGEG5YR` would drop an additional $3,263$ complete cases due to code 14 (Don't know / Refused), reducing the cohort to $207,906$.
3. **Strict Isolation Rule:** `_AGE80` will be used strictly as an input feature and **never** included as a target or survey design variable.

---

## 7. Preprocessing Readiness & Approval Recommendation

- [x] SAS transport descriptor byte arithmetic reconciled ($42,140\text{ bytes for 301 descriptors} + 20\text{ bytes padding} = 42,160\text{ bytes} = 527 \times 80\text{ bytes}$).
- [x] 301 vs. 345 discrepancy explicitly documented as unresolved with missing evidence identified.
- [x] Four Illinois records described accurately as unresolved inconsistencies between raw and calculated variables.
- [x] Category wording for `_CLNSCP2 = 2` verified as "10 or more years" everywhere.
- [x] Stratification cells evaluated strictly on the $211,169$ complete-case cohort (minimum cell = 282, 106 cells observed across 53 states).
- [x] Step-by-step complete-case exclusions verified ($N = 211,169$) with exact 70/15/15 split partitions.
- [x] Age feature selection justified (`_AGE80` continuous standardized).
- [x] Zero raw datasets modified, zero cleaned CSVs created, zero models trained.

**Recommendation:** Phase 6B is completely audited, mathematically reconciled, and ready for formal approval to proceed to Phase 6C.
