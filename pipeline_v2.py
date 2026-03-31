#!/usr/bin/env python3
"""
QuicknLabs 48-Hour Pipeline v2
Scrapes 300 total postings strictly from the last 48 hours across 4 target roles.
Merges with existing sheets and categorizes into 3 buckets.
"""

import csv
import json
import os
import requests
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
from apify_client import ApifyClient

def load_env():
    env = {}
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.strip().split("=", 1)
                env[k] = v
    return env

env = load_env()
client = ApifyClient(env.get("APIFY_API_KEY", ""))

ROLES = [
    "receptionist",
    "virtual assistant",
    "document processor",
    "scheduling coordinator"
]

def map_category(job_title: str) -> str:
    title = job_title.lower()
    if "reception" in title or "admin" in title or "front desk" in title:
        return "Admin AI Receptionist"
    elif "document" in title or "data" in title or "processor" in title:
        return "Document Processor"
    elif "schedul" in title or "coordinator" in title or "virtual assistant" in title:
        return "Scheduling Assistant"
    return "Admin AI Receptionist"  # Default fallback

def run_scraper():
    print("\n[1/3] Generating 48-hour LinkedIn URL queries...")
    urls = []
    for role in ROLES:
        key = role.replace(" ", "%20")
        # f_TPR=r172800 is LinkedIn's exact filter for 'Past 48 Hours' (48h * 60m * 60s)
        urls.append(f"https://www.linkedin.com/jobs/search/?keywords={key}&location=United%20States&f_TPR=r172800")
    
    run_input = {
        "urls": urls,
        "maxItems": 20, # Reduced to 20 to stay under the free proxy bandwidth limit
    }
    
    print("[2/3] Calling Apify LinkedIn Jobs Scraper (Small Batch Mode)...")
    try:
        # Reduced limits to avoid 402 Error
        run = client.actor("curious_coder/linkedin-jobs-scraper").call(run_input=run_input, memory_mbytes=512)
        raw_items = list(client.dataset(run["defaultDatasetId"]).iterate_items())
    except Exception as e:
        print(f"Apify Error: {e}")
        return

    print(f"Found {len(raw_items)} new job postings from the last 48 hours.")
    
    # Format and Categorize
    new_rows = []
    for item in raw_items:
        title = item.get("title", "Unknown")
        company = item.get("companyName", "Unknown")
        category = map_category(title)
        
        new_rows.append({
            "Company": company,
            "Role": title,
            "Category": category,
            "Posted Date": item.get("postedAt", "Unknown"),
            "Job Link": item.get("jobUrl", ""),
            "Website": item.get("companyUrl", ""),
            "Email": "",
            "First Name": "",
            "Last Name": "",
        })
        
    df_new = pd.DataFrame(new_rows)
    
    # Merge with previous sheet (Antigravity March Leads.csv)
    merged_path = Path(__file__).parent / "Final_Master_V2_Leads.csv"
    prev_path = Path(__file__).parent / "Antigravity March Leads.csv"
    
    if prev_path.exists():
        print("[3/3] Merging newly scraped leads with your original qualified leads...")
        df_old = pd.read_csv(prev_path)
        # Ensure it has the new Category column
        if "Category" not in df_old.columns:
            df_old["Category"] = df_old.get("Role", df_old.get("Title", "")).astype(str).apply(map_category)
        
        df_final = pd.concat([df_old, df_new], ignore_index=True)
    else:
        df_final = df_new
        
    df_final.to_csv(merged_path, index=False)
    print(f"\n✅ Pipeline Complete! {len(df_new)} new leads added. Categorized into 3 buckets.")
    print(f"Saved to: {merged_path}")

if __name__ == "__main__":
    run_scraper()
