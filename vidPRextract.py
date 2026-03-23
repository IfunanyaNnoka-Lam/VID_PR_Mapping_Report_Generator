import json
import re
import csv
import os

# Load module types for VID filtering (exclude generic module types from partial matching)
module_types = set()
module_types_file = r".\results\vid_summary_docs\module_types_exclude.txt"
if os.path.exists(module_types_file):
    with open(module_types_file, "r") as f:
        for line in f:
            module_type = line.strip()
            if module_type:
                module_types.add(module_type)

# Load the three different lists
notMappedVidList = []  # VIDs - partial matching allowed (except module types)
notMappedCOList = []   # Config Options - exact matching only
notMappedCVList = []   # Config Variables - exact matching only

# Load VID list
if os.path.exists("vidList.txt"):
    with open("vidList.txt", "r") as a:
        for line in a:
            vid = line.strip()
            if vid:
                notMappedVidList.append(vid)

# Load CO list
if os.path.exists("COList.txt"):
    with open("COList.txt", "r") as a:
        for line in a:
            co = line.strip()
            if co:
                notMappedCOList.append(co)

# Load CV list
if os.path.exists("CVList.txt"):
    with open("CVList.txt", "r") as a:
        for line in a:
            cv = line.strip()
            if cv:
                notMappedCVList.append(cv)


CO_EXCLUDE_TERMS = ['ECATDevice_', 'ExpirationDate', 'EthernetAddress', 
                    'FabHostIPAddress', 'UniqueID', 'ImageVersion']

def should_exclude_from_ai(vid_name, data_type):
    if data_type == 'CO':
        return any(term in vid_name for term in CO_EXCLUDE_TERMS)
    return False

genericNameList = [
    'State', 'Pressure', 'Mode', 'Setpoint', 'Temperature', 'Time', 
    'ESC', 'Timeout', 'Monitor', 'Module', 'RF', 'Error', 'Warning', 
    'PGC', 'AI', 'Sensor', 'Power', 'Bias', 'Version', 'Enabled',
    'Type', 'Status', 'Control', 'Value', 'Name', 'ID'
]

def is_generic_vid(vid_name):
    
    if len(vid_name) < 3:
        return True
    
    if vid_name in genericNameList:
        return True
    
    if vid_name.lower() in [g.lower() for g in genericNameList]:
        return True
    
    return False

def add_vid_to_lists(vid_name, add_or_rem_status, checkin_str, is_config_file):
    vidList.append(vid_name)
    vidAddorRem.append(add_or_rem_status)
    checkInList.append(checkin_str)
    isConfigFile.append(is_config_file)

