# scraper_top5_functions.py
import json
import requests
import urllib.parse
from bs4 import BeautifulSoup
from difflib import SequenceMatcher

def fetch_top5(company_name, location):
    """Fetch top 5 JustDial results for a given company and location."""
    base_url = "https://www.justdial.com/Hyderabad/search"
    query = f"{company_name}-in-{location}"
    params = {
        "q": query,
        "stype": "company_list",
        "term": company_name
    }
    url = f"{base_url}?{urllib.parse.urlencode(params)}"
    print(f"Fetching URL: {url}")

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/120.0.0.0 Safari/537.36"
    }
    response = requests.get(url, headers=headers)

    top_5 = []

    if response.status_code == 200:
        soup = BeautifulSoup(response.text, "html.parser")
        result_boxes = soup.find_all("div", class_="jsx-5dc0aa11bf0ffdf3 resultbox_info")

        for box in result_boxes[:5]:
            name_tag = box.find("h3", class_="resultbox_title_anchor")
            name = name_tag.text.strip() if name_tag else None

            address_tag = box.find("div", class_="locatcity")
            address = address_tag.text.strip() if address_tag else None

            url_tag = box.find("a", class_="resultbox_title_anchorbox")
            business_url = f"https://www.justdial.com{url_tag['href'].strip()}" if url_tag else None

            top_5.append({
                "name": name,
                "address": address,
                "business_url": business_url
            })

    else:
        print(f"Failed to fetch page, status code: {response.status_code}")

    return top_5


def format_opening_hours(opening_hours):
    formatted = {}

    for item in opening_hours:
        # Extract day name from schema URL
        day = item.get("dayOfWeek", "").split("/")[-1].strip()
        day = day.capitalize()

        opens = item.get("opens", [])
        closes = item.get("closes", [])

        open_time = opens[0].strip().upper() if opens else ""
        close_time = closes[0].strip().upper() if closes else ""

        if day and open_time and close_time:
            formatted[day] = f"{open_time} – {close_time}"

    return formatted



def match_address(target_address, top_5):
    """Find the closest matching address in top_5 for target_address."""
    def similarity(a, b):
        return SequenceMatcher(None, a, b).ratio()

    best_match = None
    highest_score = 0

    for entry in top_5:
        score = similarity(target_address, entry["address"] or "")
        if score > highest_score:
            highest_score = score
            best_match = entry

    return best_match

def extract_photo_urls(soup):
    """Extract all photo URLs from the carousel and other sources."""
    photo_urls = []
    seen_urls = set()  # To avoid duplicates
    
    # Method 1: Find all img tags with class jddtl_slide_image (primary method)
    slide_images = soup.find_all("img", class_="jddtl_slide_image")
    
    for img_tag in slide_images:
        # Get the src attribute
        src = img_tag.get("src", "")
        
        # Check srcset for the highest quality image
        srcset = img_tag.get("srcset", "")
        
        photo_url = None
        
        if srcset:
            # Split srcset and get the highest quality URL (usually the last one)
            srcset_urls = srcset.split(", ")
            if srcset_urls:
                # Get the last URL (highest quality, typically 3840w)
                highest_quality = srcset_urls[-1].split(" ")[0]
                photo_url = highest_quality
        elif src and not src.startswith("data:image"):
            # Use src if it's not a placeholder data URL
            photo_url = src
        
        # Add to list if it's a valid URL and not a duplicate
        if photo_url and photo_url not in seen_urls:
            photo_urls.append(photo_url)
            seen_urls.add(photo_url)
    
    # Method 2: Alternative - Find all images in carousel_item divs
    if not photo_urls:
        carousel_items = soup.find_all("div", class_="carousel_item")
        
        for item in carousel_items:
            img_tag = item.find("img")
            
            if img_tag:
                src = img_tag.get("src", "")
                srcset = img_tag.get("srcset", "")
                
                photo_url = None
                
                if srcset:
                    srcset_urls = srcset.split(", ")
                    if srcset_urls:
                        highest_quality = srcset_urls[-1].split(" ")[0]
                        photo_url = highest_quality
                elif src and not src.startswith("data:image"):
                    photo_url = src
                
                if photo_url and photo_url not in seen_urls:
                    photo_urls.append(photo_url)
                    seen_urls.add(photo_url)
    
    # Method 3: Find all img tags with JustDial content URLs
    if not photo_urls:
        all_images = soup.find_all("img")
        
        for img in all_images:
            src = img.get("src", "")
            srcset = img.get("srcset", "")
            
            # Check if it's a JustDial content image
            if "content.jdmagicbox.com" in src or "content.jdmagicbox.com" in srcset:
                photo_url = None
                
                if srcset:
                    srcset_urls = srcset.split(", ")
                    if srcset_urls:
                        highest_quality = srcset_urls[-1].split(" ")[0]
                        photo_url = highest_quality
                elif src and not src.startswith("data:image"):
                    photo_url = src
                
                if photo_url and photo_url not in seen_urls:
                    photo_urls.append(photo_url)
                    seen_urls.add(photo_url)
    
    return photo_urls

