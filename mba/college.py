import requests
from bs4 import BeautifulSoup
import json
import time
import re

class MBACollegeScraper:
    def __init__(self):
        self.base_url = "https://find-mba.com"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
    
    def get_soup(self, url):
        """Fetch and parse HTML content"""
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return BeautifulSoup(response.content, 'html.parser')
        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return None
    
    def extract_college_list(self, list_url):
        """Extract college names, cities, and links from the list page"""
        soup = self.get_soup(list_url)
        if not soup:
            return []
        
        colleges = []
        school_items = soup.find_all('div', class_='school-list-item')
        
        for item in school_items:
            try:
                # Extract college name and link
                title_div = item.find('div', class_='school-list-title')
                if not title_div:
                    continue
                
                link_tag = title_div.find('a')
                if not link_tag:
                    continue
                
                college_name = link_tag.get('title', '').strip()
                college_link = link_tag.get('href', '')
                
                # Extract location
                location_span = item.find('span', class_='school-list-location')
                location = location_span.text.strip() if location_span else ""
                
                # Parse city and state
                city = ""
                state = ""
                if location:
                    parts = location.split(',')
                    if len(parts) >= 2:
                        city = parts[0].strip()
                        state = parts[1].strip()
                    elif len(parts) == 1:
                        city = parts[0].strip()
                
                colleges.append({
                    'name': college_name,
                    'city': city,
                    'state': state,
                    'link': college_link
                })
                
            except Exception as e:
                print(f"Error extracting college from list: {e}")
                continue
        
        return colleges
    
    def extract_address_info(self, soup):
        """Extract address information from college detail page"""
        address_info = {}
        
        try:
            address_container = soup.find('div', class_='address-container')
            if address_container:
                # Full college name
                name_tag = address_container.find('p', class_='school-bolder-text')
                if name_tag:
                    address_info['full_name'] = name_tag.text.strip()
                
                # Street address
                street_div = address_container.find('div', class_='street-address')
                if street_div:
                    address_parts = []
                    for p in street_div.find_all('p', class_='address-small-text'):
                        for br in p.find_all('br'):
                            br.replace_with('\n')
                        text = p.get_text(separator='\n').strip()
                        address_parts.append(text)
                    
                    address_info['street_address'] = '\n'.join(address_parts)
                    
                    # Extract city, state, zip
                    locality = street_div.find('span', class_='p-locality')
                    postal = street_div.find('span', class_='p-postal-code')
                    
                    if locality:
                        address_info['city'] = locality.text.strip()
                    if postal:
                        address_info['postal_code'] = postal.text.strip()
                
                # Website
                website_link = address_container.find('a', href=True)
                if website_link:
                    address_info['website'] = website_link.text.strip()
                    address_info['website_url'] = website_link.get('href', '')
                
        except Exception as e:
            print(f"Error extracting address: {e}")
        
        return address_info
    
    def extract_mba_stats(self, soup):
        """Extract MBA statistics from the detail page"""
        stats = {}
        
        try:
            stats_list = soup.find('ul', class_='school-details-stats')
            if stats_list:
                stat_items = stats_list.find_all('li')
                
                for item in stat_items:
                    # Extract stat title and value
                    title_span = item.find('span', class_='school-stat-title')
                    value_span = item.find('span', class_='school-stat-value')
                    
                    if title_span and value_span:
                        title = title_span.text.strip()
                        value = value_span.text.strip()
                        
                        # Clean up title
                        title = title.replace(':', '').strip()
                        
                        stats[title] = value
                    
                    # Extract placement industries
                    if 'Top Placement Industries' in item.get_text():
                        industries = []
                        placement_texts = item.find_all('p', class_='placement-text')
                        for p in placement_texts:
                            industries.append(p.text.strip())
                        stats['Top Placement Industries'] = industries
                    
                    # Extract placement functions
                    if 'Top Placement Functions' in item.get_text():
                        functions = []
                        placement_texts = item.find_all('p', class_='placement-text')
                        for p in placement_texts:
                            functions.append(p.text.strip())
                        stats['Top Placement Functions'] = functions
                    
                    # Extract rankings
                    if 'Ranked' in item.get_text():
                        rankings = []
                        badges = item.find_all('span', class_='badge')
                        values = item.find_all('span', class_='school-stat-value')
                        for badge, val in zip(badges, values):
                            rankings.append({
                                'rank': badge.text.strip(),
                                'source': val.text.strip()
                            })
                        stats['Rankings'] = rankings
                    
                    # Extract accreditation
                    if 'Accreditation' in item.get_text():
                        value_span = item.find('span', class_='school-stat-value')
                        if value_span:
                            stats['Accreditation'] = value_span.text.strip()
        
        except Exception as e:
            print(f"Error extracting stats: {e}")
        
        return stats
    
    def extract_programs(self, soup):
        """Extract all MBA programs offered"""
        programs = {
            'Full-Time': [],
            'Part-Time': [],
            'Executive MBA': [],
            'Dual Degree': [],
            'Other': []
        }
        
        try:
            program_sections = soup.find_all('h3', class_='h4')
            
            for section in program_sections:
                section_id = section.get('id', '')
                section_name = section.text.strip()
                
                # Determine program type
                program_type = 'Other'
                if 'full-time' in section_id.lower():
                    program_type = 'Full-Time'
                elif 'part-time' in section_id.lower():
                    program_type = 'Part-Time'
                elif 'executive' in section_id.lower():
                    program_type = 'Executive MBA'
                elif 'dual' in section_id.lower():
                    program_type = 'Dual Degree'
                
                # Find program items after this section
                next_div = section.find_next_sibling('div', class_='program-item-holder')
                while next_div and next_div.name == 'div':
                    program_title = next_div.find('strong', class_='program-list-title')
                    if program_title:
                        # Extract program name (remove numbering)
                        program_link = program_title.find('a')
                        if program_link:
                            program_name = program_link.text.strip()
                            # Remove leading numbers and dots
                            program_name = re.sub(r'^\d+\.\s*', '', program_name)
                            
                            # Extract program details
                            program_info = {'name': program_name}
                            
                            # Get duration
                            duration_div = next_div.find('div', class_='col-sm-9')
                            if duration_div and 'Duration' in next_div.get_text():
                                for row in next_div.find_all('div', class_='row'):
                                    if 'Duration' in row.get_text():
                                        duration_val = row.find('div', class_='col-sm-9')
                                        if duration_val:
                                            program_info['duration'] = duration_val.text.strip()
                            
                            # Get tuition
                            for row in next_div.find_all('div', class_='row'):
                                if 'Tuition' in row.get_text():
                                    tuition_val = row.find('div', class_='col-sm-9')
                                    if tuition_val:
                                        program_info['tuition'] = tuition_val.text.strip()
                            
                            programs[program_type].append(program_info)
                    
                    next_div = next_div.find_next_sibling('div', class_='program-item-holder')
        
        except Exception as e:
            print(f"Error extracting programs: {e}")
        
        # Remove empty program types
        programs = {k: v for k, v in programs.items() if v}
        
        return programs
    
    def scrape_college_details(self, college_link):
        """Scrape detailed information for a single college"""
        full_url = college_link if college_link.startswith('http') else self.base_url + college_link
        
        soup = self.get_soup(full_url)
        if not soup:
            return None
        
        details = {
            'address_info': self.extract_address_info(soup),
            'mba_stats': self.extract_mba_stats(soup),
            'programs': self.extract_programs(soup),
            'source_url': full_url
        }
        
        return details
    
    def scrape_all_colleges(self, list_url):
        """Main method to scrape all colleges from the list"""
        print(f"Fetching college list from: {list_url}")
        colleges = self.extract_college_list(list_url)
        print(f"Found {len(colleges)} colleges")
        
        results = []
        
        for i, college in enumerate(colleges, 1):
            print(f"\nProcessing {i}/{len(colleges)}: {college['name']}")
            
            # Scrape college details
            details = self.scrape_college_details(college['link'])
            
            if details:
                # Combine basic info with details
                college_data = {
                    'college_name': college['name'],
                    'city': college['city'],
                    'state': college['state'],
                    'address_info': details['address_info'],
                    'mba_stats': details['mba_stats'],
                    'programs': details['programs'],
                    'source_url': details['source_url']
                }
                
                results.append(college_data)
            
            # Be polite to the server
            time.sleep(2)
        
        return results
    
    def save_to_json(self, data, filename='mba_colleges.json'):
        """Save scraped data to JSON file"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dumps(data, f, indent=2, ensure_ascii=False)
        print(f"\nData saved to {filename}")


# Main execution
if __name__ == "__main__":
    scraper = MBACollegeScraper()
    
    # URL to scrape
    url = "https://find-mba.com/schools/usa?sort=popularity&numberperpage=10"
    
    # Scrape all colleges
    colleges_data = scraper.scrape_all_colleges(url)
    
    # Save to JSON
    scraper.save_to_json(colleges_data)
    
    # Print summary
    print(f"\n{'='*50}")
    print(f"Total colleges scraped: {len(colleges_data)}")
    print(f"{'='*50}")
    
    # Print first college as example
    if colleges_data:
        print("\nExample - First college data:")
        print(json.dumps(colleges_data[0], indent=2))