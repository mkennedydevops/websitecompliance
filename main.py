import sys
if sys.version_info[:2] != (3, 11):
    sys.exit(f"ERROR: Expected Python 3.11, got {sys.version}. Activate the .venv first.")

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import pandas as pd

from ComplianceData.populate_websites_checklist import update_data
from models.sitestate import SiteState
from orchestrator import normalize_domain, run_domain
from report_generator import generate_report

MAX_WORKERS = 5

logger = logging.getLogger(__name__)


def retrieve_data(filename: str):
    data = pd.read_excel(filename)
    return data


def main():
    file = "ComplianceData/Blank_Websites_check 2024.xlsx"

    data = retrieve_data(file)
    print("========== data retrieved ==========")

    results = []

    domains_list = list(data["Domain Name"])
    total = len(domains_list)

    def process_domain(idx_domain):
        idx, domain = idx_domain
        clean = normalize_domain(domain).replace("http://", "").replace("https://", "").rstrip("/")
        try:
            state = run_domain(domain)
        except Exception as e:
            logger.error("Domain %d (%s) failed: %s", idx, clean, e)
            state = SiteState(domain_name=clean, site_operational=False)

        display = state.domain_name or clean
        print(
            f"\n"
            f"============ DOMAIN {idx}/{total} ============\n"
            f"Domain:           {display}\n"
            f"\n"
            f"State:\n"
            f"{state}\n"
            f"==========================================\n"
        )
        return idx, state

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(process_domain, (i, d)): i for i, d in enumerate(domains_list, 1)}
        for future in as_completed(futures):
            idx, state = future.result()
            results.append((idx, state))

    #sort by original order
    results.sort(key=lambda x: x[0])
    results = [state for _, state in results]

    print("============== Results =============\n")
    for result in results:
        print("========================\n")
        print(result, "\n")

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
