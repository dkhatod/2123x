import os
import json
from dotenv import load_dotenv
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from agent_nodes import (
    AgentState,
    node_clinical_and_scientific_research,
    node_financial_research,
    node_regulatory_research,
    node_merge_and_evaluate,
    node_human_input,
    node_update_airtable,
    should_ask_human,
    ALL_SCHEMA_KEYS,
)

load_dotenv()

# ==========================================
# WORKFLOW ASSEMBLY
# ==========================================

def build_workflow():
    workflow = StateGraph(AgentState)

    # --- Add Nodes ---
    workflow.add_node("clinical_and_scientific_research", node_clinical_and_scientific_research)
    workflow.add_node("financial_research", node_financial_research)
    workflow.add_node("regulatory_research", node_regulatory_research)
    workflow.add_node("merge_and_evaluate", node_merge_and_evaluate)
    workflow.add_node("human_input", node_human_input)
    workflow.add_node("update_airtable", node_update_airtable)

    # --- Define Flow ---
    # Research runs sequentially: Clinical → Financial → Regulatory
    # (Financial uses sponsor name found by Clinical; Regulatory uses drug name)
    workflow.set_entry_point("clinical_and_scientific_research")
    workflow.add_edge("clinical_and_scientific_research", "financial_research")
    workflow.add_edge("financial_research", "regulatory_research")
    workflow.add_edge("regulatory_research", "merge_and_evaluate")

    # After merge, route based on confidence
    workflow.add_conditional_edges(
        "merge_and_evaluate",
        should_ask_human,
        {
            "human_input": "human_input",
            "update_airtable": "update_airtable",
        },
    )

    workflow.add_edge("human_input", "update_airtable")
    workflow.add_edge("update_airtable", END)

    memory = MemorySaver()
    return workflow.compile(checkpointer=memory, interrupt_before=["human_input"])


# ==========================================
# FIELD DESCRIPTIONS FOR HUMAN PROMPTS
# ==========================================
FIELD_DESCRIPTIONS = {
    "trial_phase": "Trial Phase (e.g., Phase 3)",
    "investigational_drug": "Investigational Drug name(s)",
    "primary_sponsor": "Primary Sponsor company name",
    "disease_indication": "Disease Indication (e.g., Non-Small Cell Lung Cancer)",
    "primary_endpoint": "Primary Endpoint (e.g., Overall Survival)",
    "study_results": "Top-line Study Results (e.g., 'Did not meet OS endpoint; HR=0.89, p=0.21')",
    "mechanism_of_action": "Mechanism of Action for the investigational drug",
    "failed_due_to_efficacy": "Failed due to lack of efficacy? (Y/N)",
    "failed_due_to_safety": "Failed due to safety issue? (Y/N)",
    "sponsor_ceo": "CEO of the primary sponsor during trial start year",
    "ipo_funds_raised": "Funds raised at IPO (e.g., $230M)",
    "first_in_class": "First in Class? (Y/N)",
    "best_in_class": "Best in Class? (Y/N)",
    "ipo_date": "IPO date (YYYY-MM-DD)",
}


# ==========================================
# MAIN EXECUTION LOOP
# ==========================================

if __name__ == "__main__":
    app = build_workflow()

    print("\n" + "=" * 60)
    print("🧬  CLINICAL TRIAL INTELLIGENCE AGENT  🧬")
    print("    53-Field Autonomous Research System")
    print("=" * 60)

    while True:
        target_trial = input("\nEnter Trial ID (e.g. NCT04280341) or 'quit': ").strip()
        if target_trial.lower() == "quit":
            break
        if not target_trial:
            continue

        thread_config = {"configurable": {"thread_id": target_trial}}
        initial_state: AgentState = {
            "trial_id": target_trial,
            "extracted_data": {},
            "unsure_fields": [],
            "domain_results": {},
            "ready_for_db": False,
        }

        print(f"\n🚀 Launching research pipeline for {target_trial}...\n")

        # Run until interrupt or completion
        for event in app.stream(initial_state, thread_config):
            node_name = list(event.keys())[0]
            print(f"   ✔ Node complete: {node_name}")

        state = app.get_state(thread_config)

        # -----------------------------------------------
        # HUMAN-IN-THE-LOOP: Collect missing critical fields
        # -----------------------------------------------
        if "human_input" in state.next:
            unsure_keys = state.values.get("unsure_fields", [])
            current_data = state.values.get("extracted_data", {})

            print("\n" + "!" * 60)
            print("🚨  HUMAN INPUT REQUIRED  🚨")
            print(f"    {len(unsure_keys)} critical field(s) could not be resolved:")
            for k in unsure_keys:
                print(f"    • {FIELD_DESCRIPTIONS.get(k, k)}")
            print("!" * 60 + "\n")

            for key in unsure_keys:
                label = FIELD_DESCRIPTIONS.get(key, key)
                human_answer = input(f"➤  {label}\n   Enter value (or press Enter to keep UNSURE): ").strip()
                if human_answer:
                    current_data[key] = human_answer
                    print(f"   ✅ Saved: {key} = '{human_answer}'")
                else:
                    print(f"   ⏭  Skipped: {key} remains UNSURE")

            print("\nInjecting your inputs into agent memory...\n")
            app.update_state(thread_config, {"extracted_data": current_data})

            # Resume the workflow from the human_input node
            for event in app.stream(None, thread_config):
                node_name = list(event.keys())[0]
                print(f"   ✔ Node complete: {node_name}")

        # -----------------------------------------------
        # SUMMARY REPORT
        # -----------------------------------------------
        final_state = app.get_state(thread_config)
        final_data = final_state.values.get("extracted_data", {})

        total_fields = len(ALL_SCHEMA_KEYS)
        resolved = sum(1 for k in ALL_SCHEMA_KEYS if final_data.get(k, "UNSURE") != "UNSURE")
        unsure_count = total_fields - resolved

        print("\n" + "=" * 60)
        print(f"✅  COMPLETE: {target_trial}")
        print(f"   Fields resolved : {resolved}/{total_fields}")
        print(f"   Fields UNSURE   : {unsure_count}/{total_fields}")
        if unsure_count > 0:
            still_unsure = [k for k in ALL_SCHEMA_KEYS if final_data.get(k, "UNSURE") == "UNSURE"]
            print(f"   UNSURE fields   : {', '.join(still_unsure)}")
        print("=" * 60)
