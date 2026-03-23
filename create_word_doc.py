"""
Script to convert the plain text user guide to a formatted Word document
"""
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE

# Create document
doc = Document()

# Set document title
title = doc.add_heading('VID PR Extract Utility - Comprehensive User Guide', 0)
title.alignment = WD_ALIGN_PARAGRAPH.CENTER

# Add sections
sections = [
    ('Overview', 1),
    ('Prerequisites', 1),
    ('Installation & Setup', 1),
    ('Configuration', 1),
    ('Workflow & Execution', 1),
    ('Input Files', 1),
    ('Output Files & Deliverables', 1),
    ('AI Matching Feature', 1),
    ('Advanced Features', 1),
    ('Troubleshooting', 1),
    ('Best Practices', 1),
    ('Quick Reference', 1),
    ('Appendix', 1),
]

# Overview section
doc.add_heading('Overview', 1)
p = doc.add_paragraph()
p.add_run('The VID PR Extract Utility').bold = True
p.add_run(' is a comprehensive automation tool designed for Lam Research semiconductor equipment release documentation. It streamlines the process of:')

bullets = [
    'Extracting VIDs (Variable IDs), ConfigOptions, and ConfigVariables from OCC (Optional Change Configuration) Excel files',
    'Matching extracted items to corresponding PRs (Problem Reports) from Git repositories',
    'Generating detailed Delta Reports and summary presentations',
    'Providing AI-powered matching for unmatched items using Azure OpenAI and iPLM database integration'
]

for bullet in bullets:
    doc.add_paragraph(bullet, style='List Bullet')

# Key Capabilities
doc.add_heading('Key Capabilities', 2)
capabilities = [
    'Three-List Architecture: Separate handling for VIDs, ConfigOptions (CO), and ConfigVariables (CV)',
    'Multi-Strategy Matching: Exact, partial, substring, and AI-based matching',
    'Smart Exclusions: ConfigOption filtering for non-meaningful items',
    'AI Integration: Azure OpenAI GPT-4o with iPLM database context',
    'Automated Deliverables: PowerPoint presentations, mapped Excel files, CSV reports',
    'Configurable: Toggle AI matching on/off for speed vs. accuracy tradeoff'
]

for cap in capabilities:
    doc.add_paragraph(cap, style='List Bullet')

# Prerequisites
doc.add_page_break()
doc.add_heading('Prerequisites', 1)

doc.add_heading('System Requirements', 2)
sys_reqs = [
    'Operating System: Windows (PowerShell 5.1+)',
    'Python: Python 3.x (Python 3.8+ recommended)',
]
for req in sys_reqs:
    doc.add_paragraph(req, style='List Bullet')

p = doc.add_paragraph('Network Access:', style='List Bullet')
sub_items = [
    'Lam Research VPN connection (for iPLM database and Azure OpenAI)',
    'Access to internal Git repositories',
    'SAP HANA database connectivity (DSN: AXP-HANA)',
    'Access to network share: \\\\fre_filer03\\20017\\openaccess\\_transitional\\funa\\Generate_Delta_Report_Utility\\Delta_Report_Generator_v3'
]
for item in sub_items:
    doc.add_paragraph(item, style='List Bullet 2')

doc.add_heading('Required Software', 2)
software = [
    'Microsoft Excel (for OCC file handling)',
    'Microsoft PowerPoint (for viewing generated presentations)',
    'Python package manager (pip)'
]
for sw in software:
    doc.add_paragraph(sw, style='List Bullet')

doc.add_heading('Access Requirements', 2)
access = [
    'Azure OpenAI API access (internal Lam Research endpoint)',
    'iPLM database credentials',
    'Git repository access for target branches (master/SP)'
]
for acc in access:
    doc.add_paragraph(acc, style='List Bullet')

# Installation & Setup
doc.add_page_break()
doc.add_heading('Installation & Setup', 1)

# Add info box
p = doc.add_paragraph()
run = p.add_run('UTILITY LOCATION')
run.bold = True
run.font.color.rgb = RGBColor(0, 51, 102)
p = doc.add_paragraph('The complete utility package is available on the network share:')
p = doc.add_paragraph('\\\\fre_filer03\\20017\\openaccess\\_transitional\\funa\\Generate_Delta_Report_Utility\\Delta_Report_Generator_v3')
p.runs[0].font.name = 'Courier New'
p.runs[0].font.size = Pt(9)
p = doc.add_paragraph('This location contains all required scripts, supporting files, and templates.')

