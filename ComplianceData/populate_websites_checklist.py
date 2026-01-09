


# needs to be tested
import csv
from pathlib import Path
from models.sitestate import SiteState





def update_data(results: list): 
    filename = Path("ComplianceData/blank_websites_checklist.csv")
    file_exists = filename.exists() and filename.stat().st_size > 0
    for result in results: 
        row = result.model_dump()
        with open(filename, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=row.keys())
            if not file_exists:
                writer.writeheader()
                file_exists = True

            writer.writerow(row)

        for key, value in row.items():
            print(f"{key}: {value}")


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