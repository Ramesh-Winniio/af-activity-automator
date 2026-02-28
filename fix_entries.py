# ==============================================================================
# Script Name: Arbetsförmedlingen Activity Fixer
# Owner/Author: Ramesh / Winniio AB
# Description: Automatically edits and fixes duplicated text in saved activities.
# ==============================================================================

import time
import re
from playwright.sync_api import sync_playwright

def human_sleep(min_sec=1.0, max_sec=2.0):
    time.sleep(min_sec)

def fix_duplicated_entries():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=50)
        context = browser.new_context()
        page = context.new_page()

        print("Opening Arbetsförmedlingen...")
        page.goto("https://arbetsformedlingen.se/for-arbetssokande/mina-sidor/aktivitetsrapportera/lagg-till-aktivitet")

        print("\n" + "="*50)
        print("⏸️  ACTION REQUIRED ⏸️")
        print("Log in with BankID, scroll down so you can see your 'Sparade aktiviteter', and press ENTER here.")
        print("="*50)
        input("Press ENTER when ready...")

        print("\nScanning for saved activities to fix...")
        
        # Count how many "Ändra" buttons exist on the page
        andra_buttons = page.get_by_role("button", name=re.compile(r"Ändra", re.IGNORECASE))
        total_items = andra_buttons.count()
        
        print(f"Found {total_items} items to check.")

        for i in range(total_items):
            try:
                # We must re-find the buttons every loop because saving refreshes the page HTML
                btn = page.get_by_role("button", name=re.compile(r"Ändra", re.IGNORECASE)).nth(i)
                btn.click()
                human_sleep(2)
                
                # Look for the custom text box
                custom_role_input = page.locator("digi-form-input").filter(has_text="Skriv yrkesrollen").locator("input")
                
                if custom_role_input.is_visible():
                    current_text = custom_role_input.input_value()
                    
                    # Logic to check if text is exactly doubled (e.g., "RoleRole")
                    half_length = len(current_text) // 2
                    if half_length > 0 and current_text[:half_length] == current_text[half_length:]:
                        fixed_text = current_text[:half_length]
                        print(f"  -> 🛠️ Fixing Item {i+1}: '{current_text}' -> '{fixed_text}'")
                        
                        custom_role_input.clear()
                        custom_role_input.press_sequentially(fixed_text, delay=50)
                        
                        # Save the fixed entry
                        page.locator('button:has-text("Spara")').click()
                        human_sleep(4)
                        continue
                
                # If the box wasn't visible, or the text wasn't doubled, just cancel and move on
                print(f"  -> Item {i+1} is fine. Skipping.")
                page.locator('button:has-text("Avbryt")').click()
                human_sleep(2)

            except Exception as e:
                print(f"❌ Error checking item {i+1}: {e}")
                page.goto("https://arbetsformedlingen.se/for-arbetssokande/mina-sidor/aktivitetsrapportera/lagg-till-aktivitet")
                human_sleep(3)

        print("\n🎉 ALL ENTRIES CHECKED AND FIXED!")
        human_sleep(2)
        browser.close()

if __name__ == "__main__":
    fix_duplicated_entries()