def fetch_description(business_url):
    """Fetch business information from the detail page."""
    print(f"Fetching details from: {business_url}")
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/120.0.0.0 Safari/537.36"
    }
    
    response = requests.get(business_url, headers=headers)
    
    if response.status_code == 200:
        soup = BeautifulSoup(response.text, "html.parser")
        
        # Extract data from JSON-LD structured data in meta tags
        business_info = {}
        
        # Find the meta description
        meta_desc = soup.find("meta", {"name": "description"})
        if meta_desc:
            business_info["Description"] = meta_desc.get("content", "")
        
        # Find JSON-LD script tags (contains structured business data)
        json_ld_scripts = soup.find_all("script", {"type": "application/ld+json"})
        
        for script in json_ld_scripts:
            try:
                data = json.loads(script.string)
                if isinstance(data, dict) and data.get("@type") == "LocalBusiness":
                    business_info["companyName"] = data.get("name", "")
                    
                    # Get address
                    address = data.get("address", {})
                    if address:
                        business_info["address"] = address.get("streetAddress", "")
                        business_info["location"] = address.get("addressLocality", "")
                        business_info["pin code"] = address.get("postalCode", "")
                        business_info["Region"] = address.get("addressRegion", "")
                    
                    # Get rating
                    rating = data.get("aggregateRating", {})
                    if rating:
                        business_info["Rating"] = rating.get("ratingValue", "")
                        business_info["Rating_count"] = rating.get("ratingCount", "")
                    
                    # Get payment methods
                    business_info["payment_methods"] = data.get("paymentAccepted", [])
                    
                    # Get opening hours
                    raw_hours = data.get("openingHoursSpecification", [])
                    business_info["Opening_hours"] = format_opening_hours(raw_hours)
                    
                    break
            except json.JSONDecodeError:
                continue
        
        # Extract photo URLs
        business_info["photos"] = extract_photo_urls(soup)
        
        return business_info
    else:
        print(f"Failed to fetch business page, status code: {response.status_code}")
        return None

# Example usage
if __name__ == "__main__":
    # Read data from scrape.json
    with open("scrape/scrape.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    company_name = data[0]["companyName"]
    location = data[0]["location"]
    target_address = data[0]["location"]  # Or any specific address to match

    top_5 = fetch_top5(company_name, location)
    print("Top 5 results:")
    print(json.dumps(top_5, ensure_ascii=False, indent=4))

    matched = match_address(target_address, top_5)
    print("\nBest matched entry:")
    print(json.dumps(matched, ensure_ascii=False, indent=4))
    
    # Fetch and print business details
    if matched and matched["business_url"]:
        business_info = fetch_description(matched["business_url"])
        if business_info:
            print("\nBusiness Information:")
            print(json.dumps(business_info, ensure_ascii=False, indent=4))
            
            print(f"\nTotal photos found: {len(business_info.get('photos', []))}")