import os
import json
import requests
from typing import TypedDict, List, Dict, Any, Optional
from dotenv import load_dotenv

from langchain_core.tools import tool
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from tavily import TavilyClient
from pyairtable import Table

load_dotenv()

tavily_client = TavilyClient(api_key=os.environ.get("TAVILY_API_KEY"))

# ==========================================
# STATE DEFINITION — Full 53-field pipeline
# ==========================================
class AgentState(TypedDict):
    trial_id: str
    extracted_data: Dict[str, Any]       # The accumulating data payload
    unsure_fields: List[str]              # Fields still marked UNSURE after research
    domain_results: Dict[str, Any]        # Raw results from each domain subagent
    ready_for_db: bool


# ==========================================
# HELPERS
# ==========================================
def load_markdown(filepath: str) -> str:
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return f"[WARNING: {filepath} not found]"


def merge_dicts(base: Dict, override: Dict) -> Dict:
    """Merges two dicts; only overrides 'UNSURE' values with real values."""
    result = base.copy()
    for key, value in override.items():
        if key not in result or result[key] == "UNSURE":
            result[key] = value
    return result


ALL_SCHEMA_KEYS = [
    # Domain 1: Core Identity
    "trial_name", "trial_id", "primary_sponsor", "sponsor_2", "sponsor_3",
    "disease_indication", "trial_phase", "investigational_drug", "study_summary",
    # Domain 2: Design & Population
    "study_population", "planned_enrollment", "experimental_arm", "control_arm",
    "trial_design", "inclusion_exclusion_criteria", "primary_endpoint",
    "secondary_endpoints", "data_monitoring_committee",
    # Domain 3: Scientific Profile
    "mechanism_of_action", "first_in_class", "best_in_class",
    # Domain 4: Timeline & Results
    "study_start_date", "primary_completion_date", "study_end_date", "study_results",
    # Domain 5: Failure Analysis
    "failure_primary_cause", "failure_efficacy_details", "failed_due_to_efficacy",
    "failure_safety_details", "failed_due_to_safety",
    "scientific_hypothesis_failure", "control_arm_strength_issue",
    # Domain 6: Phase 2 vs 3
    "phase2_phase3_same_design", "phase2_phase3_same_population",
    "phase2_phase3_same_dose", "phase2_phase3_same_criteria",
    "phase2_phase3_efficacy_comparison", "phase2_patients_enrolled",
    "phase3_patients_enrolled",
    # Domain 7: Operational
    "phase3_num_sites", "phase3_num_countries", "phase3_countries_list",
    "phase3_lead_pi",
    # Domain 8: Leadership
    "sponsor_ceo", "sponsor_cso", "sponsor_cmo",
    # Domain 9: Financial
    "private_investors", "pharma_partners", "ipo_date",
    "ipo_funds_raised", "secondary_offering_details",
    # Domain 10: Regulatory
    "fda_adcom_findings", "fda_crl_takeaways",
]


def blank_schema(trial_id: str) -> Dict[str, Any]:
    """Returns a schema dict pre-filled with UNSURE for every field."""
    d = {k: "UNSURE" for k in ALL_SCHEMA_KEYS}
    d["trial_id"] = trial_id
    return d


# ==========================================
# TOOL DEFINITIONS
# ==========================================

@tool
def query_clinical_trials_api(trial_id: str) -> str:
    """
    Fetches structured baseline trial data from ClinicalTrials.gov v2 API.
    Returns the full protocolSection JSON. Always use this first.
    """
    print(f"   🔬 [TOOL] query_clinical_trials_api({trial_id})")
    url = f"https://clinicaltrials.gov/api/v2/studies/{trial_id}"
    try:
        response = requests.get(url, timeout=15)
        if response.status_code != 200:
            return f"Error: HTTP {response.status_code} — trial not found."
        return json.dumps(response.json().get("protocolSection", {}), indent=2)
    except Exception as e:
        return f"Error fetching trial: {str(e)}"


@tool
def search_scientific_literature(query: str) -> str:
    """
    Searches PubMed, bioRxiv, and medical journals for published research.
    Use for: mechanism of action, FIC/BIC classification, Phase 2 results,
    lead PI names, and scientific failure analysis.
    """
    print(f"   🔬 [TOOL] search_scientific_literature('{query}')")
    try:
        result = tavily_client.search(
            query=query,
            search_depth="advanced",
            include_domains=["pubmed.ncbi.nlm.nih.gov", "nejm.org", "thelancet.com",
                             "jamanetwork.com", "clinicaltrials.gov", "biorxiv.org",
                             "nature.com", "science.org", "ascopost.com"]
        )
        return json.dumps([{"url": r["url"], "content": r["content"]} for r in result["results"]], indent=2)
    except Exception as e:
        return f"Search failed: {str(e)}"


