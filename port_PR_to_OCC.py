import csv
import re
from openpyxl import load_workbook
import pandas as pd
from openpyxl.cell import Cell
import os


def open_file():
   file_path = "Output_PR_Map_AI_Enhanced.csv"
   if not os.path.exists(file_path):
      file_path = "Output_PR_Map.csv"
      if not os.path.exists(file_path):
         raise FileNotFoundError(f"{file_path} not found. Please ensure the file exists.")
      
   with open(file_path, "r", newline='', encoding="utf-8") as csvfile:
       reader = csv.reader(csvfile)
       next(reader)
       pr_match_list = {}
       for row in reader:
           vid_name = row[0]
           pr_name = row[2] if len(row) > 2 else ""
           
           
           if not pr_name or pr_name.strip() == "":
               if len(row) > 4 and row[4] and row[4].strip() != "":
                   pr_name = row[4]  
           
           pr_match_list[vid_name] = format_pr(pr_name)
   return pr_match_list

def format_pr(pr):
   pr = re.sub("[{}']", "", pr)
   return pr

def format_vid(vid):
   return vid.split('>')[0]

def edit_sheet(sheet, pr_list):
   row_count = 1
   for row in sheet.iter_rows(values_only=False):
       if isinstance(row[0], Cell):
          value = row[0].value
       else:
          value = row[0]
 
       if value is not None:
           if '>' in value:
              vid = format_vid(value)
           else:
              vid = value
           if vid in pr_list:
               index = 'E' + str(row_count)
               sheet[index] = pr_list[vid]
       row_count += 1

def add_pr():
   exclude_file_path = r".\results\exclude_list.txt"
   exclude_list = []
   filename = ""
   if not os.path.exists(exclude_file_path):
       print(f"Error: The file '{exclude_file_path}' does not exist. Exiting.")
       return
   with open(exclude_file_path, "r", encoding="utf-8") as file:
       exclude_list = [line.strip() for line in file.readlines()]
   pr_list = open_file()
   
   with open("config.txt", "r", encoding="utf-8") as config_file:
       for line in config_file:
            if line.lower().startswith('occ='):
               filename = line.split("occ=")[1].strip()
               break
   if not os.path.exists(filename):
       print(f"Error: The file '{filename}' does not exist. Exiting.")
       return
   workbook = load_workbook(filename=filename)
   workbook_list = workbook.sheetnames
   for sheet_name in workbook_list:
       if sheet_name not in exclude_list:
           print(f"Working on: {sheet_name}")
           sheet = workbook[sheet_name]
           edit_sheet(sheet, pr_list)
           print(f"Finished: {sheet_name}")
   base, ext = os.path.splitext(filename)
   mapped_filename = f"{base}_mapped_AI{ext}"
   with open("config.txt", "a", encoding="utf-8") as config_file:
       config_file.write(f"\nocc_mapped={mapped_filename}\n")
   workbook.save(filename=mapped_filename)
   
if __name__ == '__main__':
   print('Port PR number to OCC report')
   add_pr()
