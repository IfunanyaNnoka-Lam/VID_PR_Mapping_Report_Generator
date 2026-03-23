import csv
import json
import pyodbc
import re
import time
from collections import defaultdict
from openai import AzureOpenAI
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill

def get_openai_client():
    config_path = './certificates/config.json'
    with open(config_path, 'r') as f:
        config = json.load(f)
    
    openai_config = config.get('openai', {})
    api_key = openai_config.get('api_key')
    api_base = openai_config.get('api_base')
    
    if not api_key:
        raise ValueError("OpenAI API key not found in config.json")
    if not api_base:
        raise ValueError("OpenAI api_base not found in config.json")
    
    return AzureOpenAI(
        api_key=api_key,
        api_version="2024-02-01",
        azure_endpoint=api_base
    )

def get_pr_details_from_iplm(pr_number):
    try:
        conn_str = "Driver={HDBODBC};SERVERNODE=pdtcaxphsa01:30015;DSN=AXP-HANA;"
        sql = f"""SELECT 
            PROBLEM_REPORT.NAME, 
            PROBLEM_REPORT.TITLE, 
            PROBLEM_REPORT.PROBLEM_DESCRIPTION,
            PROBLEM_REPORT.SUGGESTED_SOLUTION,
            PROBLEM_REPORT.PRIMARY_PRODUCT_AFFECTED_NAME 
        FROM _SYS_BIC.PROBLEM_REPORT PROBLEM_REPORT 
        WHERE PROBLEM_REPORT.NAME = '{pr_number}'"""
        
        with pyodbc.connect(conn_str) as conn:
            cursor = conn.cursor()
            cursor.execute(sql)
            row = cursor.fetchone()
            
            if row:
                return {
                    'name': row[0],
                    'title': row[1] or '',
                    'description': row[2] or '',
                    'solution': row[3] or '',
                    'product': row[4] or ''
                }
    except Exception as e:
        print(f"  Warning: Could not fetch iPLM data for {pr_number}: {e}")
    
    return None

def get_vids_from_pr_checkin(pr_number):
    try:
        conn_str = "Driver={HDBODBC};SERVERNODE=pdtcaxphsa01:30015;DSN=AXP-HANA;"
        sql = f"""SELECT 
            ZT_IPLM_DISCUSSION.DISCUSSION_TITLE, 
            ZT_IPLM_DISCUSSION.DISCUSSION_ID 
        FROM IPLM_IN.ZT_IPLM_DISCUSSION ZT_IPLM_DISCUSSION 
        WHERE ZT_IPLM_DISCUSSION.OBJECT_NAME LIKE '{pr_number}'"""
        
        with pyodbc.connect(conn_str) as conn:
            cursor = conn.cursor()
            cursor.execute(sql)
            rows = cursor.fetchall()
            
            vids_mentioned = []
            for row in rows:
                discussion = row[0] or ''
                potential_vids = re.findall(r'\b[A-Z][a-zA-Z0-9_]+(?:VID|Variable|Config|Setting|Parameter|Value)\b', discussion)
                vids_mentioned.extend(potential_vids)
            
            return list(set(vids_mentioned))
    except Exception as e:
        print(f"  Warning: Could not fetch checkin data for {pr_number}: {e}")
    
    return []

