from pptx import Presentation
from pptx.util import Inches, Pt
# from pptx.enum.shapes import MSO_SHAPE
from pptx.dml.color import RGBColor
from datetime import datetime
import os


with open("config.txt", "r") as f:
    lines = f.readlines()
    prior_sw = ""
    target_sw = ""
    customer = ""
    platform = ""
    tool_type = ""
    for line in lines:
        if line.startswith("prior_sw="):
            prior_sw = line.split("=")[1].strip()
        elif line.startswith("target_sw="):
            target_sw = line.split("=")[1].strip()
        elif line.startswith("customer="):
            customer = line.split("=")[1].strip()
        elif line.startswith("platform="):
            platform = line.split("=")[1].strip()
        elif line.startswith("tool_type="):
            tool_type = line.split("=")[1].strip()
    if not customer:
        customer = ""
    if not platform:
        platform = ""
    if not tool_type:
        tool_type = ""
    if(prior_sw and  target_sw):
        title_text = f"{customer} {platform} {tool_type} Software Upgrade from {prior_sw} to {target_sw}"
    else:
        title_text = "Software Upgrade Report"

results_dir = "./results/vid_summary_docs"
template_pptx = "template.pptx"
if not os.path.exists(results_dir):
    os.makedirs(results_dir)
output_pptx = os.path.join(results_dir, "VID_Summary_Table.pptx")
prs = Presentation(template_pptx)
slide = prs.slides[0]

left_margin = Inches(1)
top_margin = Inches(2)
width = Inches(8)
height = Inches(2)

title_box = slide.shapes.add_textbox(left_margin, top_margin, width, height)
title_frame = title_box.text_frame
title_frame.word_wrap = True
p = title_frame.paragraphs[0]
run = p.add_run()
run.text = title_text
font = run.font
font.size = Pt(36)
font.bold = False
font.name = 'Georgia'
font.color.rgb = RGBColor(28, 28, 44)  

footer1 = slide.shapes.add_textbox(Inches(0.7), Inches(5.8), Inches(3), Inches(0.5))
footer_frame1 = footer1.text_frame
footer_p1 = footer_frame1.paragraphs[0]
footer_run1 = footer_p1.add_run()
footer_run1.text = "Delta Report"
footer_font1 = footer_run1.font
footer_font1.size = Pt(16)
footer_font1.name = 'Georgia'
footer_font1.color.rgb = RGBColor(102, 115, 130)

footer2 = slide.shapes.add_textbox(Inches(0.7), Inches(6.1), Inches(3), Inches(0.5))
footer_frame2 = footer2.text_frame
footer_p2 = footer_frame2.paragraphs[0]
footer_run2 = footer_p2.add_run()
footer_run2.text = datetime.now().strftime("%b-%Y")
footer_font2 = footer_run2.font
footer_font2.size = Pt(16)
footer_font2.name = 'Georgia'
footer_font2.color.rgb = RGBColor(102, 115, 130)

prs.save(output_pptx)