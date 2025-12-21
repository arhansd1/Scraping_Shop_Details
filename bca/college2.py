import os
import json
import time
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Get API keys from environment
SEARCH_ENGINE_API_KEY = os.getenv('SEARCH_ENGINE_API_KEY')
SEARCH_ENGINE_ID = os.getenv('SEARCH_ENGINE_ID')
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')

# Positions to search for
POSITIONS = [
    "Training Placement Officer",
    "Director / Principal",
    "Vice Chancellor"
]

def google_search(query, api_key, search_engine_id, num_results=3):
    """
    Perform a Google Custom Search and return top results
    """
    url = "https://www.googleapis.com/customsearch/v1"
    params = {
        'key': api_key,
        'cx': search_engine_id,
        'q': query,
        'num': num_results
    }
    
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        results = response.json()
        
        search_results = []
        if 'items' in results:
            for item in results['items']:
                search_results.append({
                    'title': item.get('title', ''),
                    'snippet': item.get('snippet', ''),
                    'link': item.get('link', '')
                })
        
        return search_results
    except Exception as e:
        print(f"Error in Google Search: {e}")
        return []

def extract_name_with_gemini(search_results, position, college_name):
    """
    Use Gemini API to extract the person's name from search results
    """
    if not search_results:
        return None
    
    # Prepare the prompt for Gemini
    results_text = "\n\n".join([
        f"Result {i+1}:\nTitle: {r['title']}\nSnippet: {r['snippet']}"
        for i, r in enumerate(search_results)
    ])
    
    prompt = f"""Based on the following search results for "{college_name} - {position}", extract ONLY the person's full name who currently holds the position of {position}.

Search Results:
{results_text}

Instructions:
- In case of postion - DIRECTOR / PRINCIPAL , focus if u can get director , if not then search principal.
- Return ONLY the person's full name (e.g., "Dr. John Smith" or "Prof. Jane Doe") . DO NOT generate fake names on your own
- If you cannot find a clear name, return "Not Found"
- Do not include any additional text, explanations, or formatting
- If multiple names are found, return the most recent or prominent one

Name:"""

    return call_gemini_api(prompt, max_tokens=100)

def extract_contact_info_with_gemini(search_results, person_name, info_type):
    """
    Use Gemini API to extract contact information (phone, email, or LinkedIn) from search results
    """
    if not search_results:
        return None
    
    # Prepare the prompt for Gemini
    results_text = "\n\n".join([
        f"Result {i+1}:\nTitle: {r['title']}\nSnippet: {r['snippet']}\nLink: {r['link']}"
        for i, r in enumerate(search_results)
    ])
    
    if info_type == "phone_email":
        prompt = f"""Based on the following search results for "{person_name}", extract the phone number and email address.

Search Results:
{results_text}

Instructions:
- Return ONLY in this exact format: "Phone: [number] | Email: [email]"
- If phone not found, use "Phone: Not Found"
- If email not found, use "Email: Not Found"
- Do not include any additional text or explanations
- Look for official/institutional contact information

Contact Info:"""
    
    elif info_type == "linkedin":
        prompt = f"""Based on the following search results for "{person_name}", extract the LinkedIn profile URL.

Search Results:
{results_text}

Instructions:
- Return ONLY the LinkedIn URL (e.g., "https://www.linkedin.com/in/username")
- If you cannot find a LinkedIn URL, return "Not Found"
- Do not include any additional text or explanations
- Prefer LinkedIn URLs from the links provided

LinkedIn URL:"""
    
    return call_gemini_api(prompt, max_tokens=150)

