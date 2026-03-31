#!/usr/bin/env python3
"""
QuicknLabs Lead Pipeline — Full Automation
Powered by Apify (scraping) + Ollama (free local LLM for email generation)

DAILY WORKFLOW:
1. Scrapes LinkedIn for companies hiring Receptionists/Admins using the Apify Actor
2. Finds the CEO/Owner's contact via Apify enrichment
3. Uses local Ollama (llama3) to write a personalized cold email
4. Saves everything to enriched_outreach.csv — ready to upload to your email sender

HOW TO RUN:
  pip install apify-client requests
  ollama pull llama3       # do this once to download the model
  python pipeline.py
"""

import csv
import json
import os
import requests
from datetime import datetime
from pathlib import Path

from apify_client import ApifyClient

# ── Load .env ──────────────────────────────────────────────────────────────────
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
APIFY_KEY   = env.get("APIFY_API_KEY", "")
OLLAMA_URL  = env.get("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = env.get("OLLAMA_MODEL", "llama3")

client = ApifyClient(APIFY_KEY)

# ── STEP 1: Scrape LinkedIn job postings for "Receptionist" / "Admin" ──────────
def scrape_linkedin_jobs(keywords="receptionist OR administrative assistant", location="United States", max_results=25):
    print(f"\n[1/3] Scraping LinkedIn for '{keywords}' job postings...")
    run_input = {
        "urls": [f"https://www.linkedin.com/jobs/search/?keywords={keywords.replace(' ', '%20')}&location={location.replace(' ', '%20')}"],
        "maxItems": max_results
    }
    run = client.actor("curious_coder/linkedin-jobs-scraper").call(run_input=run_input)
    items = list(client.dataset(run["defaultDatasetId"]).iterate_items())
    print(f"  Found {len(items)} job postings.")
    return items

# ── STEP 2: Enrich each company — find the CEO/Owner to contact ───────────────
def enrich_company(company_name: str, company_url: str = "") -> dict:
    """Use Apify to find the decision maker at a given company."""
    run_input = {
        "companyName": company_name,
        "companyUrl": company_url,
        "limit": 1,
    }
    try:
        run = client.actor("dev_fusion/Linkedin-Company-Scraper").call(run_input=run_input)
        items = list(client.dataset(run["defaultDatasetId"]).iterate_items())
        if items:
            return items[0]
    except Exception as e:
        print(f"  [warn] Could not enrich {company_name}: {e}")
    return {}

# ── STEP 3: Write personalized cold email using Ollama (100% free/local) ──────
def write_email_with_ollama(first_name: str, company: str, role: str) -> str:
    """Calls the local Ollama server to generate a personalized email."""
    prompt = f"""You are writing a short, punchy cold email on behalf of Joshua at QuicknLabs.

Context:
- Company "{company}" was actively hiring for a "{role}".
- Joshua built an AI assistant that can replace that hire for $497/mo.
- The offer: 14-day completely free trial. No risk. Cancel anytime.

Rules:
- Keep it under 5 sentences total.
- Sound like a real human, not a robot.
- Lead with a hook about their specific job posting.
- End with ONE clear call to action (reply to this email).
- Do NOT use buzzwords like "leverage", "synergy", "innovative".
- Use their first name: {first_name}

Write ONLY the email body. No subject line. No sign-off."""

    try:
        resp = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
            timeout=60,
        )
        resp.raise_for_status()
        return resp.json().get("response", "").strip()
    except Exception as e:
        print(f"  [warn] Ollama error: {e}. Is Ollama running? (run: ollama serve)")
        return "[OLLAMA OFFLINE — start with: ollama serve]"

# ── MAIN PIPELINE ──────────────────────────────────────────────────────────────
def run_pipeline():
    output_path = Path(__file__).parent / "enriched_outreach.csv"
    
    # Get jobs from LinkedIn
    jobs = scrape_linkedin_jobs()
    if not jobs:
        print("No jobs found. Try adjusting your keywords.")
        return

    print(f"\n[2/3] Enriching companies and generating emails...")
    rows = []

    for job in jobs:
        company = job.get("companyName", "Unknown Company")
        role    = job.get("title", "Receptionist")
        url     = job.get("companyUrl", "")

        print(f"  → {company} ({role})")

        # Find decision maker
        enriched   = enrich_company(company, url)
        first_name = enriched.get("firstName", "there")
        last_name  = enriched.get("lastName", "")
        email      = enriched.get("email", "")
        linkedin   = enriched.get("linkedinUrl", "")

        # Write personalized email
        email_body = write_email_with_ollama(first_name, company, role)

        rows.append({
            "Company":    company,
            "Role":       role,
            "First Name": first_name,
            "Last Name":  last_name,
            "Email":      email or "NOT FOUND — verify manually",
            "LinkedIn":   linkedin,
            "Email Body": email_body,
            "Generated":  datetime.now().strftime("%Y-%m-%d %H:%M"),
        })

    # Save CSV
    print(f"\n[3/3] Saving {len(rows)} enriched leads to {output_path}...")
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n✅ Done! Open enriched_outreach.csv and upload to Instantly.ai or Listmonk to launch.")

if __name__ == "__main__":
    run_pipeline()
