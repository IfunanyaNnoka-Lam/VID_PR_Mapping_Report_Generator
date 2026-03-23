import re
import pandas as pd
from pathlib import Path

def parse_pr_document(file_path):
    """
    Parse the PR release notes document and extract PR number, title, and description for each PR.
    
    Args:
        file_path (str): Path to the input text file
    
    Returns:
        list: List of dictionaries containing PR information
    """
    pr_data = []
    
    with open(file_path, 'r', encoding='utf-8') as file:
        content = file.read()
    
    # Split content by the separator dashes
    pr_sections = content.split('--------------------------------------------')
    
    for section in pr_sections:
        if not section.strip():
            continue
            
        # Extract PR Number
        pr_match = re.search(r'PR Number:\s*(PR-[^\n]+)', section, re.IGNORECASE)
        if not pr_match:
            continue
            
        pr_number = pr_match.group(1).strip()
        
        # Extract Title
        title_match = re.search(r'Title:\s*([^\n]+)', section, re.IGNORECASE)
        title = title_match.group(1).strip() if title_match else "N/A"
        
        # Extract Description
        desc_match = re.search(r'Description:\s*(.*?)(?=\n\s*UI Changes:|$)', section, re.IGNORECASE | re.DOTALL)
        if desc_match:
            description = desc_match.group(1).strip()
            # Clean up the description - remove excessive whitespace and newlines
            description = re.sub(r'\n+', ' ', description)
            description = re.sub(r'\s+', ' ', description)
        else:
            description = "N/A"
        
        pr_data.append({
            'PR': pr_number,
            'Title': title,
            'Description': description
        })
    
    return pr_data

def generate_excel_file(pr_data, output_path):
    """
    Generate Excel file with PR data.
    
    Args:
        pr_data (list): List of dictionaries containing PR information
        output_path (str): Path for the output Excel file
    """
    # Create DataFrame
    df = pd.DataFrame(pr_data)
    
    # Create Excel writer object
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        # Write to Excel
        df.to_excel(writer, sheet_name='PR_Release_Notes', index=False)
        
        # Get the workbook and worksheet objects
        workbook = writer.book
        worksheet = writer.sheets['PR_Release_Notes']
        
        # Auto-adjust column widths
        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            
            # Set column width with some padding, max 100 characters
            adjusted_width = min(max_length + 2, 100)
            worksheet.column_dimensions[column_letter].width = adjusted_width
        
        # Make header row bold
        from openpyxl.styles import Font
        for cell in worksheet[1]:
            cell.font = Font(bold=True)
    
    print(f"Excel file generated successfully: {output_path}")
    print(f"Total PRs processed: {len(pr_data)}")

def main():
    """Main function to execute the script."""
    # Input file path
    input_file = "Output_PR_Release_Notes.txt"
    
    # Output file path
    output_file = "PR_Release_Notes_Summary.xlsx"
    
    # Check if input file exists
    if not Path(input_file).exists():
        print(f"Error: Input file '{input_file}' not found.")
        return
    
    try:
        # Parse the document
        print("Parsing PR document...")
        pr_data = parse_pr_document(input_file)
        
        if not pr_data:
            print("No PR data found in the document.")
            return
        
        # Generate Excel file
        print("Generating Excel file...")
        generate_excel_file(pr_data, output_file)
        
        # Print summary
        print(f"\nSummary:")
        print(f"- Input file: {input_file}")
        print(f"- Output file: {output_file}")
        print(f"- PRs processed: {len(pr_data)}")
        
        # Show first few entries as preview
        print(f"\nFirst 3 PRs:")
        for i, pr in enumerate(pr_data[:3]):
            print(f"{i+1}. {pr['PR']}: {pr['Title']}")
            print(f"   Description: {pr['Description'][:100]}...")
            print()
            
    except Exception as e:
        print(f"Error occurred: {str(e)}")

if __name__ == "__main__":
    main()