def find_longest_substring_match(cv_name, diff_file="Output_code_diff.txt"):
    best_match = ""
    best_match_prs = set()
    
    with open(diff_file, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()
        current_prs = set()
        
        for line in lines:
            if "Checkin ID:" in line and "PRs:" in line:
                matches = re.findall(r'PR-\d+', line.split('PRs:')[1])
                if matches:
                    current_prs = set(matches)
            elif line.startswith("-----------------------------------------------------------------"):
                current_prs = set()
            
            if line.startswith(('+', '-')) and not line.startswith(('+++', '---')):
                line_lower = line.lower()
                for length in range(len(cv_name), 2, -1):
                    for start in range(len(cv_name) - length + 1):
                        substring = cv_name[start:start + length]
                        substring_lower = substring.lower()
                        if substring_lower in line_lower and length > len(best_match):
                            best_match = substring
                            best_match_prs = current_prs.copy()
                            break
                    if len(best_match) >= length:
                        break 
    
    return best_match, best_match_prs

with open("Output_code_diff.txt", "r", encoding="utf-8", errors="ignore") as f:
   found = False
   coFound = False 
   coMatch = False
   checkinStr = ""
   vidList = []
   vidAddorRem = []
   checkInList = []
   isConfigFile = []
   lines = f.read().splitlines()
   count = 0
   configSubstrings= ['Config.txt', 'Sydney.txt', 'Alliance.txt', 'Lam2300Product.txt', 'Sabre.txt', 'FMS.txt', 'NTM.txt']

   for line in lines:
        # print(count)
        
        if "Checkin ID:" in line and not found and not coFound:
           print(line)
        #    matches = re.findall(r'PR-\d+', line.split('PRs:')[1])
           if 'PRs:' in line:
                matches = re.findall(r'PR-\d+', line.split('PRs:')[1])
           else:
                matches = []
           if matches:
               checkinStr = set(matches)
           else:
               checkinStr = line  
           found = True
        elif line.startswith("-----------------------------------------------------------------"):
           found = False
           coFound = False
           checkinStr = ""
           coMatch = False
        elif coFound and "diff --git" in line and all(substring not in line for substring in configSubstrings):
        # elif coFound and "diff --git" in line and "Config.txt" not in line:
           coFound = False
        elif coFound:
        #    print(line)
           # found = False
           pattern = r"\s+([a-zA-Z0-9]\w+)\s'[^']*'"
           match = re.search(pattern, line)
        #    if match and not (match.group(1) in vidList and checkinStr in checkInList[vidList.index(match.group(1))]):
        #    if match:
        #        print(match.group(1))
        #        vidList.append(match.group(1))
        #        vidAddorRem.append("Modified" if not line.startswith(("+", "-")) else "Added" if line.startswith("+") else "Removed")
        #        checkInList.append(checkinStr)  # Append a copy of the checkinStr to ensure it's unique for each match
        #        coMatch = True
        #    elif line.startswith(("-", "+")):
        #         matches = re.findall(r'@(\w+):', line)
        #         for match in matches:
        #             vidList.append(match)
        #             if line.startswith("+"):
        #                 vidAddorRem.append("Added")
        #             elif line.startswith("-"):
        #                 vidAddorRem.append("Removed")
        #             checkInList.append(checkinStr)
           if match:
                match_value = match.group(1)
                is_duplicate = any(match_value == vid and checkinStr == checkin 
                                 for vid, checkin in zip(vidList, checkInList))
                if not is_duplicate:
                    print(match_value)
                    status = "Modified" if not line.startswith(("+", "-")) else "Added" if line.startswith("+") else "Removed"
                    add_vid_to_lists(match_value, status, checkinStr, coFound)
                    coMatch = True
           elif line.startswith(("-", "+")):
                matches = re.findall(r'@(\w+):', line)
                for match in matches:
                    match_value = match
                    is_duplicate = any(match_value == vid and checkinStr == checkin 
                                     for vid, checkin in zip(vidList, checkInList))
                    if not is_duplicate:
                        status = "Added" if line.startswith("+") else "Removed"
                        add_vid_to_lists(match_value, status, checkinStr, coFound)
        #    elif line.startswith(("-", "+")):
        #        match = re.search(r'@(\w+):', line)
        #        if match:
        #            vidList.append(match.group(1))
        #            vidAddorRem.append("Modified")
        #            checkInList.append(checkinStr)
        elif found and "diff --git" in line and any(substring in line for substring in configSubstrings):
        # elif found and "diff --git" in line and "Config.txt" in line:
               coFound = True
               print(line)
    #    elif found and not coFound:
        #    print("In found and not coFound")
        elif found and "newNamed: #" in line and ("add: (" in line or "add: (" in lines[count-1]):
            if line.startswith("+"):
                match = re.search(r'newNamed: #(\w+)', line)
                if match and not is_generic_vid(match.group(1)):
                    add_vid_to_lists(match.group(1), "Added", checkinStr, coFound)
    
            elif line.startswith("-"):
                match = re.search(r'newNamed: #(\w+)', line)
                if match and not is_generic_vid(match.group(1)):
                    add_vid_to_lists(match.group(1), "Removed", checkinStr, coFound)

            elif line.startswith(" "):
                match = re.search(r'newNamed: #(\w+)', line)
                if match and not is_generic_vid(match.group(1)):
                    add_vid_to_lists(match.group(1), "Modified", checkinStr, coFound)

        elif found and "newNamed: #" in line:
            match = re.search(r'newNamed: #(\w+)', line)
            if match:
                if (lines[count+1].startswith("+") or lines[count+2].startswith("+") or lines[count+3].startswith("+") or lines[count+4].startswith("+") or lines[count+5].startswith("+") or lines[count+6].startswith("+")) or (lines[count+1].startswith("-") or lines[count+2].startswith("-") or lines[count+3].startswith("-") or lines[count+4].startswith("-") or lines[count+5].startswith("-") or lines[count+6].startswith("-")):
                    if not is_generic_vid(match.group(1)):
                        add_vid_to_lists(match.group(1), "Modified", checkinStr, coFound)

        elif found and '"alias"' in line:
            direct_match = re.search(r'"alias"\s*:\s*"([^"]+)"', line)
            if direct_match and not is_generic_vid(direct_match.group(1)):
                status = "Added" if line.startswith("+") else ("Removed" if line.startswith("-") else "Modified")
                add_vid_to_lists(direct_match.group(1), status, checkinStr, coFound)
            elif "{" in lines[count-2]:
                if line.startswith("+"):
                    matches = re.findall(r'"(.*?)"', lines[count-4])
                    for match in matches:
                        if not is_generic_vid(match):
                            add_vid_to_lists(match, "Added", checkinStr, coFound)
                        break
                elif line.startswith("-"):
                    matches = re.findall(r'"(.*?)"', lines[count-4])
                    for match in matches:
                        if not is_generic_vid(match):
                            add_vid_to_lists(match, "Removed", checkinStr, coFound)
                        break
                elif (lines[count+1].startswith("+") or lines[count+2].startswith("+") or lines[count+3].startswith("+") or lines[count+4].startswith("+") ) or (lines[count+1].startswith("-") or lines[count+2].startswith("-") or lines[count+3].startswith("-") or lines[count+4].startswith("-")):
                    if "{" in lines[count-2]:
                        matches = re.findall(r'"(.*?)"', lines[count-4])
                        for match in matches:
                            if not is_generic_vid(match):
                                add_vid_to_lists(match, "Removed", checkinStr, coFound)
                                break
            elif "{" in lines[count-4]:
                if line.startswith("+"):
                    matches = re.findall(r'"(.*?)"', lines[count-6])
                    for match in matches:
                        if not is_generic_vid(match):
                            add_vid_to_lists(match, "Added", checkinStr, coFound)
                            break
                elif line.startswith("-"):
                    matches = re.findall(r'"(.*?)"', lines[count-6])
                    for match in matches:
                        if not is_generic_vid(match):
                            add_vid_to_lists(match, "Removed", checkinStr, coFound)
                            break
            elif "{" not in lines[count-2] and  '"' in lines[count-2] and (lines[count+1].startswith("+") or lines[count+2].startswith("+") or lines[count+3].startswith("+") or lines[count+4].startswith("+") or lines[count+5].startswith("+") or lines[count+6].startswith("+")) or (lines[count+1].startswith("-") or lines[count+2].startswith("-") or lines[count+3].startswith("-") or lines[count+4].startswith("-") or lines[count+5].startswith("-") or lines[count+6].startswith("-")):
                matches = re.findall(r'"(.*?)"', lines[count-2])
                for match in matches:
                    if not is_generic_vid(match):
                        add_vid_to_lists(match, "Added", checkinStr, coFound)
                        break


        elif found and '"name" :' in line:
            if "{" in lines[count-2]:
                if line.startswith("+"):
                    matches = re.findall(r'"(.*?)"', lines[count-4])
                    for match in matches:
                        if not is_generic_vid(match):
                            add_vid_to_lists(match, "Added", checkinStr, coFound)
                        break
                elif line.startswith("-"):
                    matches = re.findall(r'"(.*?)"', lines[count-4])
                    for match in matches:
                        if not is_generic_vid(match):
                            add_vid_to_lists(match, "Removed", checkinStr, coFound)
                        break
                elif line.startswith(" "):
                    matches = re.findall(r'"(.*?)"', lines[count-4])
                    for match in matches:
                        if not is_generic_vid(match):
                            add_vid_to_lists(match, "Modified", checkinStr, coFound)
                        break
            else:
                match = re.search(r'"name" : "([^"]+)"', line)
                if match:
                    if match.group(1) not in vidList:
                        if not is_generic_vid(match.group(1)):
                            add_vid_to_lists(match.group(1), "Modified", checkinStr, coFound)

        elif found and "ea name = #" in line:
            if line.startswith("+") or line.startswith("-"):
                match = re.search(r'ea name = #(\w+)', line)
                if match:
                    if not is_generic_vid(match.group(1)):
                        add_vid_to_lists(match.group(1), "Added", checkinStr, coFound)

        elif found and '"point" :' in line:
            match = re.search(r'"point"\s*:\s*"([^"]+)"', line)
            if match:
                if not is_generic_vid(match.group(1)):
                    status = "Added" if line.startswith("+") else ("Removed" if line.startswith("-") else "Modified")
                    add_vid_to_lists(match.group(1), status, checkinStr, coFound)

        #    elif found and "diff --git" in line and "Config.txt" in line:
        #        coFound = True
        count += 1

    #    elif line.startswith("-----------------------------------------------------------------"):
    #        found = False
    #        coFound = False
    #        checkinStr = ""
    #        coMatch = False

mappedVidList = []
mappedPRList = []

def calculate_match_score(vid_from_diff, vid_to_match, match_type='exact', exclude_module_types=False):
    
    if match_type == 'exact':
        if vid_from_diff == vid_to_match:
            return (1000, 'exact')
        if vid_from_diff.lower() == vid_to_match.lower():
            return (900, 'case_insensitive')
        return (0, 'none')

    if vid_from_diff in vid_to_match:
        if exclude_module_types:
            if vid_from_diff in module_types:
                return (0, 'none')
            for module_type in module_types:
                if vid_from_diff in module_type:
                    return (0, 'none')
        
        return (len(vid_from_diff), 'substring')
    
    return (0, 'none')

def process_list(input_list, vidList, checkInList, match_type='exact', exclude_module_types=False):
    
    mapped_list = []
    mapped_pr_list = []
    
    for item in input_list:
        max_matches = 0
        best_match = None
        all_match_prs = set()  
        matched_vids = []  
        
        
        for i in range(len(vidList)):
            score, match_result = calculate_match_score(vidList[i], item, match_type, exclude_module_types)
            
            if score > 0:
                if match_type == 'partial':
                    current_vid = vidList[i]
                    
                    is_independent = True
                    vids_to_remove = []
                    
                    for existing_vid in matched_vids:
                        if current_vid in existing_vid:
                            is_independent = False
                            break
                        elif existing_vid in current_vid:
                            vids_to_remove.append(existing_vid)
                    
                    for vid_to_remove in vids_to_remove:
                        matched_vids.remove(vid_to_remove)
                    
                    if is_independent:
                        matched_vids.append(current_vid)
                        all_match_prs.update(checkInList[i])
                else:
                    if vidList[i] not in matched_vids:
                        matched_vids.append(vidList[i])
                    all_match_prs.update(checkInList[i])
        
        if matched_vids:
            best_match = ", ".join(matched_vids)
            mapped_list.append(best_match)
            pr_list = sorted(all_match_prs, key=lambda x: int(x.split('-')[1]) if isinstance(x, str) and '-' in x else 0)
            mapped_pr_list.append(", ".join(str(item) for item in pr_list))
        else:
            mapped_list.append("")
            mapped_pr_list.append("")
    
    return mapped_list, mapped_pr_list

print("\nProcessing CO list (exact matching, Config.txt focus)...")
co_vid_list = []
co_checkin_list = []
for i in range(len(vidList)):
    if isConfigFile[i]:
        co_vid_list.append(vidList[i])
        co_checkin_list.append(checkInList[i])

co_mapped, co_pr_mapped = process_list(notMappedCOList, co_vid_list, co_checkin_list, 
                                       match_type='exact', exclude_module_types=False)

print("Processing CV list (exact matching, excluding CO patterns)...")
cv_vid_list = []
cv_checkin_list = []
for i in range(len(vidList)):
    if not isConfigFile[i]:
        cv_vid_list.append(vidList[i])
        cv_checkin_list.append(checkInList[i])

cv_mapped, cv_pr_mapped = process_list(notMappedCVList, cv_vid_list, cv_checkin_list, 
                                       match_type='exact', exclude_module_types=False)

print("Applying longest substring fallback for unmatched CVs...")
cv_mapped_final = []
cv_pr_mapped_final = []
for i in range(len(notMappedCVList)):
    if cv_mapped[i] == "" or cv_pr_mapped[i] == "":
        matched_substring, matched_prs = find_longest_substring_match(notMappedCVList[i])
        if matched_substring and matched_prs:
            cv_mapped_final.append(matched_substring)
            pr_list = sorted(matched_prs, key=lambda x: int(x.split('-')[1]) if isinstance(x, str) and '-' in x else 0)
            cv_pr_mapped_final.append(", ".join(str(item) for item in pr_list))
        else:
            cv_mapped_final.append("")
            cv_pr_mapped_final.append("")
    else:
        cv_mapped_final.append(cv_mapped[i])
        cv_pr_mapped_final.append(cv_pr_mapped[i])

cv_mapped = cv_mapped_final
cv_pr_mapped = cv_pr_mapped_final

print("Processing VID list (partial matching with module type exclusion)...")
vid_mapped, vid_pr_mapped = process_list(notMappedVidList, vidList, checkInList, 
                                         match_type='partial', exclude_module_types=True)

mappedVidList = co_mapped + cv_mapped + vid_mapped
mappedPRList = co_pr_mapped + cv_pr_mapped + vid_pr_mapped
notMappedVidList_combined = notMappedCOList + notMappedCVList + notMappedVidList

data_types = (['CO'] * len(notMappedCOList) + 
              ['CV'] * len(notMappedCVList) + 
              ['VID'] * len(notMappedVidList))


print("\nWriting initial results to Output_PR_Map.csv...")
with open("Output_PR_Map.csv", "w", newline='', encoding="utf-8") as csvfile:
   csvwriter = csv.writer(csvfile)
   csvwriter.writerow(["VID Name", "Match", "PR Name", "Data Type"])
   
   for i in range(len(notMappedVidList_combined)):
       csvwriter.writerow([notMappedVidList_combined[i], mappedVidList[i], 
                          mappedPRList[i], data_types[i]])

csvfile.close()

print("Initial Output_PR_Map.csv file generated!")

# Count unmatched VIDs that are eligible for AI matching
unmatched_count = 0
ai_eligible_count = 0
for i in range(len(notMappedVidList_combined)):
    if not mappedPRList[i]:  # No PR match
        unmatched_count += 1
        if not should_exclude_from_ai(notMappedVidList_combined[i], data_types[i]):
            ai_eligible_count += 1

print(f"\nSummary:")
print(f"  Total VIDs: {len(notMappedVidList_combined)}")
print(f"  Matched: {len(notMappedVidList_combined) - unmatched_count}")
print(f"  Unmatched: {unmatched_count}")
print(f"  AI-eligible unmatched: {ai_eligible_count}")

ai_matching_enabled = True
try:
    with open("config.txt", "r", encoding="utf-8") as config_file:
        for line in config_file:
            if line.strip().lower().startswith("enable_ai_matching="):
                value = line.split("=", 1)[1].strip().lower()
                ai_matching_enabled = value in ["true", "yes", "1", "on", "enabled"]
                break
except FileNotFoundError:
    pass 

if not ai_matching_enabled:
    print(f"\nAI matching is DISABLED in config.txt")
    print(f"  To enable: Add 'enable_ai_matching=true' to config.txt")

if ai_eligible_count > 0 and ai_matching_enabled:
    print(f"\n{'='*80}")
    print(f"Running AI matching for {ai_eligible_count} unmatched VIDs...")
    print(f"{'='*80}")
    
    try:
        from ai_match_vids_iplm import process_with_iplm_integration
        
        process_with_iplm_integration(
            input_csv="Output_PR_Map.csv",
            output_csv="Output_PR_Map_AI_Enhanced.csv",
            confidence_threshold=60,
            use_iplm=True,
            batch_delay=0.5,
            save_interval=50
        )
        
        print("\nAI matching complete!")
        print("  Check Output_PR_Map_AI_Enhanced.csv for results")
        print("  Check AI_iPLM_Matching_Report.txt for detailed report")
        
    except ImportError as e:
        print(f"\nAI matching module not found: {e}")
        print("  Install required packages: pip install openai pyodbc")
    except Exception as e:
        print(f"\nAI matching failed: {e}")
        print("  Continuing with rule-based matches only")
else:
    print("\nNo AI-eligible unmatched VIDs found.")

print("\n" + "="*80)
print("vidPRextract.py completed successfully!")
print("="*80)