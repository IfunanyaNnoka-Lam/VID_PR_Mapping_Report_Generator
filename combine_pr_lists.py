import re

def extract_pr_number(pr_string):
    """Extract numeric part from PR string like 'PR-123456' or 'PR-123456-01'"""
    match = re.match(r'PR-(\d+)', pr_string)
    if match:
        return int(match.group(1))
    return 0

def combine_and_sort_pr_lists(file1, file2, output_file):
    """Combine two PR lists, remove duplicates, and sort numerically"""
    pr_set = set()
    
    # Read first file
    try:
        with open(file1, 'r') as f:
            for line in f:
                pr = line.strip()
                if pr:
                    pr_set.add(pr)
    except FileNotFoundError:
        print(f"Warning: {file1} not found")
    
    # Read second file
    try:
        with open(file2, 'r') as f:
            for line in f:
                pr = line.strip()
                if pr:
                    pr_set.add(pr)
    except FileNotFoundError:
        print(f"Warning: {file2} not found")
    
    # Convert to list and sort
    pr_list = list(pr_set)
    pr_list.sort(key=lambda x: (extract_pr_number(x), x))
    
    # Write to output file
    with open(output_file, 'w') as f:
        for pr in pr_list:
            f.write(f"{pr}\n")
    
    print(f"Combined {len(pr_list)} unique PRs from {file1} and {file2}")
    print(f"Output written to {output_file}")

if __name__ == "__main__":
    file1 = "prList-sensei-internal.txt"
    file2 = "prList-Sensei-needed.txt"
    output = "prList-Sensei-Combined.txt"
    
    combine_and_sort_pr_lists(file1, file2, output)