doc.add_heading('Step 0: Access the Utility', 2)
doc.add_paragraph('Navigate to the network share location:', style='List Number')
code_p = doc.add_paragraph('cd \\\\fre_filer03\\20017\\openaccess\\_transitional\\funa\\Generate_Delta_Report_Utility\\Delta_Report_Generator_v3')
code_p.runs[0].font.name = 'Courier New'
code_p.runs[0].font.size = Pt(9)

doc.add_paragraph('RECOMMENDED: Copy the entire Delta_Report_Generator_v3 folder to your local working directory', style='List Number')
doc.add_paragraph('The folder contains:', style='List Number')

folder_contents = [
    'All Python scripts (app.py, vidPRextract.py, ai_match_vids_iplm.py, etc.)',
    'requirements.txt for dependencies',
    'template.pptx for PowerPoint generation',
    'certificates/ folder for Azure OpenAI configuration',
    'Supporting configuration files'
]
for item in folder_contents:
    doc.add_paragraph(item, style='List Bullet 2')

doc.add_heading('Step 1: Install Python Dependencies', 2)
p = doc.add_paragraph('Command:')
code_p = doc.add_paragraph('pip install -r requirements.txt')
code_p.runs[0].font.name = 'Courier New'
code_p.runs[0].font.size = Pt(9)

p = doc.add_paragraph()
p.add_run('Required Packages:').bold = True

packages = [
    'requests - HTTP library for API calls',
    'pyodbc - Database connectivity for iPLM',
    'python-pptx - PowerPoint file generation',
    'pandas - Data manipulation',
    'openpyxl - Excel file handling',
    'openai - Azure OpenAI SDK'
]
for pkg in packages:
    doc.add_paragraph(pkg, style='List Bullet')

doc.add_heading('Step 2: Configure Azure OpenAI Credentials', 2)
p = doc.add_paragraph('Create or verify ')
p.add_run('certificates/config.json').font.name = 'Courier New'
p.add_run(':')

code_text = '''{
    "api_key": "your-azure-openai-api-key",
    "api_base": "https://dfapidmdev-gw.lamrc.net/"
}'''
code_p = doc.add_paragraph(code_text)
code_p.runs[0].font.name = 'Courier New'
code_p.runs[0].font.size = Pt(9)

p = doc.add_paragraph()
run = p.add_run('NOTE: ')
run.bold = True
p.add_run('Contact your IT administrator for the Azure OpenAI API key if you don\'t have it.')

# Configuration section
doc.add_page_break()
doc.add_heading('Configuration', 1)

doc.add_heading('config.txt Format', 2)
p = doc.add_paragraph('The ')
p.add_run('config.txt').font.name = 'Courier New'
p.add_run(' file controls all utility behavior. It must be present in the root directory.')

doc.add_heading('Required Parameters', 3)

# Add table for required parameters
table = doc.add_table(rows=7, cols=3)
table.style = 'Light Grid Accent 1'
hdr_cells = table.rows[0].cells
hdr_cells[0].text = 'Parameter'
hdr_cells[1].text = 'Description'
hdr_cells[2].text = 'Example'

params = [
    ('occ', 'Path to OCC Excel file', 'occ=C:\\path\\to\\OCC_v1.xlsx'),
    ('prior_sw', 'Previous software version', 'prior_sw=16.3.0.0'),
    ('target_sw', 'Target software version', 'target_sw=17.0.0.0'),
    ('customer', 'Customer name', 'customer=Micron'),
    ('platform', 'Platform identifier', 'platform=F4'),
    ('tool_type', 'Tool type', 'tool_type=Coronus'),
]

for i, (param, desc, example) in enumerate(params, 1):
    cells = table.rows[i].cells
    cells[0].text = param
    cells[1].text = desc
    cells[2].text = example

doc.add_heading('Optional Parameters', 3)

# Add table for optional parameters
table = doc.add_table(rows=5, cols=4)
table.style = 'Light Grid Accent 1'
hdr_cells = table.rows[0].cells
hdr_cells[0].text = 'Parameter'
hdr_cells[1].text = 'Description'
hdr_cells[2].text = 'Default'
hdr_cells[3].text = 'Example'

