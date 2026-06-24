import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

from blob_storage import upload_file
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

    start_wall = datetime.now()
    start_perf = time.perf_counter()
    print(f"========== run started: {start_wall:%Y-%m-%d %H:%M:%S} ==========")

    data = retrieve_data(file)
    print("========== data retrieved ==========")

    results = []

    domains_list = list(data["Domain Name"])
    total = len(domains_list)

    def process_domain(idx_domain):
        idx, domain = idx_domain
        clean = normalize_domain(domain).replace("http://", "").replace("https://", "").rstrip("/")
        try:
            state, dead_links = run_domain(domain)
        except Exception as e:
            logger.error("Domain %d (%s) failed: %s", idx, clean, e)
            state = SiteState(domain_name=clean, site_operational=False)
            dead_links = []

        display = state.domain_name or clean
        print(
            f"\n"
            f"============ DOMAIN {idx}/{total} ============\n"
            f"Domain:           {display}\n"
            f"Dead links found: {len(dead_links)}\n"
            f"\n"
            f"State:\n"
            f"{state}\n"
            f"==========================================\n"
        )
        return idx, state, dead_links

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(process_domain, (i, d)): i for i, d in enumerate(domains_list, 1)}
        for future in as_completed(futures):
            idx, state, dead_links = future.result()
            results.append((idx, state, dead_links))

    #sort by original order
    results.sort(key=lambda x: x[0])
    all_dead_links = [link for _, _, links in results for link in links]
    results = [state for _, state, _ in results]

    print("============== Results =============\n")
    for result in results:
        print("========================\n")
        print(result, "\n")

    update_data(results)

    run_id = datetime.now().strftime("%Y-%m-%d_%H%M%S")

    csv_path = Path("data/evidence") / f"compliance_evidence_{run_id}.csv"
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    evidence_df = pd.DataFrame([r.model_dump() for r in results])
    evidence_df.to_csv(csv_path, index=False)
    print(f"\nEvidence CSV saved: {csv_path}")
    upload_file(str(csv_path), "evidence")

    #dead-links CSV — one row per dead homepage anchor across all sites
    dead_links_path = Path("data/evidence") / f"dead_links_{run_id}.csv"
    pd.DataFrame(
        all_dead_links,
        columns=["domain_name", "url", "link_text", "status", "is_dead"],
    ).to_csv(dead_links_path, index=False)
    print(f"Dead links CSV saved: {dead_links_path} ({len(all_dead_links)} dead links)")
    upload_file(str(dead_links_path), "evidence")

    #dead-domain summary — surface the sites whose homepage didn't load.
    dead = [r for r in results if r.site_operational is False]
    dead_csv_path = Path("data/evidence") / f"dead_domains_{run_id}.csv"
    pd.DataFrame(
        [{"domain_name": r.domain_name, "any_site_redirection": r.any_site_redirection} for r in dead]
    ).to_csv(dead_csv_path, index=False)
    print(f"\n============ DEAD DOMAINS ({len(dead)}/{len(results)}) ============")
    for r in dead:
        print(f"  - {r.domain_name}")
    print(f"Dead domains CSV saved: {dead_csv_path}")
    upload_file(str(dead_csv_path), "evidence")

    print("============ Generating Report ============\n")
    report_path = generate_report(results, run_id=run_id)
    print(f"\nConsolidated report saved: {report_path}\n")
    upload_file(report_path, "reports")

    elapsed = timedelta(seconds=round(time.perf_counter() - start_perf))
    end_wall = datetime.now()
    print(f"========== run finished: {end_wall:%Y-%m-%d %H:%M:%S} (elapsed {elapsed}) ==========")


if __name__ == "__main__":
    main()
