import os
import openpyxl
from openpyxl import load_workbook
from openpyxl import Workbook
from pptx import Presentation
from pptx.util import Pt, Inches
from pptx.dml.color import RGBColor
from openpyxl.cell import Cell
# from pptx.oxml.ns import qn
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls
from openpyxl.styles import PatternFill, Font
import csv
import sys


def get_software_versions(config_file="config.txt"):
    prior_sw = ""
    target_sw = ""
    with open(config_file, "r") as file:
        for line in file:
            if line.startswith("prior_sw="):
                prior_sw = line.split("=", 1)[1].strip()
            elif line.startswith("target_sw="):
                target_sw = line.split("=", 1)[1].strip()
    return prior_sw, target_sw

def extract_title(sheet):
  
   first_col = sheet.cell(row=1, column=1).value
   fifth_col = sheet.cell(row=1, column=5).value
   if fifth_col:
       
       if "Return to" in fifth_col:
           fifth_col = fifth_col.replace("Return to ", "").strip()
       
       if "For" in fifth_col:
           fifth_col = fifth_col.split("For")[0].strip()
   return f"{first_col} {fifth_col}"




def extract_csv_data(csv_file):
   data_by_type = {}

   with open(csv_file, mode='r', newline='', encoding='utf-8') as file:
       reader = csv.reader(file)
       for row in reader:
           data_type = row[1].strip()
           name = row[2].strip()
           change_type = row[4].strip()
           if change_type == 'modified': change_type = '<>'
           elif change_type == 'removed': change_type = '+ -'
           elif change_type == 'added': change_type = '- +'
           pr = row[5].strip()
           if not pr or not pr.startswith('PR'):
               continue
           if data_type not in data_by_type:
               data_by_type[data_type] = []

           
           data_by_type[data_type].append({
               'name': name,
               'change_type': change_type,
               'pr': pr
           })

   return data_by_type


def set_table_style(table, style_id):
   tbl = table._graphic_frame._element.xpath(".//a:tbl")[0]  
   tblStyle = tbl.xpath(".//a:tblStyle")  
   if tblStyle:
       
       tblStyle[0].set("val", style_id)
   else:
       
       new_style = parse_xml(f'<a:tblStyle val="{style_id}" {nsdecls("a")}/>')
       tbl.insert(0, new_style)  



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
               paragraph.font.size = Pt(10)
               paragraph.font.color.rgb = text_color


def add_border_to_cell(cell, border_color="000000"):
   tc = cell._tc
   border_xml = f"""
<a:tcPr {nsdecls('a')}>
<a:lnL w="12700"><a:solidFill><a:srgbClr val="{border_color}"/></a:solidFill></a:lnL>
<a:lnR w="12700"><a:solidFill><a:srgbClr val="{border_color}"/></a:solidFill></a:lnR>
<a:lnT w="12700"><a:solidFill><a:srgbClr val="{border_color}"/></a:solidFill></a:lnT>
<a:lnB w="12700"><a:solidFill><a:srgbClr val="{border_color}"/></a:solidFill></a:lnB>
</a:tcPr>
   """
   new_tcPr = parse_xml(border_xml)
   tc.append(new_tcPr)


def add_border_to_cell(cell):
   tc = cell._tc
   border_xml = (
       f'<a:lnL w="12700"><a:solidFill><a:srgbClr val="000000"/></a:solidFill></a:lnL>'
       f'<a:lnR w="12700"><a:solidFill><a:srgbClr val="000000"/></a:solidFill></a:lnR>'
       f'<a:lnT w="12700"><a:solidFill><a:srgbClr val="000000"/></a:solidFill></a:lnT>'
       f'<a:lnB w="12700"><a:solidFill><a:srgbClr val="000000"/></a:solidFill></a:lnB>'
   )
 
   new_border = parse_xml(f'<a:tcPr {nsdecls("a")}>{border_xml}</a:tcPr>')
   tc.append(new_border)



