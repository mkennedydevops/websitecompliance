import csv
rows = list(csv.DictReader(open('ComplianceData/full_run_3_9_26.csv','r',encoding='utf-8-sig')))
for r in rows:
    dn = r['domain_name'].lower()
    if 'concrobium.au' in dn or 'carboline.sg' in dn:
        print(f"{r['domain_name']}:")
        print(f"  site_operational: {r['site_operational']}")
        print(f"  any_site_redirection: {r['any_site_redirection']}")
        print(f"  group: {r['group']}")
        print()