def call_gemini_api(prompt, max_tokens=100):
    """
    Make a call to Gemini API with the given prompt
    """
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-lite:generateContent"
    
    headers = {
        'Content-Type': 'application/json'
    }
    
    params = {
        'key': GEMINI_API_KEY
    }
    
    body = {
        "contents": [{
            "parts": [{
                "text": prompt
            }]
        }],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": max_tokens
        }
    }
    
    try:
        response = requests.post(url, headers=headers, params=params, json=body)
        response.raise_for_status()
        result = response.json()
        
        if 'candidates' in result and len(result['candidates']) > 0:
            text = result['candidates'][0]['content']['parts'][0]['text'].strip()
            # Clean up the response
            if text and text.lower() != "not found":
                return text
        
        return None
    except Exception as e:
        print(f"Error in Gemini API: {e}")
        return None

def search_contact_details(college_name, person_name, position):
    """
    Search for contact details (phone, email, LinkedIn) for a specific person
    """
    contact_info = {
        "phone": None,
        "email": None,
        "linkedin": None
    }
    
    print(f"\n  → Searching contact details for {person_name} ({position})")
    
    # Search for phone and email
    print(f"    • Searching phone & email...")
    query_contact = f"{college_name} {person_name} {position} phone email contact"
    search_results_contact = google_search(query_contact, SEARCH_ENGINE_API_KEY, SEARCH_ENGINE_ID, num_results=5)
    
    if search_results_contact:
        contact_data = extract_contact_info_with_gemini(search_results_contact, person_name, "phone_email")
        if contact_data:
            # Parse the response
            parts = contact_data.split("|")
            for part in parts:
                part = part.strip()
                if part.startswith("Phone:"):
                    phone = part.replace("Phone:", "").strip()
                    if phone and phone.lower() != "not found":
                        contact_info["phone"] = phone
                        print(f"      ✓ Phone: {phone}")
                elif part.startswith("Email:"):
                    email = part.replace("Email:", "").strip()
                    if email and email.lower() != "not found":
                        contact_info["email"] = email
                        print(f"      ✓ Email: {email}")
    
    if not contact_info["phone"]:
        print(f"      ✗ Phone not found")
    if not contact_info["email"]:
        print(f"      ✗ Email not found")
    
    time.sleep(1)  # Rate limiting
    
    # Search for LinkedIn
    print(f"    • Searching LinkedIn...")
    query_linkedin = f"{person_name} {college_name} LinkedIn"
    search_results_linkedin = google_search(query_linkedin, SEARCH_ENGINE_API_KEY, SEARCH_ENGINE_ID, num_results=5)
    
    if search_results_linkedin:
        linkedin_url = extract_contact_info_with_gemini(search_results_linkedin, person_name, "linkedin")
        if linkedin_url:
            contact_info["linkedin"] = linkedin_url
            print(f"      ✓ LinkedIn: {linkedin_url}")
        else:
            print(f"      ✗ LinkedIn not found")
    else:
        print(f"      ✗ LinkedIn not found")
    
    time.sleep(1)  # Rate limiting
    
    return contact_info

def process_college(college_name , rank):
    """
    Process a single college: search for each position and extract names
    """
    college_data = {
        "rank": rank ,
        "college_name": college_name,
        "Director / Principal": None,
        "Vice Chancellor": None,
        "Training Placement Officer": None
    }
    
    print(f"\n{'='*60}")
    print(f"Processing: {college_name}")
    print(f"{'='*60}")
    
    # First loop: Extract names for each position
    for position in POSITIONS:
        print(f"\nSearching for: {position}")
        
        # Construct search query
        query = f"{college_name} {position}"
        
        # Perform Google search
        search_results = google_search(query, SEARCH_ENGINE_API_KEY, SEARCH_ENGINE_ID, num_results=3)
        
        if search_results:
            print(f"  Found {len(search_results)} search results")
            
            # Extract name using Gemini
            extracted_name = extract_name_with_gemini(search_results, position, college_name)
            
            if extracted_name:
                college_data[position] = {
                    "name": extracted_name,
                    "phone": None,
                    "email": None,
                    "linkedin": None
                }
                print(f"  ✓ Extracted: {extracted_name}")
            else:
                print(f"  ✗ Could not extract name")
        else:
            print(f"  ✗ No search results found")
        
        # Rate limiting - wait between requests
        time.sleep(1)
    
    # Second loop: Get contact details for each found person
    print(f"\n{'─'*60}")
    print(f"Fetching contact details for {college_name}")
    print(f"{'─'*60}")
    
    for position in POSITIONS:
        if college_data[position] and isinstance(college_data[position], dict):
            person_name = college_data[position]["name"]
            
            # Search for contact details
            contact_info = search_contact_details(college_name, person_name, position)
            
            # Update the college data with contact info
            college_data[position]["phone"] = contact_info["phone"]
            college_data[position]["email"] = contact_info["email"]
            college_data[position]["linkedin"] = contact_info["linkedin"]
            
            time.sleep(1)  # Rate limiting between people
    
    return college_data