def create_slide(prs, title, headers, data_rows, section):
   slide_layout = prs.slide_layouts[5]  
   slide = prs.slides.add_slide(slide_layout)
   
   title_placeholder = slide.shapes.title or slide.shapes.add_textbox(Inches(0.3), Inches(0), Inches(9), Inches(0.2))
   title_placeholder.text = title
   title_placeholder.text_frame.paragraphs[0].font.size = Pt(28)
   
   slide_width = prs.slide_width.inches
   table_width = slide_width - 0.3  
   rows = len(data_rows) + 1  
   cols = len(headers)
   
   table = slide.shapes.add_table(rows, cols, Inches(0.15), Inches(0.78), Inches(table_width), Inches(5)).table
   apply_custom_table_formatting(table)
   
   if section:
        col_widths = [
            table_width * 0.35,  
            table_width * 0.18,  
            table_width * 0.18,  
            table_width * 0.05,  
            table_width * 0.12,   
            table_width * 0.12,  
        ]
   else:
        col_widths = [
        table_width * 0.40,  
        table_width * 0.20,  
        table_width * 0.20,  
        table_width * 0.05,  
        table_width * 0.15,   
        # table_width * 0.15,  
        ]

   
   for col_idx, header in enumerate(headers):
       table.cell(0, col_idx).text = header
       table.cell(0, col_idx).text_frame.paragraphs[0].font.size = Pt(10)
       table.cell(0, col_idx).text_frame.paragraphs[0].font.bold = True
       table.columns[col_idx].width = Inches(col_widths[col_idx])  

   
   for row_idx, row_data in enumerate(data_rows, start=1):
       # Only iterate through columns that exist in both the table and the row data
       for col_idx, cell_data in enumerate(row_data[:len(headers)]):
           
           if isinstance(cell_data, Cell):
               value = cell_data.value if cell_data.value is not None else ""
               font_color = cell_data.font.color.rgb if cell_data.font.color else None
               bg_color = cell_data.fill.fgColor.rgb if cell_data.fill.fgColor else None
            
           else:
               value = cell_data if cell_data is not None else ""  
               font_color = None
               bg_color = None
           
           cell = table.cell(row_idx, col_idx)
           cell.text = str(value).strip()  
           
           for paragraph in cell.text_frame.paragraphs:
               for run in paragraph.runs:
                   run.font.size = Pt(10)
           
           if col_idx == 4 and value:  
               pr_numbers = [pr.strip() for pr in value.split(',')]
               
               p = cell.text_frame.paragraphs[0]
               p.clear()  
               
               for i, pr_number in enumerate(pr_numbers):
                   run = p.add_run()
                   run.text = pr_number
                   
                   link = f"https://iplmprd.fremont.lamrc.net/3dspace/goto/o/LRC+Problem+Report/{pr_number}/"
                   run.hyperlink.address = link
                   
                   run.font.size = Pt(10)
                   
                   if i < len(pr_numbers) - 1:
                       run = p.add_run()
                       run.text = ', '
                       run.font.size = Pt(10)

           if font_color is not None:
                
                if isinstance(font_color, RGBColor):
                    font_color = font_color.rgb
                
                if isinstance(font_color, str):
                    
                    if len(font_color) == 8:
                        font_color = font_color[2:]  
                    
                    if len(font_color) == 6:
                        try:
                            cell.text_frame.paragraphs[0].font.color.rgb = RGBColor.from_string(font_color)
                        except ValueError:
                            print(f"Invalid font_color: {font_color}")  
                    else:
                        print(f"Skipping invalid or empty font_color: {font_color}")
                else:
                    print(f"Skipping non-string font_color: {font_color}")
           else:
                cell.text_frame.paragraphs[0].font.color.rgb = RGBColor.from_string("000000")
           if bg_color is not None:
                if isinstance(bg_color, RGBColor):
                    bg_color = bg_color.rgb
                if isinstance(bg_color, str):
                    if len(bg_color) == 8:
                        bg_color = bg_color[2:] 
                    if bg_color == "000000":
                        bg_color = "FFFFFF"  
                    if len(bg_color) == 6:
                        try:
                            cell.fill.solid()
                            cell.fill.fore_color.rgb = RGBColor.from_string(bg_color)
                        except ValueError:
                            print(f"Invalid bg_color: {bg_color}")  
                    else:
                        print(f"Skipping invalid or empty bg_color: {bg_color}")
           else:
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor.from_string("FFFFFF")
           
    

