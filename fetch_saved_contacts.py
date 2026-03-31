import os
import requests
import json
import csv

# We read the API key from the .env file instead of hardcoding
def load_env():
    env_vars = {}
    try:
        with open('.env') as f:
            for line in f:
                if '=' in line:
                    k, v = line.strip().split('=', 1)
                    env_vars[k] = v
    except Exception:
        pass
    return env_vars

env = load_env()
APOLLO_API_KEY = env.get("APOLLO_API_KEY", "")

def fetch_saved_contacts():
    url = "https://api.apollo.io/v1/contacts/search"
    headers = {
        "Cache-Control": "no-cache",
        "Content-Type": "application/json",
        "x-api-key": APOLLO_API_KEY
    }
    
    # We pull the contacts that you just exported (which saves them to your account)
    payload = {
        "page": 1,
        "per_page": 100
    }

    print("Fetching your saved contacts directly from Apollo's internal CRM...")
    response = requests.post(url, headers=headers, json=payload)
    
    if response.status_code != 200:
        print(f"Error {response.status_code}: {response.text}")
        return

    data = response.json()
    contacts = data.get('contacts', [])
    
    if not contacts:
        print("No saved contacts found. Apollo might still be processing the export.")
        return
        
    print(f"Found {len(contacts)} saved contacts! Generating local CSV...")
    
    with open('apollo_leads.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['First Name', 'Last Name', 'Title', 'Email', 'Company', 'Website', 'Phone'])
        
        for c in contacts:
            first = c.get('first_name', '')
            last = c.get('last_name', '')
            title = c.get('title', '')
            email = c.get('email', 'No Email')
            
            org = c.get('organization', {})
            company = org.get('name', '') if org else ''
            website = org.get('website_url', '') if org else ''
            phone = c.get('sanitized_phone', '')
            
            writer.writerow([first, last, title, email, company, website, phone])
            
    print("Success! Your apollo_leads.csv has been fully generated and saved to your project folder.")

if __name__ == "__main__":
    fetch_saved_contacts()
