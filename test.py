# ==============================================================================
# Script Name: Arbetsförmedlingen Activity Automator
# Owner/Author: Ramesh / Winniio AB
# Description: Automates monthly job search reporting to the Swedish Employment Agency.
# ==============================================================================

import csv
import time
from playwright.sync_api import sync_playwright

def human_sleep(min_sec=1.0, max_sec=2.0):
    time.sleep(min_sec)

def clamp_to_feb_2026(date_str):
    if not date_str or date_str < "2026-02-01":
        return "2026-02-01"
    if date_str > "2026-02-28":
        return "2026-02-28"
    return date_str

def automate_activity_report():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=50)
        context = browser.new_context()
        page = context.new_page()

        print("Opening Arbetsförmedlingen...")
        page.goto("https://arbetsformedlingen.se/for-arbetssokande/mina-sidor/aktivitetsrapportera/lagg-till-aktivitet")

        print("\n" + "="*50)
        print("⏸️  ACTION REQUIRED ⏸️")
        print("Log in with BankID, get to the empty form, and press ENTER here.")
        print("="*50)
        input("Press ENTER when ready...")

        print("\nVerifying form is fully loaded... (Waiting up to 60s if BankID is still processing)")
        try:
            page.locator("#soktjobb-soktTjanst-search").wait_for(state="visible", timeout=60000)
            print("Form found! Starting automation...")
        except Exception:
            print("❌ Timeout: Could not find the form.")
            browser.close()
            return

        extent_map = {
            "Heltid": "HELTID", "Deltid": "DELTID", "Timmar vid behov": "NAGRA_TIMMAR", "Full time": "HELTID"
        }
        location_map = {
            "Sverige": "SVERIGE", "Obestämd ort": "Obestämd ort", "Utomlands": "Utomlands", "Sweden": "SVERIGE"
        }

        with open('jobs.csv', mode='r', encoding='utf-8-sig') as file:
            reader = csv.DictReader(file)
            
            for row in reader:
                job_role = row['Profession'].strip()
                employer = row['Employer'].strip()
                test_date = clamp_to_feb_2026(row['Date Applied'].strip())
                city = row['Postal City'].strip() if row['Postal City'].strip() else "Göteborg"

                print(f"\nProcessing: {job_role} at {employer}...")
                
                try:
                    # STEP 9: Smart Duplicate Check
                    duplicate_found = False
                    saved_items = page.locator(".fb-row.semi-bold").all_inner_texts()
                    for item in saved_items:
                        if job_role.lower() in item.lower() and employer.lower() in item.lower():
                            duplicate_found = True
                            break

                    if duplicate_found:
                        print(f"⏩ SKIP: '{job_role}' at '{employer}' is already in your saved list.")
                        continue

                    # STEP 1: Yrkesroll
                    print(f"[Step 1] Entering role: {job_role}")
                    page.locator("#soktjobb-soktTjanst-search").click()
                    page.locator("#soktjobb-soktTjanst-search").press_sequentially(job_role, delay=50)
                    human_sleep(1.5) 
                    
                    not_found_btn = page.locator('button:has-text("Hittar inte yrkesrollen")')
                    
                    if not_found_btn.is_visible():
                        print("  -> Role not in DB. Clicking 'Hittar inte...'")
                        not_found_btn.click()
                        human_sleep(1)
                        custom_role_input = page.locator("digi-form-input").filter(has_text="Skriv yrkesrollen").locator("input")
                        custom_role_input.click()
                        # CRITICAL BUG FIX: Clear the auto-filled text before typing!
                        custom_role_input.clear()
                        custom_role_input.press_sequentially(job_role, delay=50)
                    else:
                        print("  -> Role found in DB. Selecting from dropdown.")
                        page.keyboard.press("ArrowDown")
                        human_sleep(0.5)
                        page.keyboard.press("Enter")

                    # STEP 2: Arbetsgivaren
                    print(f"[Step 2] Entering employer: {employer}")
                    page.locator("#soktjobb-arbetsgivare").click()
                    page.locator("#soktjobb-arbetsgivare").press_sequentially(employer, delay=50)
                    human_sleep(1)

                    # STEP 3: Välj omfattning
                    extent_val = extent_map.get(row['Extent'], "HELTID")
                    page.locator(f'input[name="soktjobb-omfattning"][value="{extent_val}"]').evaluate("node => node.click()")
                    
                    # STEP 4: Var finns jobbet?
                    loc_val = location_map.get(row['Location Category'], "SVERIGE")
                    page.locator(f'input[name="soktjobb"][value="{loc_val}"]').evaluate("node => node.click()")
                    human_sleep(1)
                    
                    if loc_val == "SVERIGE" and city:
                        city_input = page.get_by_placeholder("Sök ort", exact=False)
                        if city_input.count() == 0:
                            city_input = page.get_by_label("Sök och välj ort", exact=False)
                        
                        city_input.first.click()
                        city_input.first.press_sequentially(city, delay=50)
                        human_sleep(1.5) 
                        page.keyboard.press("ArrowDown")
                        human_sleep(0.5)
                        page.keyboard.press("Enter")

                    # STEP 5: Svarade du på en annons?
                    ad_val = "soktjobb" if row['Ad'].lower() in ['ja', 'yes'] else "intresseanmalan"
                    page.locator(f'input[name="typ"][value="{ad_val}"]').evaluate("node => node.click()")

                    # STEP 6: Datum
                    print(f"[Step 6] Entering Date: {test_date}")
                    page.locator("#soktjobb-aktivitetsdatum").click()
                    page.locator("#soktjobb-aktivitetsdatum").fill(test_date)
                    human_sleep(1)

                    # STEP 7: Spara
                    print("[Step 7] Clicking Spara")
                    page.locator('button:has-text("Spara")').click()

                    # STEP 8: Confirm Addition (BUG FIXED - No longer relies on reading the exact number)
                    print(f"[Step 8] Waiting for save to process...")
                    page.locator(".sparade-antal").wait_for(state="visible", timeout=10000)
                    print(f"✅ SUCCESS: {job_role} logged!")
                    
                    human_sleep(3) 

                    if "lagg-till-aktivitet" not in page.url:
                        page.goto("https://arbetsformedlingen.se/for-arbetssokande/mina-sidor/aktivitetsrapportera/lagg-till-aktivitet")
                        human_sleep(2)

                except Exception as e:
                    print(f"❌ Error processing {job_role}: {e}")
                    try:
                        page.goto("https://arbetsformedlingen.se/for-arbetssokande/mina-sidor/aktivitetsrapportera/lagg-till-aktivitet")
                        page.locator("#soktjobb-soktTjanst-search").wait_for(state="visible", timeout=10000)
                    except:
                        pass
                    human_sleep(2)
                    continue

        print("\n🎉 ALL JOBS FROM CSV PROCESSED!")
        human_sleep(3)
        browser.close()

if __name__ == "__main__":
    automate_activity_report()