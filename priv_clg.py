import json
import time
import random
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup

def setup_driver():
    """Setup Chrome driver with options to avoid detection"""
    chrome_options = Options()
    
    # Uncomment to run headless (without opening browser window)
    # chrome_options.add_argument('--headless')
    
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-blink-features=AutomationControlled')
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    
    # Random user agent
    user_agents = [
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    ]
    chrome_options.add_argument(f'user-agent={random.choice(user_agents)}')
    
    driver = webdriver.Chrome(options=chrome_options)
    
    # Execute script to remove webdriver property
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
    return driver

def extract_courses_data(html_content):
    """Extract courses, tuition fees, and eligibility from HTML"""
    soup = BeautifulSoup(html_content, 'html.parser')
    courses_data = []
    
    # Find the table with courses
    table = soup.find('table', class_='table')
    
    if not table:
        print("  No table found in HTML")
        return courses_data
    
    # Find all rows in tbody
    tbody = table.find('tbody')
    if not tbody:
        print("  No tbody found")
        return courses_data
    
    rows = tbody.find_all('tr')
    
    for row in rows:
        cells = row.find_all('td')
        if len(cells) >= 3:
            # Extract course name
            course_link = cells[0].find('a')
            course_name = course_link.text.strip() if course_link else ""
            course_url = course_link.get('href', '') if course_link else ""
            
            # Extract number of courses (e.g., "(2 courses)")
            course_count_span = cells[0].find('span', class_='_037f')
            course_count = course_count_span.text.strip() if course_count_span else ""
            
            # Extract tuition fees
            fee_div = cells[1].find('div', class_='getFeeDetailsCTA__text')
            tuition_fees = fee_div.text.strip().split('Get Fee Details')[0].strip() if fee_div else ""
            
            # Extract eligibility
            eligibility = {}
            eligibility_div = cells[2].find('div', class_='_5ffb')
            if eligibility_div:
                # Extract graduation requirement
                grad_divs = eligibility_div.find_all('div', recursive=False)
                for div in grad_divs:
                    spans = div.find_all('span', recursive=False)
                    if len(spans) >= 2:
                        key = spans[0].text.strip().replace(':', '').strip()
                        value = spans[1].text.strip()
                        eligibility[key] = value
                
                # Extract exam requirements
                exam_span = eligibility_div.find('span', class_='c229')
                if exam_span:
                    exam_links = exam_span.find_all('a')
                    exams = [link.text.strip() for link in exam_links]
                    if exams:
                        eligibility['Exams'] = ', '.join(exams)
            
            courses_data.append({
                'course_name': course_name,
                'course_count': course_count,
                'course_url': f"https://www.shiksha.com{course_url}" if course_url and not course_url.startswith('http') else course_url,
                'tuition_fees': tuition_fees,
                'eligibility': eligibility
            })
    
    return courses_data

def scrape_college_courses(driver, url):
    """Scrape courses from a college page using Selenium"""
    try:
        print(f"  Fetching: {url}")
        driver.get(url)
        
        # Wait for the table to load (with timeout)
        wait = WebDriverWait(driver, 15)
        
        try:
            # Wait for table to be present
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "table.table")))
            print("  Table loaded successfully")
        except:
            print("  Warning: Table took longer to load or not found")
        
        # Additional wait for dynamic content
        time.sleep(3)
        
        # Scroll down to trigger any lazy loading
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);")
        time.sleep(1)
        
        # Get page source
        html_content = driver.page_source
        
        # Parse and extract data
        courses = extract_courses_data(html_content)
        
        if not courses:
            print("  Warning: No courses extracted, saving HTML for debugging")
            with open('debug_output.html', 'w', encoding='utf-8') as f:
                f.write(html_content)
        
        print(f"  Found {len(courses)} course(s)")
        return courses
        
    except Exception as e:
        print(f"  Error: {e}")
        return []

def main():
    # Read input JSON
    input_file = 'priv_clg2.json'
    output_file = 'priv_clg2_with_courses.json'
    
    print(f"Reading {input_file}...")
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            colleges = json.load(f)
    except FileNotFoundError:
        print(f"Error: {input_file} not found!")
        return
    except json.JSONDecodeError as e:
        print(f"Error parsing JSON: {e}")
        return
    
    print(f"Found {len(colleges)} colleges to process\n")
    
    # Setup Selenium driver
    print("Setting up browser...")
    driver = setup_driver()
    
    try:
        # Process each college
        for idx, college in enumerate(colleges, 1):
            print(f"\n[{idx}/{len(colleges)}] Processing: {college['college_name']}")
            
            courses_link = college.get('courses_link', '')
            if not courses_link:
                print("  No courses link found, skipping...")
                college['courses'] = []
                continue
            
            # Scrape courses
            courses = scrape_college_courses(driver, courses_link)
            college['courses'] = courses
            
            # Save progress after each college
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(colleges, f, indent=2, ensure_ascii=False)
            
            print(f"  Progress saved to {output_file}")
            
            # Random delay between requests (3-6 seconds)
            if idx < len(colleges):
                delay = random.uniform(0.5, 1)
                print(f"  Waiting {delay:.1f} seconds...")
                time.sleep(delay)
        
        print(f"\n✓ Scraping complete!")
        print(f"✓ Results saved to: {output_file}")
        print(f"✓ Total colleges processed: {len(colleges)}")
        
        # Print summary
        total_courses = sum(len(college.get('courses', [])) for college in colleges)
        print(f"✓ Total courses extracted: {total_courses}")
        
    finally:
        # Close browser
        print("\nClosing browser...")
        driver.quit()

if __name__ == "__main__":
    main()