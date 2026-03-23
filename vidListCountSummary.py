import openpyxl
import os
import csv
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.oxml.ns import nsdecls
from pptx.dml.color import RGBColor



def extract_type(sheet):
   fifth_col = sheet.cell(row=1, column=5).value
   if fifth_col:
       
       if "Return to" in fifth_col:
           fifth_col = fifth_col.replace("Return to ", "").strip()
    
       if "For" in fifth_col:
           fifth_col = fifth_col.split("For")[0].strip()
       if "VIDs" in fifth_col:
              fifth_col = sheet.cell(row=1, column=1).value
   return f"{fifth_col}"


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

    with open(module_types_file, "w") as f:
        for module_type in module_types:
            f.write(f"{module_type}\n")

    return module_types


def get_module_types(module_types_in_file):
    module_types = set()
    with open(module_types_in_file, "r") as f:
        for line in f:
            module_types.add(line.strip())
    return module_types

def strip_module_name(vid, module_types):
    for module_type in module_types:
        if vid.startswith(module_type):
            return vid[len(module_type):]
    return vid

def process_sheets(workbook_path, module_types, exclude_list):
    wb = openpyxl.load_workbook(workbook_path)
    data_type_vids = {}

    for sheet in wb.worksheets:
        if sheet.title in exclude_list:
            continue

        start_extracting = False
        data_type = extract_type(sheet)
        if data_type not in data_type_vids:
            data_type_vids[data_type] = {"changed": set(), "removed": set(), "added": set()}

        print(f"Processing {sheet.title}...")

        for row in sheet.iter_rows(min_row=0, values_only=True):
            value = row[0]
            if not value:
                continue
            value = str(value)
            if value.startswith("NodeB:"):
                start_extracting = True
                continue 
            if start_extracting:
                if (row[1] in ["''", "", None]) and (row[2] in ["''", "", None]):
                        continue
                if '>' in value:
                    parts = value.split('>')
                    if len(parts) > 2:
                        value = parts[1]
                    else:
                        value = parts[0]
                if value.startswith("'"):
                    value = value.strip("'")
                stripped_value = strip_module_name(value, module_types)
                stripped_value = strip_module_name(stripped_value, module_types).strip()
                
                # Apply exclusions only for ConfigOption data type
                exclude_terms = ['ECATDevice_', 'ExpirationDate', 'EthernetAddress', 'FabHostIPAddress', 'UniqueID', 'ImageVersion']
                should_exclude = data_type == 'ConfigOption' and any(term in row[0] for term in exclude_terms)
                
                if not should_exclude:
                    if row[3] == '<>':
                        data_type_vids[data_type]["changed"].add(stripped_value)
                    elif row[3] == '+ -':
                        data_type_vids[data_type]["removed"].add(stripped_value)
                    elif row[3] == '- +':
                        data_type_vids[data_type]["added"].add(stripped_value)

    return data_type_vids

def save_results(data_type_vids, results_dir, summary_csv_file):
    summary_data = []

    for data_type, lists in data_type_vids.items():
        for list_type, vids in lists.items():
            list_file = os.path.join(results_dir, f"{data_type}_{list_type}.txt")
            with open(list_file, "w") as f:
                for vid in vids:
                    f.write(f"{vid}\n")

        summary_data.append({
               'Data Type': data_type,
               'changed': len(lists["changed"]),
               'removed': len(lists["removed"]),
               'added': len(lists["added"]),
               'comments': ''
        })

    with open(summary_csv_file, "w", newline='') as csvfile:
        fieldnames = ["Data Type", "changed", "removed", "added", "comments"]
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(summary_data)

    return summary_data

