import pandas as pd 
from orchestrator import run_domain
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

        state= run_domain(domain)

        print(
            f"\n"
            f"════════════ DOMAIN {domains} ════════════\n"
            f"Domain:           {domain}\n"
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







#implement tomorrow (Thursday 1/8)
#pseudo code for updated logic: 

#main():
    #for every domain in domains 
        #create sessions 
        #create state object for domain 
        #pass state object and session to the orchestrator 
        # save mutated state to a row of a csv 


#orchestrator (session, state) 
    #state = node1(session,state) 
    #state = node2(session,state) 
    #state = node3(session,state) 
    #state = node4(session,state) 
    #state = node5(session,state) 
    #return state 



# class session: 
    #page: page 
    #browser: browser 
    #context: context 

#class state: 
    #domain_name: domain_name 
    #country: country 
    #compliance_info: compliance info 


        