def create_summary_slide(prs, summary_data):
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
    table.columns[1].width = Inches(1.5)
    table.columns[2].width = Inches(1.5)
    table.columns[3].width = Inches(1.5)
    table.columns[4].width = Inches(2.5)

    table.cell(0, 0).text = 'Name'
    table.cell(0, 1).text = 'Changed'
    table.cell(0, 2).text = 'Removed'
    table.cell(0, 3).text = 'Added'
    table.cell(0, 4).text = 'Comments'

    for i, row_data in enumerate(summary_data, start=1):
        table.cell(i, 0).text = row_data['name']
        table.cell(i, 1).text = str(row_data['changed'])
        table.cell(i, 2).text = str(row_data['removed'])
        table.cell(i, 3).text = str(row_data['added'])
        table.cell(i, 4).text = row_data['comments']


def extract_data_and_generate_ppt(template_pptx, excel_file, exclude_list, prior_sw, target_sw):
   
   prs = Presentation(template_pptx)
   wb = load_workbook(excel_file)
   data_types = ['ecid','svid','rcpvars','alid','ceid','dvval']

   for sheet_name in wb.sheetnames:
       if sheet_name not in exclude_list:
           print(f"Processing {sheet_name}...")
           sheet = wb[sheet_name]
           title = extract_title(sheet)
           section = False
           svidSection = False
           alidSection = False
           headers = ["Parameter", prior_sw, target_sw, "Change Type", "PR"]
           sheet_data_type = title.split(' ')[0].lower() 
           if sheet_data_type in data_types:
               headers = ["Parameter", prior_sw, target_sw, "Change Type", "PR", "Modules"]
               section = True
               if sheet_data_type == 'svid':
                  svidSection = True
               if sheet_data_type == 'alid':
                  alidSection = True
           data_rows = []
           for row in sheet.iter_rows(min_row=8, max_col=5, values_only=False):
               data_row = []
               for cell in row:
                   data_row.append(cell)
            #    data_rows.append(data_row)
               exclude_terms = ['ECATDevice_', 'ExpirationDate', 'EthernetAddress', 'FabHostIPAddress', 'UniqueID', 'ImageVersion']
               should_exclude = 'ConfigOption' in title and any(term in data_row[0].value for term in exclude_terms)
               
               if not should_exclude:
                   data_rows.append(data_row) 
           with open("config.txt", "r") as config_file:
               exclude_added_vids = False
               for line in config_file:
                   if line.startswith("exclude_added_vids="):
                       exclude_added_vids = line.split("=", 1)[1].strip().lower() == "true"
                       break

           if exclude_added_vids:
            if ("ConfigOption" not in title) and ("ConfigVariables" not in title):
                    data_rows = [
                        row for row in data_rows
                        if (row[3].value != "- +")
                    ]    

           if not data_rows:
                continue
           add_section_title_slide(prs, title)

           if sheet_data_type in data_types:
                chunk_size = 10
                if svidSection:
                    chunk_size = 8
                elif alidSection:
                    chunk_size = 9
           elif sheet_data_type == 'allrcpvars':
                chunk_size = 9
           else:
                chunk_size = 20

           for i in range(0, len(data_rows), chunk_size):
               chunk = data_rows[i:i+chunk_size] 
               create_slide(prs, title, headers, chunk, section)

   reportDoc = 'DeltaReport.pptx'
   prs.save(reportDoc)
   print(f"PowerPoint file {reportDoc} has been created.")

def strip_module_name(vid, module_types):
    for module_type in module_types:
        if vid.startswith(module_type):
            return vid[len(module_type):], module_type
    return vid, ""

RESULTS_DIR = "./results/vid_summary_docs"
TABLES_DIR = "./results/vid_summary_docs/tables"
MODULE_TYPES_FILE = os.path.join(RESULTS_DIR, "module_types.txt")

os.makedirs(TABLES_DIR, exist_ok=True)


def extract_module_types():
    module_types = set()

    with open(MODULE_TYPES_FILE, "r") as f:
        for line in f:
            module_types.add(line.strip())
    return module_types