@tool
def search_sec_database(query: str) -> str:
    """
    Searches SEC EDGAR, Crunchbase, and financial databases for corporate
    financial records. Use for: IPO date, funds raised, secondary offerings,
    investor lists (from S-1 prospectus), and pharma partnerships.
    """
    print(f"   💰 [TOOL] search_sec_database('{query}')")
    try:
        result = tavily_client.search(
            query=query,
            search_depth="advanced",
            include_domains=["sec.gov", "finance.yahoo.com", "crunchbase.com",
                             "pitchbook.com", "businesswire.com", "prnewswire.com"]
        )
        return json.dumps([{"url": r["url"], "content": r["content"]} for r in result["results"]], indent=2)
    except Exception as e:
        return f"Search failed: {str(e)}"


@tool
def search_fda_records(query: str) -> str:
    """
    Searches FDA.gov for regulatory history: Advisory Committee meetings,
    Complete Response Letters (CRLs), PDUFA dates, and approval history.
    """
    print(f"   📋 [TOOL] search_fda_records('{query}')")
    try:
        result = tavily_client.search(
            query=query,
            search_depth="advanced",
            include_domains=["fda.gov", "drugs.fda.gov"]
        )
        return json.dumps([{"url": r["url"], "content": r["content"]} for r in result["results"]], indent=2)
    except Exception as e:
        return f"Search failed: {str(e)}"


@tool
def general_web_search(query: str) -> str:
    """
    Searches the open web for information not available in structured databases.
    Use for: C-suite executive names at a specific year, pharma partnerships,
    press releases, news, and trial failure analyses.
    """
    print(f"   🌐 [TOOL] general_web_search('{query}')")
    try:
        result = tavily_client.search(query=query, search_depth="advanced")
        return json.dumps([{"url": r["url"], "content": r["content"]} for r in result["results"]], indent=2)
    except Exception as e:
        return f"Search failed: {str(e)}"


ALL_TOOLS = [
    query_clinical_trials_api,
    search_scientific_literature,
    search_sec_database,
    search_fda_records,
    general_web_search,
]

TOOL_MAP = {t.name: t for t in ALL_TOOLS}


# ==========================================
# CORE AUTONOMOUS RESEARCH LOOP
# ==========================================

def run_research_agent(
    trial_id: str,
    system_prompt: str,
    user_prompt: str,
    tools_subset: list,
    model: str = "claude-opus-4-5",
) -> Dict[str, Any]:
    """
    Runs a single autonomous agent loop with tool use until the model stops 
    calling tools and emits a final JSON output.

    Returns a dict of extracted fields (possibly partial, with UNSURE for unknowns).
    """
    llm = ChatAnthropic(model=model, temperature=0, max_tokens=4096)
    llm_with_tools = llm.bind_tools(tools_subset)

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ]

    tool_map_local = {t.name: t for t in tools_subset}

    while True:
        response = llm_with_tools.invoke(messages)
        messages.append(response)

        if not response.tool_calls:
            break

        for tc in response.tool_calls:
            selected = tool_map_local.get(tc["name"])
            if not selected:
                output = f"Error: tool '{tc['name']}' not found."
            else:
                output = selected.invoke(tc["args"])
            messages.append(ToolMessage(content=str(output), tool_call_id=tc["id"]))

    # Parse the final JSON from the agent's last message
    raw = response.content.strip() if isinstance(response.content, str) else ""

    # Strip markdown fences if the model ignores instructions
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        print(f"   ⚠️  Could not parse JSON from agent response. Raw:\n{raw[:500]}")
        return {}


# ==========================================
# NODE 1 — CLINICAL TRIALS + SCIENTIFIC RESEARCH
# ==========================================

