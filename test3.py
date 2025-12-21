import os
import requests
from dotenv import load_dotenv
import json
import time
import re

# Load environment variables
load_dotenv()

class StoreEnricher:
    def __init__(self):
        self.google_search_api_key = os.getenv('SEARCH_ENGINE_API_KEY')
        self.search_engine_id = os.getenv('SEARCH_ENGINE_ID')
        
    def enrich_store(self, store):
        """Main function to enrich store data - only searches for missing fields"""
        print("="*80)
        print(f"ENRICHING STORE: {store['Name']}")
        print(f"Location: {store.get('Location', 'N/A')}")
        print(f"Address: {store['Address']}")
        print("="*80)
        
        enriched_store = store.copy()
        sources_used = []
        
        # Check what's missing
        needs_email = not bool(store.get('Emails', '').strip())
        needs_instagram = not bool(store.get('Instagram', '').strip())
        needs_twitter = not bool(store.get('Twitter', '').strip())
        needs_rating = not bool(store.get('Rating', '').strip())
        
        print(f"\nMissing Data (Will Search For):")
        if needs_email:
            print("  ✗ Email")
        if needs_instagram:
            print("  ✗ Instagram")
        if needs_twitter:
            print("  ✗ Twitter")
        if needs_rating:
            print("  ✗ Rating")
        
        if not (needs_email or needs_instagram or needs_twitter or needs_rating):
            print("  ✓ All data fields are complete!")
            self._print_results(enriched_store, sources_used)
            return enriched_store
        
        # Search for Instagram
        if needs_instagram:
            print("\n[SEARCHING INSTAGRAM]")
            instagram = self._search_instagram(store)
            if instagram:
                enriched_store['Instagram'] = instagram
                sources_used.append("Instagram Search")
                print(f"✓ Found Instagram: {instagram}")
            else:
                print("✗ Instagram not found")
        
        # Search for Twitter
        if needs_twitter:
            print("\n[SEARCHING TWITTER]")
            twitter = self._search_twitter(store)
            if twitter:
                enriched_store['Twitter'] = twitter
                sources_used.append("Twitter Search")
                print(f"✓ Found Twitter: {twitter}")
            else:
                print("✗ Twitter not found")
        
        # Search for Email
        if needs_email:
            print("\n[SEARCHING EMAIL]")
            email = self._search_email(store)
            if email:
                enriched_store['Emails'] = email
                sources_used.append("Email Search")
                print(f"✓ Found Email: {email}")
            else:
                print("✗ Email not found")
        
        # Search for Rating (if needed)
        if needs_rating:
            print("\n[SEARCHING RATING]")
            rating_data = self._search_rating(store)
            if rating_data:
                enriched_store['Rating'] = rating_data.get('Rating', '')
                enriched_store['RatingInfo'] = rating_data.get('RatingInfo', '')
                sources_used.append("Rating Search")
                print(f"✓ Found Rating: {rating_data.get('Rating')}")
            else:
                print("✗ Rating not found")
        
        # Print final results
        self._print_results(enriched_store, sources_used)
        
        return enriched_store
    
    def _search_instagram(self, store):
        """Search for Instagram profile"""
        if not self.google_search_api_key or not self.search_engine_id:
            print("  → API credentials not found in .env file")
            return None
        
        store_name = store['Name']
        location = store.get('Location', store['Address'].split(',')[0].strip())
        
        search_queries = [
            f'site:instagram.com "{store_name}" {location}',
            f'site:instagram.com "{store_name}"',
            f'"{store_name}" {location} instagram'
        ]
        
        for query in search_queries:
            print(f"  → Trying: {query}")
            result = self._perform_search(query, 'instagram.com')
            if result:
                return result
            time.sleep(0.5)
        
        return None
    
    def _search_twitter(self, store):
        """Search for Twitter profile"""
        if not self.google_search_api_key or not self.search_engine_id:
            print("  → API credentials not found in .env file")
            return None
        
        store_name = store['Name']
        location = store.get('Location', store['Address'].split(',')[0].strip())
        
        search_queries = [
            f'site:twitter.com "{store_name}" {location}',
            f'site:x.com "{store_name}" {location}',
            f'site:twitter.com "{store_name}"',
            f'"{store_name}" {location} twitter'
        ]
        
        for query in search_queries:
            print(f"  → Trying: {query}")
            result = self._perform_search(query, ['twitter.com', 'x.com'])
            if result:
                return result
            time.sleep(0.5)
        
        return None
    
    def _search_email(self, store):
        """Search for email address"""
        if not self.google_search_api_key or not self.search_engine_id:
            print("  → API credentials not found in .env file")
            return None
        
        store_name = store['Name']
        location = store.get('Location', store['Address'].split(',')[0].strip())
        
        search_queries = [
            f'"{store_name}" {location} email contact',
            f'"{store_name}" {location} gmail',
            f'"{store_name}" contact email'
        ]
        
        for query in search_queries:
            print(f"  → Trying: {query}")
            
            try:
                url = "https://www.googleapis.com/customsearch/v1"
                params = {
                    'q': query,
                    'key': self.google_search_api_key,
                    'cx': self.search_engine_id,
                    'num': 5,
                    'cr': 'countryIN'
                }
                
                response = requests.get(url, params=params, timeout=10)
                data = response.json()
                
                if 'items' in data and data['items']:
                    for item in data['items']:
                        # Extract emails from snippet and title
                        text = item.get('snippet', '') + ' ' + item.get('title', '')
                        emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text)
                        
                        if emails:
                            # Filter out generic/spam emails
                            valid_emails = [e for e in emails if not any(x in e.lower() for x in ['example', 'test', 'noreply', 'support@google'])]
                            if valid_emails:
                                print(f"  → Found email: {valid_emails[0]}")
                                return valid_emails[0]
                
                time.sleep(0.5)
                
            except Exception as e:
                print(f"  → Error: {str(e)}")
                continue
        
        return None
    
    def _search_rating(self, store):
        """Search for store rating"""
        if not self.google_search_api_key or not self.search_engine_id:
            return None
        
        store_name = store['Name']
        location = store.get('Location', store['Address'].split(',')[0].strip())
        
        search_queries = [
            f'"{store_name}" {location} rating reviews',
            f'"{store_name}" {location} google reviews'
        ]
        
        for query in search_queries:
            print(f"  → Trying: {query}")
            
            try:
                url = "https://www.googleapis.com/customsearch/v1"
                params = {
                    'q': query,
                    'key': self.google_search_api_key,
                    'cx': self.search_engine_id,
                    'num': 3,
                    'cr': 'countryIN'
                }
                
                response = requests.get(url, params=params, timeout=10)
                data = response.json()
                
                if 'items' in data and data['items']:
                    for item in data['items']:
                        text = item.get('snippet', '') + ' ' + item.get('title', '')
                        
                        # Look for rating patterns like "4.5 stars", "4.5/5", "Rating: 4.5"
                        rating_patterns = [
                            r'(\d\.\d)\s*(?:stars?|out of 5|/5)',
                            r'Rating[:\s]+(\d\.\d)',
                            r'(\d\.\d)\s*★'
                        ]
                        
                        for pattern in rating_patterns:
                            match = re.search(pattern, text, re.IGNORECASE)
                            if match:
                                rating = match.group(1)
                                
                                # Try to find review count
                                review_match = re.search(r'(\d+)\s*(?:reviews?|ratings?)', text, re.IGNORECASE)
                                review_count = review_match.group(1) if review_match else ''
                                
                                return {
                                    'Rating': rating,
                                    'RatingInfo': f"{review_count} reviews" if review_count else ''
                                }
                
                time.sleep(0.5)
                
            except Exception as e:
                print(f"  → Error: {str(e)}")
                continue
        
        return None
    
    def _perform_search(self, query, platform_filter):
        """Perform Google Custom Search and filter results"""
        try:
            url = "https://www.googleapis.com/customsearch/v1"
            params = {
                'q': query,
                'key': self.google_search_api_key,
                'cx': self.search_engine_id,
                'num': 5
            }
            
            response = requests.get(url, params=params, timeout=10)
            data = response.json()
            
            if 'items' in data and data['items']:
                platforms = [platform_filter] if isinstance(platform_filter, str) else platform_filter
                
                for item in data['items']:
                    link = item.get('link', '')
                    
                    # Check if link contains the platform
                    if any(platform in link for platform in platforms):
                        print(f"  → Found: {link}")
                        return link
            
            return None
            
        except Exception as e:
            print(f"  → Error: {str(e)}")
            return None
    
    def _print_results(self, store, sources):
        """Print the final enriched results"""
        print("\n" + "="*80)
        print("ENRICHMENT RESULTS")
        print("="*80)
        
        print(f"\nStore Name: {store['Name']}")
        print(f"Location: {store.get('Location', 'N/A')}")
        print(f"Address: {store['Address']}")
        print(f"\nData Sources Used: {', '.join(sources) if sources else 'None (all data already present or not found)'}")
        
        print("\n" + "-"*80)
        print("FINAL DATA STATUS:")
        print("-"*80)
        
        fields = {
            'Phone': store.get('Phone', ''),
            'Website': store.get('Website', ''),
            'Emails': store.get('Emails', ''),
            'Rating': store.get('Rating', ''),
            'RatingInfo': store.get('RatingInfo', ''),
            'Facebook': store.get('Facebook', ''),
            'Instagram': store.get('Instagram', ''),
            'Twitter': store.get('Twitter', '')
        }
        
        for field, value in fields.items():
            status = '✓' if value else '✗'
            display_value = value if value else 'Not found'
            print(f"{status} {field:15}: {display_value}")
        
        print("-"*80)
        
        # Calculate completion percentage
        total_fields = len(fields)
        filled_fields = sum(1 for v in fields.values() if v)
        completion = (filled_fields / total_fields) * 100
        print(f"\nData Completion: {completion:.1f}% ({filled_fields}/{total_fields} fields)")
        print("="*80)