def create_summary_slide(prs, summary_data):
    slide_layout = prs.slide_layouts[5]  
    slide = prs.slides.add_slide(slide_layout)
    title_placeholder = slide.shapes.title or slide.shapes.add_textbox(Inches(0.5), Inches(0.5), Inches(9), Inches(1))
    title_placeholder.text = "Summary"
    title_placeholder.text_frame.paragraphs[0].font.size = Pt(28)

    rows = len(summary_data) + 1 
    cols = 4
    left = Inches(0.5)
    top = Inches(1.5)
    width = Inches(9)
    height = Inches(0.8)


    table = slide.shapes.add_table(rows, cols, left, top, width, height).table

    apply_custom_table_formatting(table)

    table.columns[0].width = Inches(3)
    table.columns[1].width = Inches(2)
    table.columns[2].width = Inches(2)
    table.columns[3].width = Inches(2)

    table.cell(0, 0).text = 'Data Type'
    table.cell(0, 1).text = '# Changed'
    table.cell(0, 2).text = '# Removed'
    table.cell(0, 3).text = '# Added'
    
    for i, row_data in enumerate(summary_data, start=1):
        table.cell(i, 0).text = row_data[0]
        table.cell(i, 1).text = str(row_data[1])
        table.cell(i, 2).text = str(row_data[2])
        table.cell(i, 3).text = str(row_data[3])

def extract_title(sheet):
   first_col = sheet.cell(row=1, column=1).value
   fifth_col = sheet.cell(row=1, column=5).value
   if fifth_col:
       if "Return to" in fifth_col:
           fifth_col = fifth_col.replace("Return to ", "").strip()
       if "For" in fifth_col:
           fifth_col = fifth_col.split("For")[0].strip()
   return f"{first_col} {fifth_col}"

def apply_custom_table_formatting(table):

   header_fill_color = RGBColor(33, 167, 133)  
   body_fill_color = RGBColor(255, 255, 255) 
   text_color = RGBColor(0, 0, 0)      
   border_color = RGBColor(0, 0, 0)   
   border_xml = (
       f'<a:ln w="12700" {nsdecls("a")}>'
       '   <a:solidFill><a:srgbClr val="000000"/></a:solidFill>'
       '   <a:prstDash val="solid"/>'
       '</a:ln>'
   )
  
   header_row = table.rows[0]
   for cell in header_row.cells:
       cell.fill.solid()
       cell.fill.fore_color.rgb = header_fill_color
       for paragraph in cell.text_frame.paragraphs:
           paragraph.font.size = Pt(12)
           paragraph.font.color.rgb = text_color
           paragraph.font.bold = True
   for row_idx in range(1, len(table.rows)):
       row = table.rows[row_idx]
       for cell in row.cells:
           cell.fill.solid()
           cell.fill.fore_color.rgb = body_fill_color
           for paragraph in cell.text_frame.paragraphs:
               paragraph.font.size = Pt(11)
               paragraph.font.color.rgb = text_color

def create_2nd_summary_slide(prs, summary_data):
    slide_layout = prs.slide_layouts[5] 
    slide = prs.slides.add_slide(slide_layout)
    title_placeholder = slide.shapes.title or slide.shapes.add_textbox(Inches(0.5), Inches(0.5), Inches(9), Inches(1))
    title_placeholder.text = "Summary"
    title_placeholder.text_frame.paragraphs[0].font.size = Pt(28)

    rows = len(summary_data) + 1 
    cols = 5
    left = Inches(0.5)
    top = Inches(1.5)
    width = Inches(9)
    height = Inches(0.8)

    table = slide.shapes.add_table(rows, cols, left, top, width, height).table

    apply_custom_table_formatting(table)

    table.columns[0].width = Inches(2)
    table.columns[1].width = Inches(1.0)
    table.columns[2].width = Inches(1.0)
    table.columns[3].width = Inches(1.0)
    table.columns[4].width = Inches(4.0)

    table.cell(0, 0).text = 'Data Type'
    table.cell(0, 1).text = 'Changed'
    table.cell(0, 2).text = 'Removed'
    table.cell(0, 3).text = 'Added'
    table.cell(0, 4).text = 'Comments'

    for i, row_data in enumerate(summary_data, start=1):
        table.cell(i, 0).text = row_data['Data Type']
        table.cell(i, 1).text = str(row_data['changed'])
        table.cell(i, 2).text = str(row_data['removed'])
        table.cell(i, 3).text = str(row_data['added'])
        table.cell(i, 4).text = row_data['comments']
    
    for cell in table.iter_cells():
        for paragraph in cell.text_frame.paragraphs:
            for run in paragraph.runs:
                run.font.size = Pt(11)


