import os
import openpyxl
from openpyxl import Workbook

def process_txt_file(file_path, workbook):
    sheet_name = os.path.splitext(os.path.basename(file_path))[0]
    sheet = workbook.create_sheet(title=sheet_name)
    
    # Add headers
    headers = ["PR", "Release Version", "Checkin Detail", "Release Date"]
    sheet.append(headers)
    
    with open(file_path, 'r') as file:
        for line in file:
            parts = line.split('<:>')
            if len(parts) >= 4:
                pr = parts[0].strip()
                release_version = parts[1].strip()
                checkin_detail = parts[2].split('with check-in ID')[1].strip().split(']')[0].strip('[').strip()
                release_date = parts[2].split('on')[1].strip().split('with')[0].strip('[').strip(']').strip()
                sheet.append([pr, release_version, checkin_detail, release_date])

def create_summary_sheet(workbook):
    summary_sheet = workbook.create_sheet(title="Summary")
    headers = ["PR", "Release Version", "Checkin Detail", "Release Date", "Source Sheet"]
    summary_sheet.append(headers)
    
    for sheet in workbook.worksheets:
        if sheet.title == "Summary" or sheet.title == "Summary_filtered":
            continue
        for row in sheet.iter_rows(min_row=2, values_only=True):
            summary_sheet.append(list(row) + [sheet.title])

def create_summary_filtered_sheet(workbook):
    summary_filtered_sheet = workbook.create_sheet(title="Summary_filtered")
    headers = ["PR", "Release Version", "Checkin Detail", "Release Date", "Source Sheet"]
    summary_filtered_sheet.append(headers)
    
    unique_prs = set()
    for sheet in workbook.worksheets:
        if sheet.title == "Summary" or sheet.title == "Summary_filtered":
            continue
        for row in sheet.iter_rows(min_row=2, values_only=True):
            pr = row[0]
            if pr not in unique_prs:
                unique_prs.add(pr)
                summary_filtered_sheet.append(list(row) + [sheet.title])

def main(directory):
    workbook = Workbook()
    workbook.remove(workbook.active)  # Remove the default sheet
    
    for filename in os.listdir(directory):
        if filename.endswith(".txt"):
            file_path = os.path.join(directory, filename)
            process_txt_file(file_path, workbook)
    
    create_summary_sheet(workbook)
    create_summary_filtered_sheet(workbook)
    workbook.save(os.path.join(directory, "output.xlsx"))

if __name__ == "__main__":
    directory = r"C:\Users\nnokaif\OneDrive - Lam Research\Desktop\TTC-15\SP35-HF8" 
    
    
    main(directory)