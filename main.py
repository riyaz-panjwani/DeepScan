import requests
import base64
import uuid
import random
import time
from pathlib import Path
from core.scraper import Harvester
from core.judicator import Judicator
from config import TARGET_NAME, TARGET_INSTA, ANCHOR_DIR, RESULTS_DIR, CONFIDENCE_THRESHOLD

def run_ghost_scan():
    """
    Main orchestrator for the DeepScan engine.
    Pivots from broad search to social graph relationships for non-famous targets.
    """
    print(f"--- DeepScan Orchestrator ---")
    
    # 1. Initialize our specialized tools
    # Judicator handles multi-anchor matching (robust to lighting/angles)
    harvester = Harvester(TARGET_NAME)
    judicator = Judicator(anchor_folder=ANCHOR_DIR, threshold=CONFIDENCE_THRESHOLD)
    
    # 2. Extract the Social Graph (Mutual Friends)
    # This is where non-famous targets are actually found
    print(f"[*] Analyzing social circle for @{TARGET_INSTA}...")
    friends = harvester.get_all_friends(TARGET_INSTA)
    
    # Logic: Focusing on friends only to find un-tagged candid shots
    print(f"[*] Found {len(friends)} friends in the network.")
    print(f"[*] Initiating DeepScan for: {TARGET_NAME}")

    # 3. Recursive Harvest: Loop through friends and check their images
    all_leads = []
    for friend_handle in friends:
        print(f"[*] Scanning friend profile: @{friend_handle}")
        try:
            # Harvest images from this friend's profile (including tagged/posts)
            leads = harvester.get_images(insta_handle=friend_handle)
            
            for i, url in enumerate(leads):
                temp_file = RESULTS_DIR / f"temp_{uuid.uuid4().hex[:8]}.jpg"
                downloaded = False
                
                # Handle both Base64 thumbnails and standard URLs
                if url.startswith("data:image"):
                    header, encoded = url.split(",", 1)
                    data = base64.b64decode(encoded)
                    with open(temp_file, "wb") as f:
                        f.write(data)
                    downloaded = True 
                else:
                    response = requests.get(url, stream=True, timeout=10)
                    if response.status_code == 200:
                        with open(temp_file, "wb") as f:
                            for chunk in response.iter_content(chunk_size=8192):
                                f.write(chunk)
                        downloaded = True

                # 4. The Brain: 128-d Embedding Verification
                if downloaded:
                    report = judicator.evaluate(temp_file)
                    
                    if report["verified"]:
                        # Save matches with confidence in the filename for sorting
                        final_name = RESULTS_DIR / f"MATCH_{report['confidence']}_{uuid.uuid4().hex[:4]}.jpg"
                        temp_file.rename(final_name)
                        print(f"   [!] CONFIRMED: {final_name.name} (Dist: {report['distance']})")
                    else:
                        temp_file.unlink()
            
            # Rate Limiting: Look human to avoid temporary bans
            time.sleep(random.uniform(3, 7))
            
        except Exception as e:
            print(f"   [!] Error scanning @{friend_handle}: {e}")
            continue

    print(f"\n[*] Scan complete. Check: {RESULTS_DIR}")

if __name__ == "__main__":
    run_ghost_scan()