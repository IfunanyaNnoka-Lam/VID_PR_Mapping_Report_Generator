import os
import sys
import pandas as pd
import openpyxl


def extract_module_types(workbook_path, module_types_file, exclude_list):
    if not workbook_path.endswith(('.xlsx', '.xlsm', '.xltx', '.xltm')):
        raise ValueError("Invalid file format. Please provide a valid Excel file.")
    wb = openpyxl.load_workbook(workbook_path)
    
    config_variable_sheet = next((sheet_name for sheet_name in exclude_list if sheet_name.startswith("ConfigVariables")), None)
    if config_variable_sheet and config_variable_sheet in wb.sheetnames:
        sheet = wb[config_variable_sheet]
    else:
        raise ValueError("No ConfigVariables sheet found in the workbook.")
    
    module_types = set()

    for row in sheet.iter_rows(min_row=9, min_col=3, max_col=3, values_only=True):
        if row[0]:
            module_types.add(row[0])
    
    additional_types = ['TM', 'Service', 'Alarm', 'EDA', 'DDS', 'to', 'PM', 
                        'PM01', 'PM02', 'PM03', 'PM04', 'PM05', 'PM06', 'PM07', 'PM08', 'PM09', 'PM10',
                        'PM95', 'PM96', 'PM1', 'PM2', 'PM3', 'PM4', 'PM5', 'PM6', 'PM7', 'PM8', 'PM9', 
                        'PM10', 'PM11', 'PM12']
    
    module_types.update(additional_types)

    with open(module_types_file, "w") as f:
        for module_type in sorted(module_types):
            f.write(f"{module_type}\n")

    return module_types

def extract_data_from_excel(file_path):
    
    results_folder = 'results'
    if not os.path.exists(results_folder):
        os.makedirs(results_folder)

    
    xls = pd.ExcelFile(file_path)

    
    exclude_list = []
    if 'Summary' in xls.sheet_names:
        summary_df = pd.read_excel(xls, sheet_name='Summary', usecols=[2], skiprows=7)  
        for text in summary_df.iloc[:, 0].dropna():  
            text = str(text)  
            if len(text) > 20:
                text = text[:20] 
            matching_sheets = [sheet_name for sheet_name in xls.sheet_names if sheet_name.startswith(text)]
            exclude_list.extend(matching_sheets)
        exclude_list.append('Summary')
        exclude_list.append('Sheet')
    
    
        exclude_list_path = os.path.join(results_folder, 'exclude_list.txt')
        with open(exclude_list_path, 'w') as exclude_file:
            for sheet_name in exclude_list:
                exclude_file.write(sheet_name + '\n')



    with open(os.path.join('vidList.txt'), 'w') as vid_file, \
         open(os.path.join('COList.txt'), 'w') as co_file, \
         open(os.path.join('CVList.txt'), 'w') as cv_file:
        
        for sheet_name in xls.sheet_names:
            if sheet_name not in exclude_list:
                print(f"Processing {sheet_name}...")
                
                header_df = pd.read_excel(xls, sheet_name=sheet_name, header=None, nrows=1)
                
                cell_e1_value = ""
                if len(header_df.columns) >= 5:
                    cell_e1_value = str(header_df.iloc[0, 4]) if pd.notna(header_df.iloc[0, 4]) else ""

                if cell_e1_value.startswith("Return to VIDs"):
                    current_file = vid_file
                    file_type = "VID"
                elif cell_e1_value.startswith("Return to ConfigOption"):
                    current_file = co_file
                    file_type = "CO"
                else:
                    current_file = cv_file
                    file_type = "CV"
                
                print(f"  -> Category: {file_type} (E1: {cell_e1_value[:30]}...)")
                
                df = pd.read_excel(xls, sheet_name=sheet_name, usecols=[0])  
               
                start_extracting = False
                
                previous_value = None
               
                sheet_file_path = os.path.join(results_folder, f'{sheet_name}.txt')
                with open(sheet_file_path, 'w') as sheet_file:
                    
                    for value in df.iloc[:, 0].dropna(): 
                        value = str(value) 
                        
                        if value.startswith("NodeB:"):
                            start_extracting = True
                            continue  
                       
                        if start_extracting:
                            if '>' in value:
                                parts = value.split('>')
                                if len(parts) > 2:
                                    value = parts[1]
                                else:
                                    value = parts[0]
                            if value == previous_value:
                                continue  
                            sheet_file.write(value + '\n')
                            current_file.write(value + '\n')
                            previous_value = value

    
if __name__ == "__main__":
    file_path=""
    with open('config.txt', 'r') as config_file:
        for line in config_file:
            if line.lower().startswith('occ='):
                    file_path = line.split('occ=', 1)[1].strip()
                    break
    if os.path.exists(file_path):
        extract_data_from_excel(file_path)
        
        results_dir = "./results/vid_summary_docs"
        module_types_file = os.path.join(results_dir, "module_types_exclude.txt")
        exclude_list = []
        os.makedirs(results_dir, exist_ok=True)
        exclude_file_path = r".\results\exclude_list.txt"
        if not os.path.exists(exclude_file_path):
            print(f"Error: The file '{exclude_file_path}' does not exist. Exiting.")
            sys.exit()
        with open(exclude_file_path, "r", encoding="utf-8") as file:
            exclude_list = [line.strip() for line in file.readlines()]
        extract_module_types(file_path, module_types_file, exclude_list)
        
        print("\nScript completed successfully!")
    else:
        print(f"File {file_path} does not exist.")
        sys.exit(1)