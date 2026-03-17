

from pathlib import Path
from openpyxl import Workbook, load_workbook
from openpyxl.styles import PatternFill, Font
from models.sitestate import SiteState



#update this to make sure its accurate 
#this is an outline
rpm_groups = {
    "Construction Products Group": [ #cpg is done
        "Tremco",
        "Dryvit",
        "Nudura",
        "Euclid Chemical",
        "illbruck",
        "Flowcrete",
        "Nullifire",
        "Vandex",
        "Viapol",
        "Key Resin Company",
        "Legend Brands",
        "DRI-EAZ",
        "Prochem", 
        "fema",
        "structure care"
    ],
    
"Performance Coatings Group": [
    "AD Fire Protection",
    "Agpro",
    "API S.p.A.",
    "API Applied Polymerics",
    "Arnette Polymers",
    "Bison",
    "Carboline",
    "Dudick",
    "Fibergrate",
    "FibreGrid",
    "FinishWorks",
    "FPT Infrastructure",
    "Holton Food Products",
    "Hummervoll",
    "Ignifugaciones Argos",
    "Kemtile",
    "Kop-Coat",
    "Logiball",
    "Mantrose-Haeuser",
    "Mohawk",
    "Morrells",
    "NatureSeal",
    "Perlindustria",
    "Perlita y Vermiculita",
    "Pettit",
    "Plasite",
    "Prime Resins",
    "Profile Food",
    "Ramuc",
    "Specialty Polymer Coatings (SPC)",
    "Stonhard",
    "Strathmore",
    "TCI Powder Coatings",
    "ThruBeam",
    "Tuff Coat",
    "ValvTect"
],
    
"Consumer Group": [
    "Alex Plus",
    "DAP",
    "DAP Foam",
    "DayGlo",
    "EpoxyShield",
    "Gator Finishing Products",
    "Kirker",
    "Krud Kutter",
    "Kwik Seal",
    "Mathys",
    "Mean Green",
    "Miracle Sealants",
    "Modern Masters",
    "Okon",
    "Plastic Wood",
    "Prochemko",
    "Radiant Color",
    "Ready Seal",
    "RockSolid",
    "Roto-Rooter",
    "Rust-Oleum",
    "Seal-Krete",
    "Spraymate",
    "SPS Group",
    "Stops Rust",
    "Testors",
    "The Pink Stuff",
    "Tor Coatings",
    "Touch ’n Foam",
    "Touch ’n Seal",
    "Universal",
    "Varathane",
    "Watco",
    "Watco UK",
    "Whink",
    "Wolman",
    "Zinsser"
  ]

}

# Build a reverse lookup: normalised account fragment → group name
_account_to_group = {}
for _group, _accounts in rpm_groups.items():
    for _name in _accounts:
        _account_to_group[_name.lower().replace(" ", "").replace("-", "")] = _group


# Abbreviations / keywords that appear in domains and map to a group
_group_keywords = {
    "Construction Products Group": ["cpg", "constructionproducts"],
    "Performance Coatings Group":  ["pcg", "performancecoatings"],
    "Consumer Group":              ["consumer", "consumergroup"],
}


def group_for_account(account: str | None) -> str | None:
    """Return the RPM group name for an account, or None."""
    if not account:
        return None
    key = account.lower().replace(" ", "").replace("-", "")
    # exact match first
    if key in _account_to_group:
        return _account_to_group[key]
    # substring match against brand names
    for fragment, group in _account_to_group.items():
        if fragment in key or key in fragment:
            return group
    # keyword/abbreviation match (e.g. "cpg" in "cpgeurope")
    for group, keywords in _group_keywords.items():
        for kw in keywords:
            if kw in key:
                return group
    return None


def update_data(results: list): 
    filename = Path("ComplianceData/blank_websites_checklist.xlsx")

    blue_fill = PatternFill(start_color="BDD7EE", end_color="BDD7EE", fill_type="solid")
    black_font = Font(color="000000", bold=True)

    if filename.exists() and filename.stat().st_size > 0:
        wb = load_workbook(filename)
        ws = wb.active
    else:
        wb = Workbook()
        ws = wb.active
        # Write header row from the first result's keys
        if results:
            headers = list(results[0].model_dump().keys())
            ws.append(headers)
            for cell in ws[1]:
                cell.fill = blue_fill
                cell.font = black_font

    for result in results:
        row = result.model_dump()
        # Convert list/dict values to strings for Excel compatibility
        values = [
            ", ".join(v) if isinstance(v, list) else str(v) if isinstance(v, (dict, list)) else v
            for v in row.values()
        ]
        ws.append(values)

        for key, value in row.items():
            print(f"{key}: {value}")

    wb.save(filename)


def check_row(domain_name): 
    pass
    #function to check if the domain name is already in the csv 
    #if it is already logged update the values 


    


# def update_data(results: list):
#     filename = Path("ComplianceData/blank_websites_checklist.csv")
#     row = SiteState.model_dump()

#     file_exists = filename.exists() and filename.stat().st_size > 0

#     with open(filename, "a", newline="", encoding="utf-8") as f:
#         writer = csv.DictWriter(f, fieldnames=row.keys())

        
#         if not file_exists:
#             writer.writeheader()

#         writer.writerow(row)

#     for key, value in row.items():
#         print(f"{key}: {value}")