def create_enhanced_prompt(unmatched_vid, similar_vids, pr_to_vids, all_prs, pr_details_cache):
    prompt = f"""You are an expert at matching Variable IDs (VIDs) to Problem Reports (PRs) in Lam 2300 software (semiconductor manufacturing).

Task: Suggest the most likely PR(s) for the following unmatched VID: "{unmatched_vid}"

VID Analysis:
- Name pattern suggests: {analyze_vid_name(unmatched_vid)}

Context from similar VIDs that were successfully matched:
"""
    
    if similar_vids:
        for matched_vid, match, pr, similarity in similar_vids[:5]:
            prompt += f"\n- VID: {matched_vid} → Matched as: {match} → PR(s): {pr} (Similarity: {similarity:.2%})"
            
            pr_nums = re.findall(r'PR-\d+(?:-\d+)?', pr)
            for pr_num in pr_nums[:2]:
                if pr_num in pr_details_cache:
                    details = pr_details_cache[pr_num]
                    prompt += f"\n  {pr_num} Title: {details.get('title', 'N/A')[:100]}"
    else:
        prompt += "\n(No similar VIDs found)"
    
    prompt += f"""

Available PRs with details:
"""

    pr_counts = defaultdict(int)
    for pr_list in pr_to_vids.values():
        for pr in re.findall(r'PR-\d+(?:-\d+)?', str(pr_list)):
            pr_counts[pr] += 1
    
    top_prs = sorted(pr_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    for pr, count in top_prs:
        vids = pr_to_vids[pr][:2]
        prompt += f"\n- {pr} (used by {count} VIDs: {', '.join(vids)})"
        
        if pr in pr_details_cache:
            details = pr_details_cache[pr]
            prompt += f"\n  Title: {details.get('title', 'N/A')[:150]}"
            prompt += f"\n  Product: {details.get('product', 'N/A')}"
    
    prompt += f"""

Instructions:
1. Analyze the VID name "{unmatched_vid}" for keywords and patterns
2. Compare with similar successfully-matched VIDs
3. Review PR titles and descriptions for relevance
4. Consider what component or functionality this VID controls
5. Suggest the most likely PR(s) with confidence level

Respond in JSON format:
{{
    "suggested_pr": "PR-XXXXX",  // Most likely PR or comma-separated if multiple
    "confidence": 75,  // 0-100%
    "reasoning": "Detailed explanation",
    "alternative_prs": ["PR-YYYYY"],  // Other possibilities
    "vid_category": "e.g., RF, Temperature, Pressure, etc."
}}

If confidence is below 40%, set suggested_pr to null.
"""
    
    return prompt

def analyze_vid_name(vid_name):

    categories = {
        'RF': ['RF', 'Frequency', 'Power', 'Bias', 'Generator'],
        'Temperature': ['Temp', 'Temperature', 'Heat', 'Cool', 'Thermal'],
        'Pressure': ['Pressure', 'Vacuum', 'Pump', 'Throttle'],
        'Gas': ['Gas', 'Flow', 'MFC', 'Mass', 'Sccm'],
        'Chamber': ['Chamber', 'Module', 'Station', 'Transfer'],
        'Wafer': ['Wafer', 'Substrate', 'Chuck', 'ESC'],
        'Process': ['Process', 'Recipe', 'Step', 'Sequence'],
        'Config': ['Config', 'Setting', 'Option', 'Variable'],
        'Alarm': ['Alarm', 'Error', 'Warning', 'Limit'],
        'Control': ['Control', 'Enable', 'Disable', 'Mode']
    }
    
    detected = []
    for category, keywords in categories.items():
        if any(keyword.lower() in vid_name.lower() for keyword in keywords):
            detected.append(category)
    
    return ', '.join(detected) if detected else 'Unknown'

def write_pr_details_to_excel(all_prs, pr_details_cache, matched, output_file):
    """
    Write PR numbers, titles, descriptions, and mapped data types to an Excel file
    
    Args:
        all_prs: Set of all PR numbers
        pr_details_cache: Dict mapping PR numbers to their details
        matched: Dict mapping VID names to (match_type, pr_name) or (match_type, pr_name, data_type)
        output_file: Output Excel file path
    """
    print(f"\nWriting PR details to Excel: {output_file}")
    
    # Build PR to data types mapping
    pr_to_data_types = {}
    for vid_name, match_data in matched.items():
        # Handle both 2-tuple (old format) and 3-tuple (new format with data_type)
        if len(match_data) == 3:
            match_type, pr_names, data_type = match_data
        elif len(match_data) == 2:
            match_type, pr_names = match_data
            data_type = "VID"  # Default to VID for old format
        else:
            continue
        
        # Handle multiple PRs (comma-separated)
        pr_list = [pr.strip() for pr in pr_names.split(',')]
        for pr in pr_list:
            if pr:
                if pr not in pr_to_data_types:
                    pr_to_data_types[pr] = set()
                pr_to_data_types[pr].add(data_type)
    
    # Create workbook and worksheet
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "PR Mappings"
    
    # Set up header row
    ws['A1'] = "PR Number"
    ws['B1'] = "Title"
    ws['C1'] = "Description"
    ws['D1'] = "Data Types"
    
    # Format header row
    header_font = Font(bold=True, size=12)
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    header_alignment = Alignment(horizontal="center", vertical="center")
    
    for cell in ['A1', 'B1', 'C1', 'D1']:
        ws[cell].font = Font(bold=True, size=12, color="FFFFFF")
        ws[cell].fill = header_fill
        ws[cell].alignment = header_alignment
    
    # Set column widths
    ws.column_dimensions['A'].width = 15
    ws.column_dimensions['B'].width = 50
    ws.column_dimensions['C'].width = 80
    ws.column_dimensions['D'].width = 20
    
    # Write data rows
    row = 2
    for pr in sorted(all_prs):
        ws[f'A{row}'] = pr
        ws[f'A{row}'].alignment = Alignment(horizontal="left", vertical="top")
        
        # Get title and description from cache
        if pr in pr_details_cache:
            details = pr_details_cache[pr]
            title = details.get('title', '')
            description = details.get('description', '')[:2000]  # Limit to 2000 chars
        else:
            title = "N/A"
            description = "Details not fetched"
        
        ws[f'B{row}'] = title
        ws[f'B{row}'].alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        
        ws[f'C{row}'] = description
        ws[f'C{row}'].alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        
        # Get data types mapped to this PR
        if pr in pr_to_data_types:
            data_types = ', '.join(sorted(pr_to_data_types[pr]))
        else:
            data_types = ""
        
        ws[f'D{row}'] = data_types
        ws[f'D{row}'].alignment = Alignment(horizontal="left", vertical="top")
        
        row += 1
    
    # Save workbook
    wb.save(output_file)
    print(f"  ✓ Excel file created with {len(all_prs)} PRs")
    print(f"    File: {output_file}")

def call_openai_with_retry(client, prompt, max_retries=5, initial_delay=1):
    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model="gpt-4o", 
                messages=[
                    {"role": "system", "content": "You are an expert at analyzing semiconductor manufacturing software IO variable."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                timeout=60  # 60 second timeout
            )
            return response
            
        except Exception as e:
            error_str = str(e).lower()

            if 'connection' in error_str or 'timeout' in error_str or 'rate' in error_str:
                if attempt < max_retries - 1:
                    delay = initial_delay * (2 ** attempt)
                    print(f"    Retry {attempt + 1}/{max_retries} after {delay}s (Error: {e})")
                    time.sleep(delay)
                    continue
            
            raise e
    
    raise Exception(f"Max retries ({max_retries}) exceeded")

def process_with_iplm_integration(input_csv="Output_PR_Map.csv", 
                                   output_csv="Output_PR_Map_AI_iPLM_Enhanced.csv",
                                   confidence_threshold=60,
                                   use_iplm=True,
                                   batch_delay=0.5,
                                   save_interval=50):
    """
    Process unmatched VIDs with iPLM integration
    
    Args:
        input_csv: Input CSV file path
        output_csv: Output CSV file path
        confidence_threshold: Minimum confidence percentage (0-100)
        use_iplm: Whether to fetch iPLM data
        batch_delay: Delay between API calls in seconds (to avoid rate limits)
        save_interval: Save progress every N VIDs
    """
    from ai_match_vids import load_pr_map, find_similar_vids, get_pr_context, write_enhanced_csv, write_report
    
    print("Loading PR mappings...")
    matched, unmatched, all_prs = load_pr_map(input_csv)
    
    print(f"Found {len(matched)} matched VIDs and {len(unmatched)} unmatched VIDs")
    
    if not unmatched:
        print("No unmatched VIDs found.")
        return
    
    pr_to_vids = get_pr_context(all_prs, matched)

    pr_details_cache = {}
    if use_iplm:
        print(f"\nFetching details for {len(all_prs)} PRs from iPLM...")
        for i, pr in enumerate(sorted(all_prs), 1):
            print(f"  [{i}/{len(all_prs)}] Fetching {pr}...", end=' ')
            details = get_pr_details_from_iplm(pr)
            if details:
                pr_details_cache[pr] = details
                print("✓")
            else:
                print("✗")
        
        print(f"  Successfully fetched {len(pr_details_cache)} PR details")
        
        # Write PR details to Excel file
        write_pr_details_to_excel(all_prs, pr_details_cache, matched, "mapped_prs.xlsx")

    print("\nInitializing AI client...")
    client = get_openai_client()

    ai_suggestions = {}
    processed_count = 0
    print(f"\nProcessing {len(unmatched)} unmatched VIDs with AI + iPLM...")
    print(f"Rate limit protection: {batch_delay}s delay between API calls\n")
    
    for i, vid in enumerate(unmatched, 1):
        print(f"[{i}/{len(unmatched)}] {vid}")

        similar = find_similar_vids(vid, matched)

        prompt = create_enhanced_prompt(vid, similar, pr_to_vids, all_prs, pr_details_cache)

        try:
            response = call_openai_with_retry(client, prompt)

            response_content = response.choices[0].message.content.strip()

            if not response_content:
                print(f"  ✗ Empty response from AI")
                continue

            if response_content.startswith('```'):
                lines = response_content.split('\n')
                if lines[0].startswith('```'):
                    lines = lines[1:]
                if lines and lines[-1].strip() == '```':
                    lines = lines[:-1]
                response_content = '\n'.join(lines).strip()

            try:
                suggestion = json.loads(response_content)
            except json.JSONDecodeError as json_err:
                try:
                    cleaned = re.sub(r',(\s*[}\]])', r'\1', response_content)
                    cleaned = re.sub(r'//.*?\n|/\*.*?\*/', '', cleaned, flags=re.DOTALL)
                    suggestion = json.loads(cleaned)
                except json.JSONDecodeError:
                    print(f"  ✗ JSON parse error: {json_err}")
                    print(f"    Response preview: {response_content[:200]}")
                    continue
            
            if suggestion.get('suggested_pr') and suggestion.get('confidence', 0) >= confidence_threshold:
                print(f"  ✓ {suggestion['suggested_pr']} (Confidence: {suggestion['confidence']}%)")
                print(f"    Category: {suggestion.get('vid_category', 'N/A')}")
                print(f"    Reasoning: {suggestion['reasoning'][:100]}...")
                ai_suggestions[vid] = suggestion
            else:
                print(f"  ✗ No confident match")
            
            processed_count += 1

            if i < len(unmatched):
                time.sleep(batch_delay)

            if processed_count % save_interval == 0:
                print(f"\n  💾 Saving progress ({processed_count}/{len(unmatched)})...")
                write_enhanced_csv(input_csv, output_csv, ai_suggestions)
                write_report("AI_iPLM_Matching_Report.txt", ai_suggestions, unmatched)
                print(f"  ✓ Progress saved\n")
                
        except Exception as e:
            print(f"  ✗ Error: {e}")
            if ai_suggestions:
                print(f"  💾 Saving progress due to error...")
                write_enhanced_csv(input_csv, output_csv, ai_suggestions)
                write_report("AI_iPLM_Matching_Report.txt", ai_suggestions, unmatched)
    
    print(f"\nWriting results...")
    write_enhanced_csv(input_csv, output_csv, ai_suggestions)
    write_report("AI_iPLM_Matching_Report.txt", ai_suggestions, unmatched)
    
    print(f"\n✓ Complete!")
    print(f"  Enhanced CSV: {output_csv}")
    print(f"  Report: AI_iPLM_Matching_Report.txt")
    print(f"  Suggestions: {len(ai_suggestions)}/{len(unmatched)}")

if __name__ == "__main__":
    INPUT_CSV = "Output_PR_Map.csv"
    OUTPUT_CSV = "Output_PR_Map_AI_iPLM_Enhanced.csv"
    CONFIDENCE_THRESHOLD = 60  # Minimum confidence percentage
    USE_IPLM = True  # Set to False to skip iPLM integration
    BATCH_DELAY = 0.5  # Seconds between API calls (increase if hitting rate limits)
    SAVE_INTERVAL = 50  # Save progress every N VIDs
    
    print("=" * 80)
    print("AI + iPLM VID to PR Matching")
    print("=" * 80)
    
    process_with_iplm_integration(
        INPUT_CSV, 
        OUTPUT_CSV, 
        CONFIDENCE_THRESHOLD, 
        USE_IPLM,
        BATCH_DELAY,
        SAVE_INTERVAL
    )