def add_section_title_slide(prs, section_title):
    slide_layout = prs.slide_layouts[4]  
    slide = prs.slides.add_slide(slide_layout)
    title = slide.shapes.title
    title.text = section_title.split(' ')[0].upper()
    title.text_frame.paragraphs[0].font.size = Pt(55)
    title.text_frame.paragraphs[0].font.bold = True
    subtitle = slide.placeholders[1]
    subtitle.text = section_title.split(' ')[1].upper()
    subtitle.text_frame.paragraphs[0].font.size = Pt(28)
    subtitle.text_frame.paragraphs[0].font.bold = True

def extract_data_and_generate_ppt_with_csv(template_pptx, excel_file, exclude_list, csv_file, prior_sw, target_sw):
   
   csv_data = extract_csv_data(csv_file)
   module_types = extract_module_types()

   data_types = ['ecid','svid','rcpvars','alid','ceid','dvval']
   
   prs = Presentation(template_pptx)
   xls_filename = os.path.join(TABLES_DIR, f"filtered_mapped_occ.xlsx")
   xls_filename_root = "filtered_mapped_occ.xlsx"
   new_wb = Workbook()
  
   wb = load_workbook(excel_file)
   sheet_count = 0

   for sheet_name in wb.sheetnames:
       if sheet_name not in exclude_list:
           print(f"Processing {sheet_name}...")
           sheet = wb[sheet_name]
           title = extract_title(sheet)
           sheet_count +=1
           section = False
           svidSection = False
           alidSection = False
           

           headers = ["Parameter", prior_sw, target_sw, "Change Type", "PR"]
          
           sheet_data_type = title.split(' ')[0].lower() 
           if sheet_data_type in data_types:
               headers = ["Parameter", prior_sw, target_sw, "Change Type", "PR", "Modules"]
               section = True
               if sheet_data_type == 'svid':
                  svidSection = True
               if sheet_data_type == 'alid':
                  alidSection = True

           data_rows = []

           for row in sheet.iter_rows(min_row=8, max_col=5, values_only=False):
               data_row = []
               for cell in row:
                   data_row.append(cell)
               
               if data_row[0].value is None:
                   continue
                   
               if data_row[0].value.startswith("'"):
                    split_name = data_row[0].value.split("'")[1]
                    temp_name, module_type = strip_module_name(split_name, module_types)
                    stripped_name = temp_name + data_row[0].value.split(temp_name)[1]

               else:
                   stripped_name, module_type = strip_module_name(data_row[0].value, module_types)
               stripped_name, module_type2 = strip_module_name(stripped_name, module_types)
               stripped_name = stripped_name.strip()

               if sheet_data_type in data_types:
                    duplicate_found = False
                    for existing_row in data_rows:
                        if existing_row[0].value is None:
                            continue
                            
                        if existing_row[0].value.startswith("'"):
                                split_name = existing_row[0].value.split("'")[1]
                                temp_name,_ = strip_module_name(split_name, module_types)
                                stripped_existing_name = temp_name + existing_row[0].value.split(temp_name)[1]
                        else:
                            stripped_existing_name,_ = strip_module_name(existing_row[0].value, module_types)
                        stripped_existing_name,_ = strip_module_name(stripped_existing_name, module_types)
                        stripped_existing_name = stripped_existing_name.strip()
                        if stripped_name == stripped_existing_name:
                            if existing_row[5]:
                                existing_row[5] += f", {module_type}"
                            else:
                                existing_row.append(module_type)
                            print(f"Updated duplicate row for {sheet_data_type}: {stripped_name} with module type {module_type}")
                            duplicate_found = True
                            break
                    if duplicate_found:
                     continue
                    else:
                        data_row.append(module_type)
               exclude_terms = ['ECATDevice_', 'ExpirationDate', 'EthernetAddress', 'FabHostIPAddress', 'UniqueID', 'ImageVersion']
               should_exclude = 'ConfigOption' in title and any(term in data_row[0].value for term in exclude_terms)
               
               if not should_exclude:
                   data_rows.append(data_row)
           filtered_rows = [
                    row for row in data_rows
                    if not ((row[1].value in ["''", "", None]) and (row[2].value in ["''", "", None]))
                ]
           if not filtered_rows:
               continue  
           if sheet_data_type in csv_data:
            for row in filtered_rows:
                excel_name = row[0].value
                if '>' in excel_name:
                    parts = excel_name.split('>')
                    if len(parts) > 2:
                        excel_name = parts[1].strip()
                    else:
                        excel_name = parts[0].strip()
                if excel_name.startswith("'") and excel_name.endswith("'"):
                    excel_name = excel_name.strip("'")

                for csv_entry in csv_data[sheet_data_type]:
                    if csv_entry['name'] in excel_name or csv_entry['name'] == excel_name:
                        if not row[4].value or row[4].value.strip() == "":
                            row[4].value = ', '.join(csv_entry['pr'].split())
                        break
           
           new_sheet = new_wb.create_sheet(title=f"{sheet_data_type}_{sheet_count}")
           new_sheet.cell(row=1, column=1, value=title)
           for col_index, header in enumerate(headers, start=1):
                new_sheet.cell(row=2, column=col_index, value=header)

           for row_index, row in enumerate(filtered_rows, start=3):
                for col_index, cell in enumerate(row, start=1):
                    try:
                        cell_value = cell.value
                    except AttributeError:
                        cell_value = cell
                    new_cell = new_sheet.cell(row=row_index, column=col_index, value=cell_value)
                    try:
                        if cell.fill:
                            bg_color = cell.fill.start_color.rgb
                            if len(bg_color) == 8:
                                bg_color = bg_color[2:]  
                            if bg_color == "000000" or bg_color == "00000000":
                                bg_color = "FFFFFF"
                            new_cell.fill = PatternFill(
                                fill_type=cell.fill.fill_type,
                                start_color=bg_color,
                                end_color=bg_color
                            )
                    except AttributeError:
                        pass
                    try:
                        if cell.font:
                            new_cell.font = Font(
                                name=cell.font.name,
                                size=cell.font.size,
                                bold=cell.font.bold,
                                italic=cell.font.italic,
                                vertAlign=cell.font.vertAlign,
                                underline=cell.font.underline,
                                strike=cell.font.strike,
                                color=cell.font.color
                            )
                    except AttributeError:
                        pass

           for col in new_sheet.columns:
                max_length = 0
                column = col[0].column_letter
                for cell in col:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(cell.value)
                    except:
                        pass
                adjusted_width = (max_length + 2)
                new_sheet.column_dimensions[column].width = adjusted_width
           new_wb.save(xls_filename)
           new_wb.save(xls_filename_root)
           print(f"Data rows for {sheet_data_type} have been stored in {xls_filename}")
 

           with open("config.txt", "r") as config_file:
               exclude_added_vids = False
               for line in config_file:
                   if line.startswith("exclude_added_vids="):
                       exclude_added_vids = line.split("=", 1)[1].strip().lower() == "true"
                       break

           if exclude_added_vids:
               if ("ConfigOption" in title) or ("ConfigVariables" in title):
                   data_rows = filtered_rows
               else:
                   data_rows = [
                       row for row in filtered_rows
                       if (row[3].value != "- +")
                   ]
           else:
               data_rows = filtered_rows
            
           if not data_rows:
                continue
           add_section_title_slide(prs, title)

           if sheet_data_type in data_types:
                chunk_size = 10
                if svidSection:
                    chunk_size = 8
                elif alidSection:
                    chunk_size = 8
           elif sheet_data_type == 'allrcpvars':
                chunk_size = 9
           else:
                chunk_size = 20
           for i in range(0, len(data_rows), chunk_size):
               chunk = data_rows[i:i+chunk_size] 
               create_slide(prs, title, headers, chunk, section)
   reportDoc = 'DeltaReport.pptx'
   prs.save(reportDoc)
   print(f"PowerPoint file {reportDoc} has been created.")

