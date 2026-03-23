import re
import os

def extract_prs_from_patch_notes(input_file, output_file):
    """
    Extract all PR numbers from patch notes and save to a text file.
    
    Args:
        input_file (str): Path to the patch notes file
        output_file (str): Path to the output text file
    """
    
    # Set to store unique PR numbers
    pr_numbers = set()
    
    try:
        with open(input_file, 'r', encoding='utf-8') as file:
            content = file.read()
            
        # Pattern to match PR numbers in various formats:
        # PR-123456, PR Number(s): PR-123456, PR-123456-01, etc.
        pr_pattern = r'PR-\d+(?:-\d+)?'
        
        # Find all matches
        matches = re.findall(pr_pattern, content)
        
        # Add to set to remove duplicates
        for match in matches:
            pr_numbers.add(match)
        
        # Sort the PR numbers
        sorted_prs = sorted(list(pr_numbers))
        
        # Write to output file
        with open(output_file, 'w', encoding='utf-8') as output:
            output.write(f"Extracted PR Numbers from Patch Notes\n")
            output.write(f"Total PRs found: {len(sorted_prs)}\n")
            output.write(f"{'='*50}\n\n")
            
            for pr in sorted_prs:
                output.write(f"{pr}\n")
        
        print(f"Successfully extracted {len(sorted_prs)} unique PR numbers")
        print(f"Results saved to: {output_file}")
        
        # Display first 10 PRs as preview
        print("\nFirst 10 PRs found:")
        for i, pr in enumerate(sorted_prs[:10]):
            print(f"  {pr}")
        
        if len(sorted_prs) > 10:
            print(f"  ... and {len(sorted_prs) - 10} more PRs")
            
    except FileNotFoundError:
        print(f"Error: Input file '{input_file}' not found.")
    except Exception as e:
        print(f"Error processing file: {e}")

def main():
    # Define file paths
    current_dir = os.path.dirname(os.path.abspath(__file__))
    input_file = os.path.join(current_dir, 'patch_notes.txt')
    output_file = os.path.join(current_dir, 'extracted_PRs.txt')
    
    # Extract PRs from patch notes
    extract_prs_from_patch_notes(input_file, output_file)

if __name__ == "__main__":
    main()
