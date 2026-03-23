import csv
import os
import json
import time
from openai import AzureOpenAI
from collections import defaultdict
import re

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

def load_pr_map(csv_file="Output_PR_Map.csv"):

    matched = {} 
    unmatched = []  
    all_prs = set()  
    
    CO_EXCLUDE_TERMS = ['ECATDevice_', 'ExpirationDate', 'EthernetAddress', 
                        'FabHostIPAddress', 'UniqueID', 'ImageVersion']
    
    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            vid_name = row['VID Name'].strip()
            match = row['Match'].strip()
            pr = row['PR Name'].strip()
            data_type = row.get('Data Type', 'VID').strip()  # Default to VID if column missing
            
            if pr and pr != '':
                matched[vid_name] = (match, pr, data_type)
                pr_numbers = re.findall(r'PR-\d+(?:-\d+)?', pr)
                all_prs.update(pr_numbers)
            else:
                should_exclude = data_type == 'CO' and any(term in vid_name for term in CO_EXCLUDE_TERMS)
                if not should_exclude:
                    unmatched.append(vid_name)
    
    return matched, unmatched, all_prs

def find_similar_vids(vid_name, matched_dict, top_n=10):
    similarities = []
    
    for matched_vid, match_data in matched_dict.items():
        # Handle both 2-tuple and 3-tuple formats
        if len(match_data) == 3:
            match, pr, data_type = match_data
        else:
            match, pr = match_data
        
        common_length = 0
        for i in range(min(len(vid_name), len(matched_vid))):
            if vid_name[i:].startswith(matched_vid[i:i+5]):
                common_length = max(common_length, 5)
        
        if vid_name.lower() in matched_vid.lower() or matched_vid.lower() in vid_name.lower():
            similarity = 0.8
        elif any(word in matched_vid for word in vid_name.split('_')):
            similarity = 0.6
        elif matched_vid.startswith(vid_name[:5]) or vid_name.startswith(matched_vid[:5]):
            similarity = 0.5
        else:
            common_chars = sum(1 for c in set(vid_name) if c in matched_vid)
            similarity = common_chars / max(len(vid_name), len(matched_vid), 1)
        
        if similarity > 0.3:
            similarities.append((matched_vid, match, pr, similarity))
    
    similarities.sort(key=lambda x: x[3], reverse=True)
    return similarities[:top_n]

def get_pr_context(pr_list, all_matched_vids):
    pr_to_vids = defaultdict(list)
    
    for vid, match_data in all_matched_vids.items():
        # Handle both 2-tuple and 3-tuple formats
        if len(match_data) == 3:
            match, pr, data_type = match_data
        else:
            match, pr = match_data
        
        pr_numbers = re.findall(r'PR-\d+(?:-\d+)?', pr)
        for pr_num in pr_numbers:
            pr_to_vids[pr_num].append(vid)
    
    return pr_to_vids