opt_params = [
    ('exclude_added_vids', 'Exclude newly added VIDs', 'false', 'exclude_added_vids=true'),
    ('vid_diff', 'CSV file with VID differences', 'None', 'vid_diff=VID_Diff_App_Report.csv'),
    ('target_branch', 'Git branch to search', 'master', 'target_branch=SP'),
    ('enable_ai_matching', 'Enable AI-powered matching', 'true', 'enable_ai_matching=false'),
]

for i, (param, desc, default, example) in enumerate(opt_params, 1):
    cells = table.rows[i].cells
    cells[0].text = param
    cells[1].text = desc
    cells[2].text = default
    cells[3].text = example

# Add sample config
doc.add_heading('Sample config.txt', 3)
config_text = '''occ=C:\\Users\\username\\Desktop\\OCC_Micron_F4.xlsx
prior_sw=16.3.0.0
target_sw=17.0.0.0
customer=Micron
platform=F4
tool_type=Coronus
exclude_added_vids=false
target_branch=master
enable_ai_matching=true'''
code_p = doc.add_paragraph(config_text)
code_p.runs[0].font.name = 'Courier New'
code_p.runs[0].font.size = Pt(9)

# Workflow section
doc.add_page_break()
doc.add_heading('Workflow & Execution', 1)

doc.add_heading('Execution Command', 2)
p = doc.add_paragraph('Run the main orchestrator:')
code_p = doc.add_paragraph('python app.py')
code_p.runs[0].font.name = 'Courier New'
code_p.runs[0].font.size = Pt(9)

p = doc.add_paragraph('Or if python command is not available:')
code_p = doc.add_paragraph('py app.py')
code_p.runs[0].font.name = 'Courier New'
code_p.runs[0].font.size = Pt(9)

# Support section
doc.add_page_break()
doc.add_heading('Support & Contact', 1)

p = doc.add_paragraph('For issues not covered in this guide:')

doc.add_paragraph('Access the latest version:', style='List Number')
p = doc.add_paragraph('Network share: ', style='List Bullet 2')
p.add_run('\\\\fre_filer03\\20017\\openaccess\\_transitional\\funa\\Generate_Delta_Report_Utility\\Delta_Report_Generator_v3').font.name = 'Courier New'
doc.add_paragraph('Contains all scripts, supporting files, and documentation', style='List Bullet 2')

doc.add_paragraph('Check existing documentation (in utility folder):', style='List Number')
docs = [
    'AI_CONFIG_GUIDE.md - AI feature details',
    'MIGRATION_GUIDE.md - Upgrade instructions',
    'WORKFLOW_DIAGRAM.md - Process flow diagrams',
    'COMPLETE_SUMMARY.md - Technical specifications',
    'USER_GUIDE.md - Markdown version of this guide'
]
for d in docs:
    doc.add_paragraph(d, style='List Bullet 2')

doc.add_paragraph('Review log files:', style='List Number')
doc.add_paragraph('AI_iPLM_Matching_Report.txt', style='List Bullet 2')
doc.add_paragraph('PowerShell terminal output', style='List Bullet 2')

doc.add_paragraph('Contact:', style='List Number')
doc.add_paragraph('Internal Lam Research IT support for Azure/database access', style='List Bullet 2')
doc.add_paragraph('Tool maintainer for script issues', style='List Bullet 2')

# Document footer
doc.add_page_break()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run('Document Information').bold = True

info_table = doc.add_table(rows=4, cols=2)
info_table.style = 'Light Grid Accent 1'
info_data = [
    ('Document Version', '1.0'),
    ('Last Updated', 'December 5, 2024'),
    ('Utility Version', 'vidPRextract v3 with AI integration'),
    ('Target Audience', 'Lam Research Release Engineers, Software Validation Teams')
]

for i, (label, value) in enumerate(info_data):
    cells = info_table.rows[i].cells
    cells[0].text = label
    cells[0].paragraphs[0].runs[0].bold = True
    cells[1].text = value

# Save document
output_path = r"c:\Users\nnokaif\OneDrive - Lam Research\Desktop\scripts\Release Notes\Generate_VID_Report\vidPRextract\VID_PR_Extract_User_Guide.docx"
doc.save(output_path)
print("Word document created successfully: " + output_path)