def extract_data_and_generate_ppt_custom(template_pptx, excel_file, exclude_list, prior_sw, target_sw):


   data_types = ['ecid','svid','rcpvars','alid','ceid','dvval']
   prs = Presentation(template_pptx)
   wb = load_workbook(excel_file)

   for sheet_name in wb.sheetnames:
       if sheet_name not in exclude_list:
           print(f"Processing {sheet_name}...")
           sheet = wb[sheet_name]
           title = sheet.cell(row=1, column=1).value.strip()
           print(f"Title: {title}")
           section = False
           svidSection = False
           alidSection = False
           headers = ["Parameter", prior_sw, target_sw, "Change Type", "PR"]
           col_size = 5
          
           sheet_data_type = title.split(' ')[0].strip().lower()
           if sheet_data_type in data_types:
               headers = ["Parameter", prior_sw, target_sw, "Change Type", "PR", "Modules"]
               col_size = 6
               section = True
               if sheet_data_type == 'svid':
                  svidSection = True
               if sheet_data_type == 'alid':
                  alidSection = True

           data_rows = []

           for row in sheet.iter_rows(min_row=3, max_col=col_size, values_only=False):
               data_row = []
               for cell in row:
                   data_row.append(cell)
               if data_row[0].value is None:
                     continue
               split_name = data_row[0].value
               if data_row[0].value.startswith("'"):
                    split_name = data_row[0].value.split("'")[1]
            #    if split_name.startswith("PM10"):
            #         continue

               exclude_terms = ['ECATDevice_', 'ExpirationDate', 'EthernetAddress', 'FabHostIPAddress', 'UniqueID', 'ImageVersion']
               should_exclude = 'ConfigOption' in title and any(term in data_row[0].value for term in exclude_terms)
               
               if not should_exclude:
                   data_rows.append(data_row)
                   
           with open("config.txt", "r") as config_file:
               exclude_added_vids = False
               for line in config_file:
                   if line.startswith("exclude_added_vids="):
                       exclude_added_vids = line.split("=", 1)[1].strip().lower() == "true"
                       break

           if exclude_added_vids:
            if ("ConfigOption" not in title) and ("ConfigVariables" not in title):
                    data_rows = [
                        row for row in data_rows
                        if (row[3].value != "- +")
                    ]    

           if not data_rows:
                continue
           add_section_title_slide(prs, title)

           if sheet_data_type in data_types:
                chunk_size = 10
                if svidSection:
                    chunk_size = 8
                elif alidSection:
                    chunk_size = 9
           elif sheet_data_type == 'allrcpvars':
                chunk_size = 9
           else:
                chunk_size = 20

           for i in range(0, len(data_rows), chunk_size):
               chunk = data_rows[i:i+chunk_size] 
               create_slide(prs, title, headers, chunk, section)

   reportDoc = 'DeltaReport.pptx'
   prs.save(reportDoc)
   print(f"PowerPoint file {reportDoc} has been created.")

