import os
import requests
from dotenv import load_dotenv
import json

# Load environment variables
load_dotenv()

def search_store_details(store_name, location):
    """Search for store details using Google Custom Search API"""
    api_key = os.getenv('SEARCH_ENGINE_API_KEY')
    search_engine_id = os.getenv('SEARCH_ENGINE_ID')
    
    if not api_key or not search_engine_id:
        print("Error: Missing API key or search engine ID in .env file")
        return None

    # Try different search queries
    search_attempts = [
        f'"{store_name}" "{location}"',  # Basic search
        f'{store_name} {location} contact',  # Contact info focused
        f'{store_name} {location.split(",")[0]}',  # Just city
        store_name  # Just store name
    ]
    
    for attempt, query in enumerate(search_attempts, 1):
        print(f"\nAttempt {attempt}: Searching for: {query}")
        
        try:
            # Make the API request
            url = "https://www.googleapis.com/customsearch/v1"
            params = {
                'q': query,
                'key': api_key,
                'cx': search_engine_id,
                'num': 3,
                'cr': 'countryIN'  # Country code for India
            }
            
            print("Making API request...")
            response = requests.get(url, params=params, timeout=10)
            print(f"Status Code: {response.status_code}")
            
            data = response.json()
            
            # Print full response for debugging
            print("\nAPI Response:")
            print(json.dumps(data, indent=2)[:1000] + "...")  # Print first 1000 chars
            
            if 'items' in data and data['items']:
                print(f"\nFound {len(data['items'])} results")
                return data
                
            print("No results, trying next search query...")
            
        except Exception as e:
            print(f"\nError during search attempt {attempt}: {str(e)}")
            if hasattr(e, 'response') and e.response:
                print(f"Response: {e.response.text[:500]}")
            continue
    
    print("\nAll search attempts failed to find results")
    return None

def main():
    # Store information
    stores = [
        {
            "Name": "Y.N.Trimal Cloth Store",
            "Address": "Chittapur, Kalaburagi, Karnataka"
        }
    ]
    
    for store in stores:
        print(f"\n{'='*80}")
        print(f"Searching for: {store['Name']} in {store['Address']}")
        print("="*80)
        
        # Get search results
        results = search_store_details(store['Name'], store['Address'])
        
        if not results or 'items' not in results:
            print("\nNo results found. The store might not have an online presence.")
            print("Suggestions:")
            print("1. Try searching with just the store name")
            print("2. Check if the store is listed on local business directories")
            print("3. Verify the store's exact name and location")
            continue
        
        # Display the results
        print("\nSearch Results:")
        print("-" * 80)
        
        for i, item in enumerate(results.get('items', [])[:3], 1):
            print(f"\nResult {i}:")
            print(f"Title: {item.get('title')}")
            print(f"Link: {item.get('link')}")
            print(f"Snippet: {item.get('snippet', 'No description available')}")
            print("-" * 80)

if __name__ == "__main__":
    main()