def node_clinical_and_scientific_research(state: AgentState) -> dict:
    trial_id = state["trial_id"]
    print(f"\n--- [NODE 1: CLINICAL + SCIENTIFIC RESEARCH] {trial_id} ---")

    schema_doc = load_markdown("docs/schema.md")
    instructions = load_markdown("docs/claude.md")

    system_prompt = f"""{instructions}

You are focused on DOMAINS 1–6 of the schema (Core Identity, Trial Design, Scientific Profile, Timeline/Results, Failure Analysis, Phase 2 vs 3 Comparison).

TARGET SCHEMA (output these keys only):
trial_name, trial_id, primary_sponsor, sponsor_2, sponsor_3, disease_indication, trial_phase,
investigational_drug, study_summary, study_population, planned_enrollment, experimental_arm,
control_arm, trial_design, inclusion_exclusion_criteria, primary_endpoint, secondary_endpoints,
data_monitoring_committee, mechanism_of_action, first_in_class, best_in_class,
study_start_date, primary_completion_date, study_end_date, study_results,
failure_primary_cause, failure_efficacy_details, failed_due_to_efficacy,
failure_safety_details, failed_due_to_safety, scientific_hypothesis_failure,
control_arm_strength_issue, phase2_phase3_same_design, phase2_phase3_same_population,
phase2_phase3_same_dose, phase2_phase3_same_criteria, phase2_phase3_efficacy_comparison,
phase2_patients_enrolled, phase3_patients_enrolled,
phase3_num_sites, phase3_num_countries, phase3_countries_list, phase3_lead_pi

Use query_clinical_trials_api FIRST. Then use search_scientific_literature for MoA, FIC/BIC, and Phase 2 data.
"""

    result = run_research_agent(
        trial_id=trial_id,
        system_prompt=system_prompt,
        user_prompt=f"Research Trial ID: {trial_id}. Populate all fields in your target schema. Output final JSON when done.",
        tools_subset=[query_clinical_trials_api, search_scientific_literature, general_web_search],
    )

    return {"domain_results": {"clinical_scientific": result}}


# ==========================================
# NODE 2 — FINANCIAL & INVESTOR RESEARCH
# ==========================================

def node_financial_research(state: AgentState) -> dict:
    trial_id = state["trial_id"]
    primary_sponsor = state.get("domain_results", {}).get("clinical_scientific", {}).get("primary_sponsor", "UNSURE")
    drug_name = state.get("domain_results", {}).get("clinical_scientific", {}).get("investigational_drug", "UNSURE")
    start_year = state.get("domain_results", {}).get("clinical_scientific", {}).get("study_start_date", "")[:4] or "UNSURE"

    print(f"\n--- [NODE 2: FINANCIAL RESEARCH] Sponsor: {primary_sponsor} ---")

    system_prompt = f"""You are a pharmaceutical financial analyst agent. Your job is to research the financial and investor history of {primary_sponsor}, the sponsor of trial {trial_id}.

TARGET SCHEMA (output ONLY these keys):
private_investors, pharma_partners, ipo_date, ipo_funds_raised, secondary_offering_details,
sponsor_ceo, sponsor_cso, sponsor_cmo

Instructions:
- Use search_sec_database to find the S-1 prospectus, IPO date, funds raised, and investor list.
- Use general_web_search to find the CEO, CSO, and CMO of {primary_sponsor} during {start_year}.
- Search for secondary offerings that may have funded the Phase 2 or Phase 3 trial for {drug_name}.
- For investor list: the S-1 prospectus 'principal shareholders' section is the best source.
- Only output UNSURE after 2+ failed search attempts per field.

Output ONLY a raw JSON object with the exact keys listed above. No markdown, no explanation.
"""

    result = run_research_agent(
        trial_id=trial_id,
        system_prompt=system_prompt,
        user_prompt=f"Research financial data for {primary_sponsor} (trial: {trial_id}, drug: {drug_name}, start year: {start_year}).",
        tools_subset=[search_sec_database, general_web_search],
    )

    return {"domain_results": {**state.get("domain_results", {}), "financial": result}}


# ==========================================
# NODE 3 — REGULATORY RESEARCH
# ==========================================

def node_regulatory_research(state: AgentState) -> dict:
    trial_id = state["trial_id"]
    drug_name = state.get("domain_results", {}).get("clinical_scientific", {}).get("investigational_drug", "UNSURE")
    primary_sponsor = state.get("domain_results", {}).get("clinical_scientific", {}).get("primary_sponsor", "UNSURE")

    print(f"\n--- [NODE 3: REGULATORY RESEARCH] Drug: {drug_name} ---")

    system_prompt = f"""You are an FDA regulatory intelligence agent. Your job is to research the regulatory history of {drug_name} from {primary_sponsor} in the context of trial {trial_id}.

TARGET SCHEMA (output ONLY these keys):
fda_adcom_findings, fda_crl_takeaways

Instructions:
- Use search_fda_records to find any Advisory Committee meetings for {drug_name}.
  - Search: "{drug_name} FDA Advisory Committee"
  - Also try: "{drug_name} {primary_sponsor} FDA AdCom"
- Use search_fda_records to find any Complete Response Letters (CRLs).
  - Search: "{drug_name} FDA Complete Response Letter"
  - Also try: "{drug_name} CRL FDA review"
- If no AdCom or CRL is found after 2 attempts each, output UNSURE.
- Summarize findings concisely: date, vote/outcome, and key issues raised.

Output ONLY a raw JSON object with the exact keys listed above. No markdown, no explanation.
"""

    result = run_research_agent(
        trial_id=trial_id,
        system_prompt=system_prompt,
        user_prompt=f"Research FDA regulatory history for {drug_name} (sponsor: {primary_sponsor}, trial: {trial_id}).",
        tools_subset=[search_fda_records, general_web_search],
    )

    return {"domain_results": {**state.get("domain_results", {}), "regulatory": result}}


