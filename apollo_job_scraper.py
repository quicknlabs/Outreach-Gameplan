import os
import requests
import json
import csv

# HOW TO USE THIS SCRIPT:
# 1. Run: pip install requests
# 2. Add your Apollo API key below.
# 3. For the most accurate targeting, we highly recommend building your search in the Apollo.io UI 
#    first (filtering for companies actively hiring Administrators). Then, copy that exact JSON 
#    payload from your browser's network tab and replace the `payload` dictionary below.

APOLLO_API_KEY = os.getenv("APOLLO_API_KEY", "YOUR_API_KEY_HERE")
URL = "https://api.apollo.io/v1/mixed_people/search"

def fetch_apollo_leads():
    headers = {
        "Cache-Control": "no-cache",
        "Content-Type": "application/json",
        "x-api-key": APOLLO_API_KEY
    }
    
    # This is a starter payload for targeting Decision Makers in small businesses.
    # To target businesses specifically "hiring", Apollo's easiest method is using the 
    # Job Postings filter in their UI, and copying the network request payload here.
    payload = {
        "q_keywords": "hiring administrator, hiring receptionist, medical practice",
        "person_titles": ["owner", "founder", "ceo", "managing director", "practice manager", "office manager"],
        "organization_num_employees_ranges": ["1,10", "11,20", "21,50"],
        "page": 1,
        "per_page": 20 # Apollo API allows up to 100 per page for paid tiers
    }

    print("Fetching leads from Apollo API...")
    response = requests.post(URL, headers=headers, json=payload)
    
    if response.status_code != 200:
        print(f"Error {response.status_code} - {response.text}")
        print("Make sure your API key is correct and you have API credits available.")
        return

    data = response.json()
    people = data.get('people', [])
    
    if not people:
        print("No leads found with those filters.")
        return
        
    print(f"Found {len(people)} leads. Extracting data into apollo_leads.csv...")
    
    with open('apollo_leads.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Name', 'Title', 'Email', 'LinkedIn', 'Company', 'Website', 'Phone'])
        
        for person in people:
            name = f"{person.get('first_name', '')} {person.get('last_name', '')}".strip()
            title = person.get('title', '')
            email = person.get('email', 'No Email')
            linkedin = person.get('linkedin_url', '')
            
            org = person.get('organization', {})
            company = org.get('name', '')
            website = org.get('website_url', '')
            phone = org.get('primary_phone', '')
            
            writer.writerow([name, title, email, linkedin, company, website, phone])
            
    print("Done! Check apollo_leads.csv for your target audience.")

if __name__ == "__main__":
    fetch_apollo_leads()
