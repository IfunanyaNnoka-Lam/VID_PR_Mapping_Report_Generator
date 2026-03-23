import os
import pandas as pd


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



    with open(os.path.join('vidList.txt'), 'w') as combined_file:
        
        for sheet_name in xls.sheet_names:
            if sheet_name not in exclude_list:
                print(f"Processing {sheet_name}...")
                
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
                            combined_file.write(value + '\n')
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
    else:
        print(f"File {file_path} does not exist.")