def main():
    """
    Main function to process all colleges
    """
    # Check if API keys are set
    if not SEARCH_ENGINE_API_KEY or not SEARCH_ENGINE_ID:
        print("ERROR: Please set SEARCH_ENGINE_API_KEY and SEARCH_ENGINE_ID in .env file")
        return
    
    if not GEMINI_API_KEY:
        print("ERROR: Please set GEMINI_API_KEY in .env file")
        print("Get your Gemini API key from: https://aistudio.google.com/app/apikey")
        return
    
    # Load colleges from JSON
    try:
        with open('bca/colleges.json', 'r', encoding='utf-8') as f:
            colleges_input = json.load(f)
    except FileNotFoundError:
        print("ERROR: colleges.json file not found")
        return
    except json.JSONDecodeError:
        print("ERROR: Invalid JSON in colleges.json")
        return
    
    # Handle different JSON structures
    if isinstance(colleges_input, list):
        colleges = colleges_input
    elif isinstance(colleges_input, dict):
        # If it's a dict with college_name keys, extract values
        colleges = [v if isinstance(v, str) else v.get('college_name', str(v)) 
                   for v in colleges_input.values()]
    else:
        print("ERROR: Unexpected JSON structure in colleges.json")
        return
    
    print(f"Found {len(colleges)} colleges to process")
    
    # Output file
    output_file = 'bca/college_info_results.json'
    
    # Load existing results if file exists
    all_results = []
    if os.path.exists(output_file):
        try:
            with open(output_file, 'r', encoding='utf-8') as f:
                all_results = json.load(f)
            print(f"Loaded {len(all_results)} existing results from {output_file}")
        except:
            print(f"Could not load existing results, starting fresh")
            all_results = []
    
    # Process each college
    for i, college in enumerate(colleges, 1):
        # Handle if college is a dict or string
        college_name = college if isinstance(college, str) else college.get('college_name', str(college))
        rank = college.get('rank') if isinstance(college, dict) and 'rank' in college else i
        
        if not college_name:
            continue
        
        # Skip if already processed
        if any(r['college_name'] == college_name for r in all_results):
            print(f"\n\n[{i}/{len(colleges)}] Skipping {college_name} (already processed)")
            continue
            
        print(f"\n\n[{i}/{len(colleges)}]")
        result = process_college(college_name, rank)
        all_results.append(result)
        
        # Save after each college
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(all_results, f, indent=2, ensure_ascii=False)
            print(f"\n✓ Saved progress to {output_file} ({len(all_results)} colleges)")
        except Exception as e:
            print(f"\n✗ Error saving progress: {e}")
        
        # Longer wait between colleges to respect API limits
        if i < len(colleges):
            time.sleep(2)
    
    print(f"\n\n{'='*60}")
    print(f"Processing complete! Results saved to {output_file}")
    print(f"{'='*60}")
    
    # Print summary
    print(f"\nSummary:")
    print(f"Total colleges processed: {len(all_results)}")
    for result in all_results:
        found_count = 0
        for pos in POSITIONS:
            if result[pos] and isinstance(result[pos], dict) and result[pos].get('name'):
                found_count += 1
        print(f"  {result['college_name']}: {found_count}/3 positions found")

if __name__ == "__main__":
    main()