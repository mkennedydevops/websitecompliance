import pandas as pd 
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
    for domain in data["Domain Name"][:5]:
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

    print("============ Generating Report ============\n")
    report_path = generate_report(results)
    print(f"\nConsolidated report saved: {report_path}\n")

main()







