import json

# Load the MBA data
with open('mba/college_info_results.json', 'r') as f:
    mba_colleges = json.load(f)

# Filter colleges with at least one phone or email
filtered_mba_colleges = []
for college in mba_colleges:
    has_contact = False
    positions = ["Director", "Vice Chancellor", "Training Placement Officer"]
    
    for position in positions:
        if college.get(position) and isinstance(college[position], dict):
            if college[position].get('phone') or college[position].get('email'):
                has_contact = True
                break
    
    if has_contact:
        filtered_mba_colleges.append(college)

# Save to new file
with open('mba/filtered_colleges.json', 'w') as f:
    json.dump(filtered_mba_colleges, f, indent=2)

print(f"Original MBA colleges: {len(mba_colleges)}")
print(f"MBA colleges with contact info: {len(filtered_mba_colleges)}")