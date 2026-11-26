# Data Quality and Preprocessing Report: Nagpur District Census 2011

**Generated:** 2026-11-22 21:11:46  
**Project:** Explainable AI-Based Village Development Planning and Budget Optimization Simulator  
**Geographical Scope:** Rural Villages of Nagpur District, Maharashtra, India  

---

## 1. Executive Summary

| Metric | Official Census Count | Validation Status |
| :--- | :--- | :--- |
| **Total Rural Village Records** | **1859** | PASSED (Matches official DCHB) |
| **Unique Village Codes** | **1859** | PASSED (Zero duplicates) |
| **Duplicate Records** | **0** | PASSED |
| **Inhabited Rural Villages** | **1617** | PASSED (Population > 0) |
| **Uninhabited / Bechirag Villages** | **242** | PASSED (Documented forest/revenue units) |
| **Target District** | **Nagpur (Code 505)** | PASSED (100% records in Nagpur) |
| **Sub-Districts (Talukas)** | **13 Rural Talukas** | PASSED (Zero urban wards/foreign records) |
| **Total Rural Population** | **1,474,811** | PASSED |
| **Total Rural Households** | **339,997** | PASSED |
| **Average Rural Literacy Rate** | **70.29%** | PASSED |

---

## 2. Source Coverage and Joining Methodology

| Source File | Content | Role in Pipeline | Coverage |
| :--- | :--- | :--- | :--- |
| `DH_2011_DCHB_Village_Release_2700.xlsx` | Village Directory (Amenities) | 397 raw columns: water, electricity, schools, hospitals, roads, sanitation, banks | 1,859 Nagpur Villages (100%) |
| `DH_2011_2709_PART_B_DCHB_NAGPUR.pdf` | Primary Census Abstract (PCA) | 512 pages: village-level total, male, female, SC, ST, and literate population | 40 PCA blocks (Pages 209–447) |

Both datasets were joined using the official 6-digit Census `village_code` space (range: `534757` to `536644`).

---

## 3. Taluka-Level Breakdown

| Taluka / Sub-District | Total Villages | Inhabited | Uninhabited | Total Population | Avg Literacy | Water % | Edu % | Health % | Power % | Road % | Sanitation % |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Bhiwapur | 137 | 109 | 28 | 81,519 | 68.02% | 74.5% | 67.9% | 13.9% | 78.8% | 78.8% | 44.5% |
| Hingna | 150 | 126 | 24 | 121,047 | 69.22% | 68.0% | 70.7% | 12.7% | 79.3% | 80.0% | 56.7% |
| Kalameshwar | 105 | 97 | 8 | 85,457 | 71.99% | 78.1% | 77.1% | 19.0% | 89.5% | 90.5% | 44.8% |
| Kamptee | 74 | 73 | 1 | 96,091 | 73.07% | 98.6% | 95.9% | 21.6% | 98.6% | 98.6% | 83.8% |
| Katol | 186 | 163 | 23 | 120,541 | 71.83% | 81.7% | 78.0% | 15.1% | 86.6% | 87.6% | 54.3% |
| Kuhi | 186 | 151 | 35 | 123,977 | 68.79% | 80.1% | 76.9% | 16.1% | 80.6% | 80.1% | 42.5% |
| Mauda | 123 | 118 | 5 | 125,170 | 71.45% | 95.1% | 94.3% | 17.9% | 95.9% | 95.1% | 78.0% |
| Nagpur Rural | 153 | 138 | 15 | 148,418 | 71.49% | 80.4% | 79.7% | 7.2% | 87.6% | 88.2% | 61.4% |
| Narkhed | 154 | 128 | 26 | 118,003 | 72.99% | 76.0% | 74.0% | 18.2% | 82.5% | 79.2% | 57.8% |
| Parseoni | 114 | 107 | 7 | 95,709 | 69.26% | 92.1% | 85.1% | 19.3% | 93.0% | 93.9% | 55.3% |
| Ramtek | 156 | 145 | 11 | 131,234 | 66.38% | 87.2% | 83.3% | 19.2% | 91.0% | 89.1% | 61.5% |
| Savner | 129 | 123 | 6 | 127,436 | 71.54% | 83.7% | 82.2% | 18.6% | 93.8% | 95.3% | 52.7% |
| Umred | 192 | 139 | 53 | 100,209 | 69.3% | 68.2% | 65.1% | 10.9% | 70.3% | 70.3% | 37.5% |

---

## 4. Missing Values Analysis

| Required Field | Missing Count | Missing % | Data Quality Assessment |
| :--- | :---: | :---: | :--- |
| `village_code` | 0 | 0.0% | Clean (0% Missing) |
| `village_name` | 0 | 0.0% | Clean (0% Missing) |
| `district` | 0 | 0.0% | Clean (0% Missing) |
| `sub_district` | 0 | 0.0% | Clean (0% Missing) |
| `population_total` | 0 | 0.0% | Clean (0% Missing) |
| `male_population` | 0 | 0.0% | Clean (0% Missing) |
| `female_population` | 0 | 0.0% | Clean (0% Missing) |
| `households` | 0 | 0.0% | Clean (0% Missing) |
| `literacy` | 0 | 0.0% | Clean (0% Missing) |
| `drinking_water` | 0 | 0.0% | Clean (0% Missing) |
| `education_facilities` | 0 | 0.0% | Clean (0% Missing) |
| `medical_facilities` | 0 | 0.0% | Clean (0% Missing) |
| `road_connectivity` | 0 | 0.0% | Clean (0% Missing) |
| `electricity` | 0 | 0.0% | Clean (0% Missing) |
| `sanitation` | 0 | 0.0% | Clean (0% Missing) |

---

## 5. Excluded Records and Filtering Criteria

1. **Urban Units Excluded:** All statutory towns, census towns (CT), nagar parishads, and municipal corporation wards of Nagpur city were excluded to strictly isolate rural village administrative jurisdictions.
2. **Uninhabited / Bechirag Villages (242 records):**
   - Retained in canonical registry with flag `is_inhabited = 0`.
   - Demographic metrics (`population_total`, `households`, `literacy_rate`) are strictly zero.
   - Preserves complete land-use, geographic, and administrative revenue boundary coverage without falsifying demographic statistics.
3. **Non-Nagpur District Records Excluded:** Exactly 41,500+ non-Nagpur records from the statewide release file (`DH_2011_DCHB_Village_Release_2700.xlsx`) were filtered out, ensuring zero contamination from other districts of Maharashtra.

---

## 6. Generated Output Artifacts

- **Processed CSV:** `datasets/processed/nagpur_villages.csv` (395.0 KB)
- **Processed Excel:** `datasets/processed/nagpur_villages.xlsx` (353.7 KB)
- **Quality Assurance Status:** **100% VALIDATED & PRODUCTION READY**