def create_ai_prompt(unmatched_vid, similar_vids, pr_to_vids, all_prs):
    prompt = f"""You are an expert at matching Variable IDs (VIDs) to Problem Reports (PRs) in Lam 2300 (semiconductor manufacturing) software.

Task: Suggest the most likely PR(s) for the following unmatched VID: "{unmatched_vid}"

Context from similar VIDs that were successfully matched:
"""
    
    if similar_vids:
        for matched_vid, match, pr, similarity in similar_vids[:5]:
            prompt += f"\n- VID: {matched_vid} → Matched as: {match} → PR(s): {pr} (Similarity: {similarity:.2%})"
    else:
        prompt += "\n(No similar VIDs found)"
    
    prompt += f"""

Additional PR Context:
Top PRs that appear most frequently in matched VIDs:
"""
    
    pr_counts = defaultdict(int)
    for pr_list in pr_to_vids.values():
        for pr in re.findall(r'PR-\d+(?:-\d+)?', str(pr_list)):
            pr_counts[pr] += 1
    
    top_prs = sorted(pr_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    for pr, count in top_prs:
        vids = pr_to_vids[pr][:3]
        prompt += f"\n- {pr} ({count} VIDs): {', '.join(vids)}"
    
    prompt += f"""

Instructions:
1. Analyze the unmatched VID name: "{unmatched_vid}"
2. Look for patterns, keywords, or similarities with the matched VIDs above
3. Consider what functionality or component this VID might relate to
4. Suggest the most likely PR(s) this VID should be associated with
5. Provide a confidence score (0-100%)

Respond in JSON format:
{{
    "suggested_pr": "PR-XXXXX",  // Single most likely PR, or comma-separated if multiple
    "confidence": 75,  // 0-100
    "reasoning": "Brief explanation of why this PR matches",
    "alternative_prs": ["PR-YYYYY", "PR-ZZZZZ"]  // Optional: other possible matches
}}

If you cannot suggest a match with reasonable confidence (>40%), set suggested_pr to null.
"""
    
    return prompt

def call_openai_with_retry(client, prompt, max_retries=5, initial_delay=1):
    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model="gpt-4o", 
                messages=[
                    {"role": "system", "content": "You are an expert at analyzing software IO/configuration variables and matching them to code changes."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                timeout=60 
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

def ai_match_vid(client, unmatched_vid, similar_vids, pr_to_vids, all_prs):
    prompt = create_ai_prompt(unmatched_vid, similar_vids, pr_to_vids, all_prs)
    
    try:
        response = call_openai_with_retry(client, prompt)
        response_content = response.choices[0].message.content.strip()
        
        if response_content.startswith('```'):
            lines = response_content.split('\n')
            if lines[0].startswith('```'):
                lines = lines[1:]
            if lines and lines[-1].strip() == '```':
                lines = lines[:-1]
            response_content = '\n'.join(lines).strip()
        
        try:
            result = json.loads(response_content)
        except json.JSONDecodeError as json_err:
            try:
                cleaned = re.sub(r',(\s*[}\]])', r'\1', response_content)
                cleaned = re.sub(r'//.*?\n|/\*.*?\*/', '', cleaned, flags=re.DOTALL)
                result = json.loads(cleaned)
            except json.JSONDecodeError:
                print(f"  JSON parse error for {unmatched_vid}: {json_err}")
                return None
        
        return result
    
    except Exception as e:
        print(f"  Error calling AI for {unmatched_vid}: {e}")
        return None

def process_unmatched_vids(input_csv="Output_PR_Map.csv", 
                          output_csv="Output_PR_Map_AI_Enhanced.csv", 
                          confidence_threshold=60,
                          batch_delay=0.5,
                          save_interval=50):
    """
    Main function to process unmatched VIDs and generate AI suggestions
    
    Args:
        input_csv: Input CSV file path
        output_csv: Output CSV file path
        confidence_threshold: Minimum confidence percentage (0-100)
        batch_delay: Delay between API calls in seconds (to avoid rate limits)
        save_interval: Save progress every N VIDs
    """
    print("Loading PR mappings...")
    matched, unmatched, all_prs = load_pr_map(input_csv)
    
    print(f"Found {len(matched)} matched VIDs and {len(unmatched)} unmatched VIDs")
    print(f"Total PRs in dataset: {len(all_prs)}")
    
    if not unmatched:
        print("No unmatched VIDs found. Exiting.")
        return
    
    pr_to_vids = get_pr_context(all_prs, matched)
    
    print("\nInitializing AI client...")
    client = get_openai_client()
    
    ai_suggestions = {}
    processed_count = 0
    print(f"\nProcessing {len(unmatched)} unmatched VIDs...")
    print(f"Rate limit protection: {batch_delay}s delay between API calls\n")
    
    for i, vid in enumerate(unmatched, 1):
        print(f"[{i}/{len(unmatched)}] Processing: {vid}")
        
        similar = find_similar_vids(vid, matched)
        
        if similar:
            print(f"  Found {len(similar)} similar VIDs")
        else:
            print("  No similar VIDs found")
        
        suggestion = ai_match_vid(client, vid, similar, pr_to_vids, all_prs)
        
        if suggestion and suggestion.get('suggested_pr') and suggestion.get('confidence', 0) >= confidence_threshold:
            print(f"  ✓ AI Suggestion: {suggestion['suggested_pr']} (Confidence: {suggestion['confidence']}%)")
            print(f"    Reasoning: {suggestion['reasoning'][:100]}...")
            ai_suggestions[vid] = suggestion
        else:
            print(f"  ✗ No confident match found")
            if suggestion:
                print(f"    (Confidence too low: {suggestion.get('confidence', 0)}%)")
        
        processed_count += 1
        
        if i < len(unmatched):
            time.sleep(batch_delay)
        
        # Save progress periodically
        if processed_count % save_interval == 0:
            print(f"\n Saving progress ({processed_count}/{len(unmatched)})...")
            write_enhanced_csv(input_csv, output_csv, ai_suggestions)
            write_report("AI_Matching_Report.txt", ai_suggestions, unmatched)
            print(f" Progress saved\n")
    
    print(f"\nWriting results to {output_csv}...")
    write_enhanced_csv(input_csv, output_csv, ai_suggestions)
    
    report_file = "AI_Matching_Report.txt"
    write_report(report_file, ai_suggestions, unmatched)
    
    print(f"\nComplete! Enhanced CSV saved to: {output_csv}")
    print(f"Detailed report saved to: {report_file}")
    print(f"\nSummary:")
    print(f"  - Total unmatched VIDs: {len(unmatched)}")
    print(f"  - AI suggestions (≥{confidence_threshold}% confidence): {len(ai_suggestions)}")
    print(f"  - Still unmatched: {len(unmatched) - len(ai_suggestions)}")

def write_enhanced_csv(input_csv, output_csv, ai_suggestions):
    with open(input_csv, 'r', encoding='utf-8') as infile, \
         open(output_csv, 'w', newline='', encoding='utf-8') as outfile:
        
        reader = csv.DictReader(infile)
        fieldnames = reader.fieldnames + ['AI Suggested PR', 'AI Confidence', 'AI Reasoning']
        writer = csv.DictWriter(outfile, fieldnames=fieldnames)
        
        writer.writeheader()
        
        for row in reader:
            vid_name = row['VID Name'].strip()
            
            if vid_name in ai_suggestions:
                suggestion = ai_suggestions[vid_name]
                row['AI Suggested PR'] = suggestion.get('suggested_pr', '')
                row['AI Confidence'] = f"{suggestion.get('confidence', 0)}%"
                row['AI Reasoning'] = suggestion.get('reasoning', '')
            else:
                row['AI Suggested PR'] = ''
                row['AI Confidence'] = ''
                row['AI Reasoning'] = ''
            
            writer.writerow(row)

def write_report(report_file, ai_suggestions, all_unmatched):

    with open(report_file, 'w', encoding='utf-8') as f:
        f.write("=" * 80 + "\n")
        f.write("AI VID to PR Matching Report\n")
        f.write("=" * 80 + "\n\n")
        
        f.write(f"Total Unmatched VIDs: {len(all_unmatched)}\n")
        f.write(f"AI Suggestions Generated: {len(ai_suggestions)}\n")
        f.write(f"Still Unmatched: {len(all_unmatched) - len(ai_suggestions)}\n\n")
        
        f.write("=" * 80 + "\n")
        f.write("AI Suggestions (sorted by confidence)\n")
        f.write("=" * 80 + "\n\n")
        
        sorted_suggestions = sorted(ai_suggestions.items(), 
                                   key=lambda x: x[1].get('confidence', 0), 
                                   reverse=True)
        
        for vid, suggestion in sorted_suggestions:
            f.write(f"VID: {vid}\n")
            f.write(f"  Suggested PR: {suggestion.get('suggested_pr')}\n")
            f.write(f"  Confidence: {suggestion.get('confidence')}%\n")
            f.write(f"  Reasoning: {suggestion.get('reasoning')}\n")
            
            if suggestion.get('alternative_prs'):
                f.write(f"  Alternatives: {', '.join(suggestion['alternative_prs'])}\n")
            
            f.write("\n" + "-" * 80 + "\n\n")

if __name__ == "__main__":
    INPUT_CSV = "Output_PR_Map.csv"
    OUTPUT_CSV = "Output_PR_Map_AI_Enhanced.csv"
    CONFIDENCE_THRESHOLD = 60  # Minimum confidence percentage
    BATCH_DELAY = 0.5 
    SAVE_INTERVAL = 50  # Save progress every N VIDs
    
    print("=" * 80)
    print("AI-Based VID to PR Matching")
    print("=" * 80)
    
    process_unmatched_vids(
        INPUT_CSV, 
        OUTPUT_CSV, 
        CONFIDENCE_THRESHOLD,
        BATCH_DELAY,
        SAVE_INTERVAL
    )
