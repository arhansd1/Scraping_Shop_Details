import json

# Load the existing data
with open('bca/college_info_results.json', 'r') as f:
    colleges = json.load(f)

# Filter colleges with at least one phone or email
filtered_colleges = []
for college in colleges:
    has_contact = False
    positions = ["Director / Principal", "Vice Chancellor", "Training Placement Officer"]
    
    for position in positions:
        if college.get(position) and isinstance(college[position], dict):
            if college[position].get('phone') or college[position].get('email'):
                has_contact = True
                break
    
    if has_contact:
        filtered_colleges.append(college)

# Save to new file
with open('bca/filtered_colleges.json', 'w') as f:
    json.dump(filtered_colleges, f, indent=2)

print(f"Original colleges: {len(colleges)}")
print(f"Colleges with contact info: {len(filtered_colleges)}")