# Agent Research Tools

You have access to the following tools. Use them strategically and in the recommended order.

---

## 1. `query_clinical_trials_api`
- **Purpose**: Primary data source. Fetches structured trial data from ClinicalTrials.gov.
- **Best for**: Trial name, sponsors, phase, drug names, dates, enrollment, endpoints, trial design, arms, inclusion/exclusion criteria, countries, sites.
- **Input**: `trial_id` — the NCT number (e.g., `NCT04280341`).
- **Always run this first.**

---

## 2. `search_scientific_literature`
- **Purpose**: Searches PubMed, bioRxiv, and medical journals for published research.
- **Best for**: Mechanism of action, First-in-Class / Best-in-Class classification, Phase 2 results, efficacy comparisons, lead PI identification, scientific hypothesis analysis.
- **Example queries**:
  - `"[Drug Name] mechanism of action [Target]"`
  - `"[Drug Name] Phase 2 results [Disease]"`
  - `"[Drug Name] first in class [mechanism]"`

---

## 3. `search_fda_records`
- **Purpose**: Searches FDA.gov for regulatory history.
- **Best for**: Advisory Committee (AdCom) meeting dates and findings, Complete Response Letters (CRLs), FDA approval history.
- **Search domains**: `fda.gov`
- **Example queries**:
  - `"[Drug Name] FDA Advisory Committee meeting findings"`
  - `"[Drug Name] Complete Response Letter CRL"`
  - `"[Drug Name] PDUFA date FDA review"`

---

## 4. `search_sec_database`
- **Purpose**: Searches SEC EDGAR filings and financial databases.
- **Best for**: IPO date and S-1 filing, funds raised at IPO, secondary offerings, private investor lists (found in S-1 prospectus), pharma partnership/licensing deals.
- **Search domains**: `sec.gov`, `finance.yahoo.com`, `crunchbase.com`
- **Example queries**:
  - `"[Company Name] S-1 IPO prospectus funds raised"`
  - `"[Company Name] secondary offering Phase 3 funding"`
  - `"[Company Name] investors Series A Series B private"`

---

## 5. `general_web_search`
- **Purpose**: Searches the open web for information not found in structured databases.
- **Best for**: C-suite executive names (CEO/CSO/CMO) at a specific point in time, pharma partnerships, press releases, news articles, analyst failure analyses.
- **Example queries**:
  - `"[Company Name] CEO [Year] Chief Executive Officer"`
  - `"[Company Name] CSO Chief Scientific Officer"`
  - `"[Drug Name] [Disease] trial failure analysis why"`
  - `"[Company Name] Roche partnership licensing deal"`