def extract_data_and_generate_ppt(template_pptx, excel_file, exclude_list, module_types):
   prs = Presentation(template_pptx)
   summary_data = []

   wb = openpyxl.load_workbook(excel_file)
   for sheet_name in wb.sheetnames:
       if sheet_name not in exclude_list:
           print(f"Processing {sheet_name}...")
           sheet = wb[sheet_name]
           title = extract_title(sheet)
           vids_table = {"changed": set(), "removed": set(), "added": set()}
           for row in sheet.iter_rows(min_row=8, max_col=5, values_only=True):
               value = row[0]
               if value is None:
                   continue
               if (row[1] in ["''", "", None]) and (row[2] in ["''", "", None]):
                        continue
               if '>' in value:
                    parts = value.split('>')
                    if len(parts) > 2:
                        value = parts[1]
                    else:
                        value = parts[0]
               if value.startswith("'"):
                    value = value.strip("'")                    
               stripped_value = strip_module_name(value, module_types)
               stripped_value = strip_module_name(stripped_value, module_types).strip()
               
               # Extract data type from title to check if it's ConfigOption
               data_type = extract_type(sheet)
               exclude_terms = ['ECATDevice_', 'ExpirationDate', 'EthernetAddress', 'FabHostIPAddress', 'UniqueID', 'ImageVersion']
               should_exclude = data_type == 'ConfigOption' and any(term in row[0] for term in exclude_terms)
               
               if not should_exclude:
                    if row[3] == '<>':
                        vids_table["changed"].add(stripped_value)
                    elif row[3] == '+ -':
                        vids_table["removed"].add(stripped_value)
                    elif row[3] == '- +':
                        vids_table["added"].add(stripped_value)
           if not vids_table["changed"] and not vids_table["removed"] and not vids_table["added"]:
               continue  

           name = title
           changed = len(vids_table["changed"])
           removed = len(vids_table["removed"])
           added = len(vids_table["added"])

           summary_data.append({
               'Data Type': name,
               'changed': changed,
               'removed': removed,
               'added': added,
               'comments': ''
                 })
           

   for i in range(0, len(summary_data), 13):
        chunk = summary_data[i:i+13]
        create_2nd_summary_slide(prs, chunk)
   name=""
   with open("config.txt", "r") as config_file:
       for line in config_file:
           if line.startswith("occ="):
            name = line.split("=", 1)[1].strip()
            if name.endswith(".xlsx"):
                name = name[:-5]
            break
   if not name:
    print("Error: OCC name not found in config file. Aborting job.")
    sys.exit()
   reportDoc = f"{name}_summary_tables.pptx"
   with open("config.txt", "a") as config_file:
       config_file.write(f"summary_tables={reportDoc}\n")
   prs.save(reportDoc)
   print(f"PowerPoint file {reportDoc} has been created.")

