import sys
if sys.version_info[:2] != (3, 11):
    sys.exit(f"ERROR: Expected Python 3.11, got {sys.version}. Activate the .venv first.")

import pandas as pd 
from datetime import datetime
from pathlib import Path
from orchestrator import run_domain, normalize_domain
from models.sitestate import SiteState
from ComplianceData.populate_websites_checklist import update_data
from report_generator import generate_report



def retrieve_data(filename: str): 
    data = pd.read_excel(filename)
    return data 


def main(): 
    file = "ComplianceData/Blank_Websites_check 2024.xlsx"

    
    data = retrieve_data(file)
    print("========== data retrieved ==========")

    results = []

    domains = 0
    for domain in data["Domain Name"]:
        domains += 1
        clean = normalize_domain(domain).replace("http://", "").replace("https://", "").rstrip("/")

        try:
            state = run_domain(domain)
        except Exception as e:
            print(f"[ERROR] Domain {domains} ({clean}) failed: {e}")
            state = SiteState(domain_name=clean, site_operational=False)

        # Use whatever domain_name the orchestrator settled on (may be fallback)
        display = state.domain_name or clean

        print(
            f"\n"
            f"════════════ DOMAIN {domains} ════════════\n"
            f"Domain:           {display}\n"
            f"domains counted:  {domains}\n"
            f"\n"
            f"State:\n"
            f"{state}\n"
            f"══════════════════════════════════════════\n"
        )

        results.append(state)
    print("============== Results =============\n")
    for result in results: 
        print( f"════════════════════════\n")
        print(result ,"\n")
    
    update_data(results)

    run_id = datetime.now().strftime("%Y-%m-%d_%H%M%S")

    csv_path = Path("data/evidence") / f"compliance_evidence_{run_id}.csv"
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([r.model_dump() for r in results]).to_csv(csv_path, index=False)
    print(f"\nEvidence CSV saved: {csv_path}")

    print("============ Generating Report ============\n")
    report_path = generate_report(results, run_id=run_id)
    print(f"\nConsolidated report saved: {report_path}\n")


if __name__ == "__main__":
    main()







