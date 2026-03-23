import argparse

def remove_duplicate_lines(input_file, output_file):
    seen = set()
    unique_lines = []
    with open(input_file, 'r', encoding='utf-8') as infile:
        for line in infile:
            line.strip()

            if line not in seen:
                seen.add(line)
                unique_lines.append(line)
    with open(output_file, 'w', encoding='utf-8') as outfile:
        outfile.writelines(unique_lines)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Remove duplicate lines from a .txt file")
    parser.add_argument("input_file", help="Path to the input .txt file")
    parser.add_argument("output_file", help="Path to the output .txt file")
    
    args = parser.parse_args()
    remove_duplicate_lines(args.input_file, args.output_file)
    print(f"Unique lines have been saved to {args.output_file}.")