if __name__ == "__main__":
   exclude_file_path = r".\results\exclude_list.txt"
   csv_file=""
#    custom_excel_file=r".\filtered_mapped_occ.xlsx"
   custom_excel_file=""
   if not os.path.exists(exclude_file_path):
    print(f"Error: The file '{exclude_file_path}' does not exist. Exiting.")
    sys.exit()
   with open(exclude_file_path, "r", encoding="utf-8") as file:
       exclude_list = [line.strip() for line in file.readlines()]
   with open("config.txt", "r") as config_file:
        for line in config_file:
            if line.startswith("occ_mapped="):
                excel_file = line.split("=", 1)[1].strip()
                break
   with open("config.txt", "r") as config_file:
        for line in config_file:
            if line.startswith("summary_tables="):
                template_pptx = line.split("=", 1)[1].strip()
                break
   with open("config.txt", "r") as config_file:
        for line in config_file:
                if line.startswith("vid_diff="):
                    csv_file = line.split("=", 1)[1].strip()
                    break



   prior_sw, target_sw = get_software_versions()
   if (custom_excel_file): #use if you already ran extract_data_and_generate_ppt_with_csv and generated filtered_mapped_occ.xlsx but you modified it and need to recreate the .ppt delta report
    extract_data_and_generate_ppt_custom(template_pptx, custom_excel_file, exclude_list, prior_sw, target_sw)
   elif (csv_file): #default run, will combine data from vid diff .csv file and our output mapped from openai script (the most accurate solution)
    extract_data_and_generate_ppt_with_csv(template_pptx, excel_file, exclude_list, csv_file, prior_sw, target_sw)
   else: #use if you dont have a file from VID Diff app and only generating report based on the openai scripts.
    extract_data_and_generate_ppt(template_pptx, excel_file, exclude_list, prior_sw, target_sw)