def read_prs_from_file(file_path):
    with open(file_path, 'r') as file:
        return [line.strip() for line in file.readlines()]

def write_prs_to_file(file_path, prs):
    with open(file_path, 'w') as file:
        for pr in prs:
            file.write(f"{pr}\n")

def main():
    src_file = 'prList-mapped.txt'
    dest_file = 'prList-mapped-nonsensei.txt'
    diff_file = 'prList-mapped-sensei.txt'


    src_prs = read_prs_from_file(src_file)
    dest_prs = read_prs_from_file(dest_file)

    # Remove duplicates by converting to set and back to list, then sort
    diff_prs = sorted(list(set([pr for pr in src_prs if pr not in dest_prs])))

    write_prs_to_file(diff_file, diff_prs)

if __name__ == "__main__":
    main()