def main():
    # Your store data
    store = {
        "ID": "ypid:YN4070x1719964303280416797",
        "Name": "R C Fashions",
        "Location": "Uppal",
        "Address": "D NO 2 20 6/303, Adarsh Nagar, Uppal K V Rangareddy, Hyderabad, Telangana 500039",
        "FeaturedImage": "https://www.bing.com/th?id=OLC.MUoRHwlv9NZ0uQ480x360&pid=Local",
        "BingMapsURL": "https://www.bing.com/maps?cp=17.410228729248047%7E78.56428527832031&lvl=17.0&q=R%20C%20Fashions%20%2C%20D%20NO%202%2020%206%2F303%2C%20Adarsh%20Nagar%2C%20Uppal%20K%20V%20Rangareddy%2C%20Hyderabad%2C%20Telangana%20500039",
        "Latitude": 17.410228729248,
        "Longitude": 78.5642852783203,
        "Rating": "",
        "RatingInfo": "",
        "Category": "Retail",
        "OpenHours": "Open · Closes 22:00",
        "Website": "https://www.facebook.com/rcfashionsboutique/",
        "Phone": "098660 55444",
        "Emails": "",
        "SocialMedias": "{\"facebook\":\"https://www.facebook.com/srinivas.jakke.1/posts/4694814010558877\"}",
        "Facebook": "https://www.facebook.com/srinivas.jakke.1/posts/4694814010558877",
        "Instagram": "",
        "Twitter": ""
    }
    
    # Create enricher and process store
    enricher = StoreEnricher()
    enriched_store = enricher.enrich_store(store)
    
    # Save results to JSON file
    output_file = "enriched_store_data.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(enriched_store, f, indent=2, ensure_ascii=False)
    
    print(f"\n✓ Results saved to: {output_file}")
    
    return enriched_store


if __name__ == "__main__":
    main()