import re
import pandas as pd
from pathlib import Path
import sys
from datetime import datetime

def parse_pr_document(file_path):
    """
    Parse the PR release notes document and extract PR number, title, and description for each PR.
    
    Args:
        file_path (str): Path to the input text file
    
    Returns:
        list: List of dictionaries containing PR information
    """
    pr_data = []
    
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
    except FileNotFoundError:
        print(f"Error: File '{file_path}' not found.")
        return []
    except Exception as e:
        print(f"Error reading file '{file_path}': {str(e)}")
        return []
    
    # Split content by the separator dashes
    pr_sections = content.split('--------------------------------------------')
    
    for i, section in enumerate(pr_sections):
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
        
        # Extract Description - look for description section
        desc_match = re.search(r'Description:\s*(.*?)(?=\n\s*(?:UI Changes:|CV\(|Factory Automation|Recipe Parameter|Affects Backward|$))', 
                              section, re.IGNORECASE | re.DOTALL)
        if desc_match:
            description = desc_match.group(1).strip()
            # Clean up the description - remove excessive whitespace and newlines
            description = re.sub(r'\n+', ' ', description)
            description = re.sub(r'\s+', ' ', description)
            # Remove leading/trailing whitespace
            description = description.strip()
        else:
            # If no description section found, try to get it from Benefits or History
            benefit_match = re.search(r'Benefits:\s*(.*?)(?=\n\s*(?:Description:|UI Changes:|CV\(|$))', 
                                    section, re.IGNORECASE | re.DOTALL)
            if benefit_match:
                description = benefit_match.group(1).strip()
                description = re.sub(r'\n+', ' ', description)
                description = re.sub(r'\s+', ' ', description)
                description = f"[Benefits] {description.strip()}"
            else:
                description = "N/A"
        
        # Limit description length for readability in Excel
        if len(description) > 1000:
            description = description[:997] + "..."
        
        pr_data.append({
            'PR': pr_number,
            'Title': title,
            'Description': description
        })
        
        # Progress indicator
        if (i + 1) % 10 == 0:
            print(f"Processed {len(pr_data)} PRs...")
    
    return pr_data

def generate_excel_file(pr_data, output_path):
    """
    Generate Excel file with PR data.
    
    Args:
        pr_data (list): List of dictionaries containing PR information
        output_path (str): Path for the output Excel file
    """
    if not pr_data:
        print("No data to write to Excel file.")
        return False
    
    try:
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
                        cell_length = len(str(cell.value)) if cell.value else 0
                        if cell_length > max_length:
                            max_length = cell_length
                    except:
                        pass
                
                # Set column width with some padding
                if column_letter == 'A':  # PR column
                    adjusted_width = max(max_length + 2, 15)
                elif column_letter == 'B':  # Title column
                    adjusted_width = max(max_length + 2, 50)
                else:  # Description column
                    adjusted_width = max(max_length + 2, 80)
                
                # Limit maximum width for readability
                adjusted_width = min(adjusted_width, 120)
                worksheet.column_dimensions[column_letter].width = adjusted_width
            
            # Make header row bold and add borders
            from openpyxl.styles import Font, Border, Side, Alignment, PatternFill
            
            # Header formatting
            header_font = Font(bold=True, size=12)
            header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            border = Border(left=Side(style='thin'), right=Side(style='thin'), 
                          top=Side(style='thin'), bottom=Side(style='thin'))
            
            # Apply header formatting
            for cell in worksheet[1]:
                cell.font = Font(bold=True, size=12, color="FFFFFF")
                cell.fill = header_fill
                cell.border = border
                cell.alignment = Alignment(horizontal='center', vertical='center')
            
            # Apply borders to data rows and wrap text in description column
            for row in worksheet.iter_rows(min_row=2, max_row=worksheet.max_row):
                for cell in row:
                    cell.border = border
                    if cell.column_letter == 'C':  # Description column
                        cell.alignment = Alignment(wrap_text=True, vertical='top')
                    else:
                        cell.alignment = Alignment(vertical='top')
        
        return True
        
    except Exception as e:
        print(f"Error generating Excel file: {str(e)}")
        return False

def main():
    """Main function to execute the script."""
    print("PR Release Notes to Excel Converter")
    print("=" * 40)
    
    # Input file path
    input_file = "Output_PR_Release_Notes.txt"
    
    # Output file path with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = f"PR_Release_Notes_Summary_{timestamp}.xlsx"
    
    # Check if input file exists
    if not Path(input_file).exists():
        print(f"Error: Input file '{input_file}' not found.")
        print("Please ensure the file is in the current directory.")
        return
    
    try:
        # Parse the document
        print(f"Parsing PR document: {input_file}")
        pr_data = parse_pr_document(input_file)
        
        if not pr_data:
            print("No PR data found in the document.")
            return
        
        print(f"Found {len(pr_data)} PRs in the document.")
        
        # Generate Excel file
        print(f"Generating Excel file: {output_file}")
        success = generate_excel_file(pr_data, output_file)
        
        if success:
            print(f"✓ Excel file generated successfully: {output_file}")
            print(f"✓ Total PRs processed: {len(pr_data)}")
            
            # Print summary statistics
            print(f"\nSummary Statistics:")
            print(f"- Input file: {input_file}")
            print(f"- Output file: {output_file}")
            print(f"- PRs processed: {len(pr_data)}")
            
            # Show first few entries as preview
            print(f"\nFirst 3 PRs (Preview):")
            for i, pr in enumerate(pr_data[:3]):
                print(f"\n{i+1}. PR: {pr['PR']}")
                print(f"   Title: {pr['Title']}")
                desc_preview = pr['Description'][:150] + "..." if len(pr['Description']) > 150 else pr['Description']
                print(f"   Description: {desc_preview}")
                
        else:
            print("✗ Failed to generate Excel file.")
            
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user.")
    except Exception as e:
        print(f"✗ Error occurred: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
