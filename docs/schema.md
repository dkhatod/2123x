# Target Schema — Full 53-Field Clinical Trial Database

You must output a JSON object containing EXACTLY these keys. If a field cannot be found after exhausting all available tools, output the string `UNSURE` for that field.

---

## DOMAIN 1: Core Trial Identity
- `trial_name`: The official full title of the clinical trial.
- `trial_id`: The NCT Number (e.g., NCT01234567).
- `primary_sponsor`: The lead company or institution running the trial.
- `sponsor_2`: Second sponsor or collaborator, if applicable.
- `sponsor_3`: Third sponsor or collaborator, if applicable.
- `disease_indication`: The disease or condition being studied (e.g., "Non-Small Cell Lung Cancer").
- `trial_phase`: The phase of the trial (e.g., "Phase 3").
- `investigational_drug`: The name(s) of the drug(s) being tested in the experimental arm.
- `study_summary`: A 2-3 sentence plain-English summary of what the study is testing and why.

---

## DOMAIN 2: Trial Design & Population
- `study_population`: Description of the patient population being studied (e.g., "Adults with relapsed/refractory DLBCL after 2+ prior lines of therapy").
- `planned_enrollment`: The planned/target number of patients to be enrolled at study initiation.
- `experimental_arm`: Description of the treatment given in the experimental arm.
- `control_arm`: Description of the treatment given in the control/comparator arm.
- `trial_design`: Overall design type (e.g., "Randomized, double-blind, placebo-controlled, multicenter Phase 3").
- `inclusion_exclusion_criteria`: Key inclusion and exclusion criteria for patient eligibility.
- `primary_endpoint`: The primary efficacy endpoint (e.g., "Overall Survival (OS)").
- `secondary_endpoints`: Key secondary endpoints (e.g., "PFS, ORR, Duration of Response, Quality of Life").
- `data_monitoring_committee`: Was there a Data Monitoring Committee? (Y/N).

---

## DOMAIN 3: Scientific & Pharmacological Profile
- `mechanism_of_action`: How the investigational drug works at a biological/molecular level.
- `first_in_class`: Is the investigational drug the first of its mechanism class? (Y/N/UNSURE).
- `best_in_class`: Is the investigational drug considered best-in-class versus competitors? (Y/N/UNSURE).

---

## DOMAIN 4: Timeline & Results
- `study_start_date`: The date the study started enrolling patients (YYYY-MM-DD or YYYY-MM).
- `primary_completion_date`: The date of primary data collection completion (YYYY-MM-DD or YYYY-MM).
- `study_end_date`: The full study completion date (YYYY-MM-DD or YYYY-MM).
- `study_results`: Summary of top-line results, if available (e.g., "Did not meet primary endpoint of OS; HR=0.89, p=0.21").

---

## DOMAIN 5: Failure Analysis (Complete only if trial failed to meet primary endpoint)
- `failure_primary_cause`: The primary root cause of failure (e.g., "Lack of Efficacy", "Safety Profile", "Operational/Enrollment Issues").
- `failure_efficacy_details`: If efficacy was the primary failure reason, provide quantitative detail (e.g., "HR for OS was 0.89, falling short of pre-specified threshold of 0.80").
- `failed_due_to_efficacy`: Did the trial fail primarily due to lack of efficacy? (Y/N).
- `failure_safety_details`: If safety was the primary failure reason, provide detail on the adverse events observed.
- `failed_due_to_safety`: Did the trial fail primarily due to a safety issue? (Y/N).
- `scientific_hypothesis_failure`: What was the underlying scientific hypothesis that proved incorrect? (e.g., "The target pathway was not the dominant driver of tumor growth in this population").
- `control_arm_strength_issue`: Was the failure attributable to an unexpectedly strong performance of the control arm? Provide detail if yes.

---

## DOMAIN 6: Phase 2 vs Phase 3 Comparison (Complete if both phases exist)
- `phase2_phase3_same_design`: Was the trial design consistent between Phase 2 and Phase 3? (Y/N/Partial — explain differences).
- `phase2_phase3_same_population`: Was the patient population the same between Phase 2 and Phase 3? (Y/N/Partial — explain differences).
- `phase2_phase3_same_dose`: Was the dose the same between Phase 2 and Phase 3? (Y/N/Partial — explain differences).
- `phase2_phase3_same_criteria`: Were the inclusion/exclusion criteria the same between Phase 2 and Phase 3? (Y/N/Partial — explain differences).
- `phase2_phase3_efficacy_comparison`: Quantitative comparison of efficacy signals between Phase 2 and Phase 3 (e.g., "Phase 2 ORR: 45%; Phase 3 ORR: 28%").
- `phase2_patients_enrolled`: Number of patients enrolled in the Phase 2 study.
- `phase3_patients_enrolled`: Number of patients enrolled in the Phase 3 study.

---

## DOMAIN 7: Phase 3 Operational Details
- `phase3_num_sites`: Number of clinical sites in the Phase 3 study.
- `phase3_num_countries`: Number of countries in the Phase 3 study.
- `phase3_countries_list`: Comma-separated list of countries where the Phase 3 study was conducted.
- `phase3_lead_pi`: Name of the lead Principal Investigator for the Phase 3 study.

---

## DOMAIN 8: Leadership & Executives (at time of trial start)
- `sponsor_ceo`: Name of the CEO of the primary sponsor company during the trial's start year.
- `sponsor_cso`: Name of the CSO (Chief Scientific Officer) of the primary sponsor during the trial's start year.
- `sponsor_cmo`: Name of the CMO (Chief Medical Officer) of the primary sponsor during the trial's start year.

---

## DOMAIN 9: Financial & Investor Profile
- `private_investors`: Complete list of investors; specifically flag which ones invested when the company was still privately held.
- `pharma_partners`: Names of any pharma partnership or licensing deals relevant to the investigational drug.
- `ipo_date`: The date the primary sponsor company went public (YYYY-MM-DD).
- `ipo_funds_raised`: Total dollar amount raised at IPO (e.g., "$230M").
- `secondary_offering_details`: Was a secondary offering issued to fund Phase 2 or Phase 3? If yes, how much was raised and when?

---

## DOMAIN 10: Regulatory History
- `fda_adcom_findings`: Key takeaways from any FDA Advisory Committee (AdCom) meetings regarding this drug or trial.
- `fda_crl_takeaways`: Key takeaways from any Complete Response Letters (CRLs) issued by the FDA for this drug.