def extract_data_and_generate_ppt_custom(template_pptx, excel_file, exclude_list, module_types):
   prs = Presentation(template_pptx)
   summary_data = []

   wb = openpyxl.load_workbook(excel_file)
   for sheet_name in wb.sheetnames:
       if sheet_name not in exclude_list:
           print(f"Processing {sheet_name}...")
           sheet = wb[sheet_name]
           title =   sheet.cell(row=1, column=1).value
           vids_table = {"changed": set(), "removed": set(), "added": set()}
           for row in sheet.iter_rows(min_row=3, max_col=5, values_only=True):
               value = row[0]
               if value is None:
                   continue
               if (row[1] in ["''", "", None]) and (row[2] in ["''", "", None]):
                        continue
               if '>' in value:
                    parts = value.split('>')
                    if len(parts) > 2:
                        value = parts[1]
                    else:
                        value = parts[0]
               if value.startswith("'"):
                    value = value.strip("'")                    
               stripped_value = strip_module_name(value, module_types)
               stripped_value = strip_module_name(stripped_value, module_types).strip()
               
               # Extract data type from title to check if it's ConfigOption
               data_type = extract_type(sheet)
               exclude_terms = ['ECATDevice_', 'ExpirationDate', 'EthernetAddress', 'FabHostIPAddress', 'UniqueID', 'ImageVersion']
               should_exclude = data_type == 'ConfigOption' and any(term in row[0] for term in exclude_terms)
               
               if not should_exclude:
                    if row[3] == '<>':
                        vids_table["changed"].add(stripped_value)
                    elif row[3] == '+ -':
                        vids_table["removed"].add(stripped_value)
                    elif row[3] == '- +':
                        vids_table["added"].add(stripped_value)
           if not vids_table["changed"] and not vids_table["removed"] and not vids_table["added"]:
               continue

           name = title 
           changed = len(vids_table["changed"])
           removed = len(vids_table["removed"])
           added = len(vids_table["added"])

           summary_data.append({
               'Data Type': name,
               'changed': changed,
               'removed': removed,
               'added': added,
               'comments': ''
                 })
           

   for i in range(0, len(summary_data), 13):
        chunk = summary_data[i:i+13]
        create_2nd_summary_slide(prs, chunk)
   name=""
   with open("config.txt", "r") as config_file:
       for line in config_file:
           if line.startswith("occ="):
            name = line.split("=", 1)[1].strip()
            if name.endswith(".xlsx"):
                name = name[:-5]
            break
   if not name:
    print("Error: OCC name not found in config file. Aborting job.")
    sys.exit()
   reportDoc = f"{name}_summary_tables.pptx"
   with open("config.txt", "a") as config_file:
       config_file.write(f"summary_tables={reportDoc}\n")
   prs.save(reportDoc)
   print(f"PowerPoint file {reportDoc} has been created.")

def upload_summary_data(csv_file):
    summary_data = []
    with open(csv_file, "r", newline='') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            summary_data.append(row)
    return summary_data

def generate_vid_summary():
    results_dir = "./results/vid_summary_docs"
    module_types_file = os.path.join(results_dir, "module_types.txt")
    summary_csv_file = os.path.join(results_dir, "summary_combined.csv")
    template_pptx = os.path.join(results_dir, "VID_Summary_Table.pptx")
    module_types_in_file = os.path.join(results_dir, "module_types.txt")
    workbook_path = ""
    exclude_list = []
    os.makedirs(results_dir, exist_ok=True)
    with open("config.txt", "r") as config_file:
        for line in config_file:
            if line.startswith("occ_mapped="):
                workbook_path = line.split("=", 1)[1].strip()
                break
    exclude_file_path = r".\results\exclude_list.txt"
    if not os.path.exists(exclude_file_path):
        print(f"Error: The file '{exclude_file_path}' does not exist. Exiting.")
        sys.exit()
    with open(exclude_file_path, "r", encoding="utf-8") as file:
        exclude_list = [line.strip() for line in file.readlines()]
    module_types = extract_module_types(workbook_path, module_types_file, exclude_list)
    data_type_vids = process_sheets(workbook_path, module_types, exclude_list)
    summary_data = save_results(data_type_vids, results_dir, summary_csv_file)
    prs = Presentation(template_pptx)
    create_2nd_summary_slide(prs, summary_data)
    prs.save(template_pptx)
    extract_data_and_generate_ppt_custom(template_pptx, workbook_path, exclude_list, module_types)
    
def main():
    generate_vid_summary()



if __name__ == "__main__":
    main()