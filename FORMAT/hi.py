import json
import os

def flatten_contact_info(contact_dict):
    """Convert a contact dictionary to a formatted string"""
    if not contact_dict:
        return " "
    
    lines = []
    if contact_dict.get('name'):
        lines.append(f"Name: {contact_dict['name']}")
    if contact_dict.get('phone'):
        lines.append(f"Phone: {contact_dict['phone']}")
    if contact_dict.get('email'):
        lines.append(f"Email: {contact_dict['email']}")
    if contact_dict.get('linkedin'):
        lines.append(f"LinkedIn: {contact_dict['linkedin']}")
    
    return "\n".join(lines) if lines else " "

def process_json_file(input_file, output_file):
    """Process the JSON file and create a flattened version"""
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        flattened_data = []
        for college in data:
            flattened_college = {
                "rank": college.get("rank"),
                "college_name": college.get("college_name", "Unknown College"),
                "Director": flatten_contact_info(college.get("Director")),
                "Vice Chancellor": flatten_contact_info(college.get("Vice Chancellor")),
                "Training Placement Officer": flatten_contact_info(college.get("Training Placement Officer"))
            }
            flattened_data.append(flattened_college)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(flattened_data, f, indent=2, ensure_ascii=False)
            
        print(f"Successfully processed {len(flattened_data)} colleges")
        print(f"Output saved to: {os.path.abspath(output_file)}")
        
    except Exception as e:
        print(f"Error processing file: {e}")

if __name__ == "__main__":
    # Get the directory of the current script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Define input and output file paths
    input_file = os.path.join(script_dir, "final.json")
    output_file = os.path.join(script_dir, "flattened_colleges.json")
    
    print(f"Processing file: {input_file}")
    process_json_file(input_file, output_file)