# ==========================================
# NODE 4 — MERGE & EVALUATE CONFIDENCE
# ==========================================

def node_merge_and_evaluate(state: AgentState) -> dict:
    print("\n--- [NODE 4: MERGE & CONFIDENCE EVALUATION] ---")

    trial_id = state["trial_id"]
    base = blank_schema(trial_id)
    domain_results = state.get("domain_results", {})

    # Merge all domain results (real values override UNSURE)
    for domain_key in ["clinical_scientific", "financial", "regulatory"]:
        domain_data = domain_results.get(domain_key, {})
        base = merge_dicts(base, domain_data)

    # Ensure trial_id is always correct
    base["trial_id"] = trial_id

    # Find all still-UNSURE fields
    unsure = [k for k, v in base.items() if v == "UNSURE"]

    # Determine criticality — these fields MUST have a human answer if UNSURE
    critical_fields = {
        "trial_phase", "investigational_drug", "primary_sponsor",
        "disease_indication", "primary_endpoint", "study_results",
        "mechanism_of_action", "failed_due_to_efficacy", "failed_due_to_safety",
        "sponsor_ceo", "ipo_funds_raised",
    }
    critical_unsure = [f for f in unsure if f in critical_fields]

    if critical_unsure:
        print(f"   ⚠️  {len(critical_unsure)} critical fields still UNSURE: {critical_unsure}")
        return {"extracted_data": base, "unsure_fields": critical_unsure, "ready_for_db": False}

    if unsure:
        print(f"   ℹ️  {len(unsure)} non-critical fields UNSURE (acceptable for DB push): {unsure}")
    else:
        print("   ✅ All fields resolved.")

    return {"extracted_data": base, "unsure_fields": unsure, "ready_for_db": True}


# ==========================================
# NODE 5 — HUMAN INPUT (Pause Point)
# ==========================================

def node_human_input(state: AgentState) -> dict:
    """
    Injection point for human-provided values.
    The actual user input is injected externally via app.update_state().
    This node just marks the workflow ready to proceed to Airtable.
    """
    print("\n--- [NODE 5: HUMAN INPUT RECEIVED] ---")
    return {"ready_for_db": True, "unsure_fields": []}


# ==========================================
# NODE 6 — AIRTABLE WRITE
# ==========================================

def node_update_airtable(state: AgentState) -> dict:
    print("\n--- [NODE 6: UPDATING AIRTABLE] ---")

    AIRTABLE_TOKEN = os.environ.get("AIRTABLE_TOKEN")
    BASE_ID = os.environ.get("AIRTABLE_BASE_ID")
    TABLE_NAME = os.environ.get("AIRTABLE_TABLE_NAME", "Clinical_Trials")

    final_data = state["extracted_data"]

    if AIRTABLE_TOKEN and BASE_ID:
        try:
            table = Table(AIRTABLE_TOKEN, BASE_ID, TABLE_NAME)

            # Airtable field names may differ from schema keys — map them here
            # By default we use the schema key directly as the Airtable field name.
            # Add mappings below if your Airtable columns have different names:
            field_name_map = {
                # "schema_key": "Airtable Column Name",
                # e.g. "trial_id": "NCT Number",
            }

            airtable_record = {
                field_name_map.get(k, k): v
                for k, v in final_data.items()
            }

            table.create(airtable_record)
            print(f"   ✅ Successfully wrote {state['trial_id']} to Airtable.")
        except Exception as e:
            print(f"   ❌ Airtable write failed: {str(e)}")
    else:
        print("   ⚠️  AIRTABLE_TOKEN or AIRTABLE_BASE_ID not set. Printing data instead:\n")
        print(json.dumps(final_data, indent=2))

    return state


# ==========================================
# ROUTING LOGIC
# ==========================================

def should_ask_human(state: AgentState) -> str:
    if state.get("ready_for_db"):
        return "update_airtable"
    return "human_input"
