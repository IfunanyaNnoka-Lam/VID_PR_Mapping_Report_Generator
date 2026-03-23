h1. VID PR Extract Utility - Comprehensive User Guide

h2. Table of Contents

* Overview
* Prerequisites
* Installation & Setup
* Configuration
* Workflow & Execution
* Input Files
* Output Files & Deliverables
* AI Matching Feature
* Advanced Features
* Troubleshooting
* Best Practices
* Quick Reference
* Appendix

----

h2. Overview

The *VID PR Extract Utility* is a comprehensive automation tool designed for Lam Research semiconductor equipment release documentation. It streamlines the process of:

* Extracting VIDs (Variable IDs), ConfigOptions, and ConfigVariables from OCC (Optional Change Configuration) Excel files
* Matching extracted items to corresponding PRs (Problem Reports) from Git repositories
* Generating detailed Delta Reports and summary presentations
* Providing AI-powered matching for unmatched items using Azure OpenAI and iPLM database integration

h3. Key Capabilities

* *Three-List Architecture*: Separate handling for VIDs, ConfigOptions (CO), and ConfigVariables (CV)
* *Multi-Strategy Matching*: Exact, partial, substring, and AI-based matching
* *Smart Exclusions*: ConfigOption filtering for non-meaningful items
* *AI Integration*: Azure OpenAI GPT-4o with iPLM database context
* *Automated Deliverables*: PowerPoint presentations, mapped Excel files, CSV reports
* *Configurable*: Toggle AI matching on/off for speed vs. accuracy tradeoff

----

## Prerequisites

### System Requirements
- **Operating System**: Windows (PowerShell 5.1+)
- **Python**: Python 3.x (Python 3.8+ recommended)
- **Network Access**:
  - Lam Research VPN connection (for iPLM database and Azure OpenAI)
  - Access to internal Git repositories
  - SAP HANA database connectivity (DSN: AXP-HANA)

### Required Software
- Microsoft Excel (for OCC file handling)
- Microsoft PowerPoint (for viewing generated presentations)
- Python package manager (pip)

### Access Requirements
- Azure OpenAI API access (internal Lam Research endpoint)
- iPLM database credentials
- Git repository access for target branches (master/SP)

---

## Installation & Setup

### Step 1: Install Python Dependencies

```bash
pip install -r requirements.txt
```

**Required Packages:**
- `requests` - HTTP library for API calls
- `pyodbc` - Database connectivity for iPLM
- `python-pptx` - PowerPoint file generation
- `pandas` - Data manipulation
- `openpyxl` - Excel file handling
- `openai` - Azure OpenAI SDK

### Step 2: Configure Azure OpenAI Credentials

Create or verify `certificates/config.json`:

```json
{
    "api_key": "your-azure-openai-api-key",
    "api_base": "https://dfapidmdev-gw.lamrc.net/"
}
```

> **Note**: Contact your IT administrator for the Azure OpenAI API key if you don't have it.

### Step 3: Set Up Database Connectivity

Ensure ODBC driver for SAP HANA is installed and DSN `AXP-HANA` is configured:
- **Server**: pdtcaxphsa01:30015
- **Database**: AXP

### Step 4: Prepare Template Files

Ensure `template.pptx` exists in the root directory for PowerPoint generation.

### Step 5: Verify Git Access

Test connectivity to Git repositories:

```powershell
git ls-remote <your-git-repo-url>
```

---

## Configuration

### config.txt Format

The `config.txt` file controls all utility behavior. It must be present in the root directory.

#### Required Parameters

| Parameter | Description | Example |
|-----------|-------------|---------|
| `occ` | Path to OCC Excel file | `occ=C:\path\to\OCC_v1.xlsx` |
| `prior_sw` | Previous software version | `prior_sw=16.3.0.0` |
| `target_sw` | Target software version | `target_sw=17.0.0.0` |
| `customer` | Customer name | `customer=Micron` |
| `platform` | Platform identifier | `platform=F4` |
| `tool_type` | Tool type | `tool_type=Coronus` |

#### Optional Parameters

| Parameter | Description | Default | Example |
|-----------|-------------|---------|---------|
| `exclude_added_vids` | Exclude newly added VIDs | `false` | `exclude_added_vids=true` |
| `vid_diff` | CSV file with VID differences | None | `vid_diff=VID_Diff_App_Report.csv` |
| `target_branch` | Git branch to search | `master` | `target_branch=SP` |
| `enable_ai_matching` | Enable AI-powered matching | `true` | `enable_ai_matching=false` |

#### Sample config.txt

```ini
occ=C:\Users\username\Desktop\OCC_Micron_F4.xlsx
prior_sw=16.3.0.0
target_sw=17.0.0.0
customer=Micron
platform=F4
tool_type=Coronus
exclude_added_vids=false
target_branch=master
enable_ai_matching=true
```

---

## Workflow & Execution

### Main Execution Flow

The utility follows a 7-step automated workflow orchestrated by `app.py`:

```
┌─────────────────────────────────────────────────────────────┐
│                        app.py                               │
│                   (Main Orchestrator)                       │
└─────────────────────────────────────────────────────────────┘
                            │
        ┌───────────────────┴───────────────────┐
        │ PARALLEL EXECUTION (Threading)        │
        ├───────────────────┬───────────────────┤
        ▼                   ▼                   
┌──────────────────┐  ┌──────────────────┐
│ extract_VIDList_ │  │ ppt_slide_edit.py│
│    OCC.py        │  │                  │
│ (VID Extraction) │  │ (Title Slide)    │
└────────┬─────────┘  └──────────────────┘
         │                   
         │ SEQUENTIAL EXECUTION              
         ▼                                    
┌──────────────────┐
│ vidPRextract.py  │
│ (PR Matching)    │
└────────┬─────────┘
         ▼
┌──────────────────┐
│ port_PR_to_      │
│   OCC.py         │
│ (OCC Update)     │
└────────┬─────────┘
         ▼
┌──────────────────┐
│ vidListCount     │
│  Summary.py      │
│ (Summary Slides) │
└────────┬─────────┘
         ▼
┌──────────────────┐
│ processMapVIDs_  │
│ generateReport.py│
│ (Delta Report)   │
└──────────────────┘
```

### Execution Command

Run the main orchestrator:

```powershell
python app.py
```

Or if `python` command is not available:

```powershell
py app.py
```

### Individual Script Execution

You can also run scripts individually for debugging:

1. **Extract VIDs from OCC**:
   ```powershell
   python extract_VIDList_OCC.py
   ```

2. **Match VIDs to PRs**:
   ```powershell
   python vidPRextract.py
   ```

3. **Update OCC with PR mappings**:
   ```powershell
   python port_PR_to_OCC.py
   ```

4. **Generate summary slides**:
   ```powershell
   python vidListCountSummary.py
   ```

5. **Generate Delta Report**:
   ```powershell
   python processMapVIDs_generateReport.py
   ```

---

## Input Files

### 1. OCC Excel File (Required)

- **Format**: Excel (.xlsx)
- **Location**: Specified in `config.txt` as `occ` parameter
- **Content**: 
  - Column E1: Type indicator ("Return to VIDs" / "Return to ConfigOption" / other)
  - VID/CO/CV names in subsequent rows
  - Module type information for categorization

### 2. VID Diff CSV (Optional)

- **Format**: CSV
- **Location**: Specified in `config.txt` as `vid_diff` parameter
- **Purpose**: Filter VIDs based on differences from VID Diff App
- **Usage**: Set `exclude_added_vids=true` to exclude newly added VIDs

### 3. Template PowerPoint (Required)

- **Filename**: `template.pptx`
- **Location**: Root directory
- **Purpose**: Template for title slide generation

### 4. Module Types Configuration

- **File**: `module_types.txt` (optional)
- **Purpose**: Define module type keywords for VID categorization
- **Hardcoded Defaults**: TM, Service, Alarm, EDA, DDS, EtherCAT, PM01-PM96

---

## Output Files & Deliverables

### Primary Deliverables

#### 1. DeltaReport.pptx
- **Location**: `./results/vid_summary_docs/`
- **Content**: 
  - Comprehensive Delta Report presentation
  - VID changes by module type
  - Matched and unmatched VID summaries
  - PR details and descriptions

#### 2. {occ_filename}_summary_tables.pptx
- **Location**: Root directory
- **Content**: 
  - Summary tables for VID counts
  - Categorized by module type
  - ConfigOption exclusions applied

#### 3. {occ_filename}_mapped.xlsx
- **Location**: Root directory
- **Content**: 
  - Original OCC file with PR mappings added
  - Uses AI-suggested PRs as fallback when direct match unavailable

### Intermediate Outputs

#### 4. Output_PR_Map.csv
- **Location**: Root directory
- **Format**: 4 columns
  - VID Name
  - Match (Exact/Partial/Substring/Not Found)
  - PR Name
  - Data Type (VID/CO/CV)
- **Purpose**: Rule-based matching results

#### 5. Output_PR_Map_AI_iPLM_Enhanced.csv
- **Location**: Root directory
- **Format**: 7 columns
  - VID Name
  - Rule-Based Match
  - Rule-Based PR
  - Data Type
  - AI Suggested PR
  - AI Confidence Score
  - AI Reasoning
- **Purpose**: AI-enhanced matching results (only if `enable_ai_matching=true`)

#### 6. AI_iPLM_Matching_Report.txt
- **Location**: Root directory
- **Content**: 
  - AI matching execution log
  - Success/failure counts
  - Confidence score distribution
  - Retry statistics

### Supporting Files

#### 7. vidList.txt, COList.txt, CVList.txt
- **Location**: Root directory
- **Purpose**: Extracted VIDs, ConfigOptions, and ConfigVariables from OCC

#### 8. prList.txt
- **Location**: Root directory
- **Purpose**: List of PRs extracted from Git repository

#### 9. results/ directory
- **Content**: Individual VID result files by module type (e.g., `AirLock123.txt`, `PM01Image7.txt`)

---

## AI Matching Feature

### Overview

The AI matching feature uses **Azure OpenAI GPT-4o** with **iPLM database integration** to intelligently match unmatched VIDs to PRs when rule-based matching fails.

### How It Works

1. **Rule-Based Matching First**: 
   - Exact matching for ConfigOptions
   - Exact → partial → substring matching for ConfigVariables
   - Partial matching for VIDs

2. **AI Matching for Unmatched Items**:
   - Only processes items with "Not Found" rule-based match
   - Excludes ConfigOptions with specific patterns (ECATDevice_, ExpirationDate, etc.)
   - Fetches PR metadata from iPLM database (title, description, solution)
   - Analyzes similar matched VIDs for context
   - Generates confidence scores (0-100%)

3. **Fallback Integration**:
   - `port_PR_to_OCC.py` uses AI suggestions when rule-based PR is empty
   - Prioritizes higher confidence AI matches

### Configuration

#### Enable/Disable AI Matching

**Method 1: Edit config.txt directly**

```ini
enable_ai_matching=true   # Enable AI matching
enable_ai_matching=false  # Disable AI matching
```

**Method 2: Use toggle_ai.py script**

```powershell
# Enable AI matching
python toggle_ai.py on

# Disable AI matching
python toggle_ai.py off

# Check current status
python toggle_ai.py status
```

### Performance Characteristics

| Aspect | AI Enabled | AI Disabled |
|--------|-----------|-------------|
| **Execution Time** | 10-30 minutes | 1-2 minutes |
| **Match Accuracy** | Higher (60%+ confidence) | Lower (rule-based only) |
| **Network Required** | VPN + Database | Git only |
| **Output Files** | 7-column enhanced CSV | 4-column basic CSV |

### AI Matching Advanced Settings

Located in `ai_match_vids_iplm.py`:

```python
CONFIDENCE_THRESHOLD = 60  # Minimum confidence to suggest match
API_CALL_DELAY = 0.5       # Delay between API calls (seconds)
BATCH_SIZE = 50            # Progress save interval
MAX_RETRIES = 5            # Retry attempts for API failures
```

### Excluded ConfigOptions

AI matching automatically excludes these ConfigOption patterns:

- `ECATDevice_*`
- `ExpirationDate`
- `EthernetAddress`
- `FabHostIPAddress`
- `UniqueID`
- `*ImageVersion`

---

## Advanced Features

### 1. Module Type Filtering

VID matching excludes module type keywords to improve accuracy:

**Excluded Terms**: TM, Service, Alarm, EDA, DDS, EtherCAT, PM01-PM96, Backend, Host, UIS, CAL, Cool, Cover, Pass, Part, Port, RB, VRB, ALID, CEID, ECID, SVID, DVVAL, RcpVars, AllRcpVars, VC, TransferChamber, AtmArm

**Customization**: Add custom types to `module_types.txt`

### 2. Branch Fallback

If PRs are not found in `target_branch`, the utility automatically falls back to:
1. Master branch
2. SP branch (if configured)

### 3. Progress Saving

AI matching saves progress every 50 VIDs to prevent data loss on interruptions.

### 4. Retry Logic

API calls include exponential backoff:
- Attempt 1: Immediate
- Attempt 2: 1s delay
- Attempt 3: 2s delay
- Attempt 4: 4s delay
- Attempt 5: 8s delay

### 5. JSON Parsing Recovery

Handles malformed JSON from Azure OpenAI:
- Strips markdown code blocks (```json ... ```)
- Removes trailing commas
- Removes C-style comments (// and /* */)

---

## Troubleshooting

### Common Issues & Solutions

#### Issue 1: "Connection Error" during AI Matching

**Symptoms**: 
```
Error: Could not connect to Azure OpenAI endpoint
```

**Solutions**:
1. Verify VPN connection to Lam Research network
2. Check `certificates/config.json` has correct API key
3. Ping Azure endpoint: `https://dfapidmdev-gw.lamrc.net/`
4. Disable AI matching temporarily: `python toggle_ai.py off`

---

#### Issue 2: "Module 'pyodbc' not found"

**Symptoms**:
```
ModuleNotFoundError: No module named 'pyodbc'
```

**Solutions**:
1. Install dependencies: `pip install -r requirements.txt`
2. If still failing, install individually: `pip install pyodbc`
3. Ensure using Python 3 environment

---

#### Issue 3: iPLM Database Connection Failure

**Symptoms**:
```
Error connecting to iPLM database
```

**Solutions**:
1. Verify SAP HANA ODBC driver installed
2. Check DSN configuration: `AXP-HANA`
3. Test database connectivity separately
4. Ensure VPN connected

---

#### Issue 4: "OCC file not found"

**Symptoms**:
```
FileNotFoundError: [Errno 2] No such file or directory
```

**Solutions**:
1. Verify `occ` path in `config.txt` is absolute path
2. Check file exists at specified location
3. Use forward slashes or double backslashes: `C:\\path\\to\\file.xlsx`

---

#### Issue 5: Empty PR Mappings

**Symptoms**:
Many VIDs show "Not Found" in Output_PR_Map.csv

**Solutions**:
1. Enable AI matching: `python toggle_ai.py on`
2. Verify `target_branch` in `config.txt` is correct
3. Check Git repository access
4. Review `prList.txt` to ensure PRs were extracted

---

#### Issue 6: Python Command Not Found

**Symptoms**:
```
'python' is not recognized as an internal or external command
```

**Solutions**:
1. Use `py` instead of `python`: `py app.py`
2. Add Python to PATH environment variable
3. Reinstall Python with "Add to PATH" option

---

#### Issue 7: AI Matching Takes Too Long

**Symptoms**:
AI matching runs for 30+ minutes

**Solutions**:
1. Reduce `BATCH_SIZE` in `ai_match_vids_iplm.py` for more frequent saves
2. Disable AI matching if speed critical: `python toggle_ai.py off`
3. Check network latency to Azure endpoint
4. Review `AI_iPLM_Matching_Report.txt` for retry patterns

---

#### Issue 8: JSON Parse Errors

**Symptoms**:
```
JSONDecodeError: Expecting value: line 1 column 1 (char 0)
```

**Solutions**:
- This should be automatically handled by JSON parsing recovery
- If persistent, check Azure OpenAI model version in `certificates/config.json`
- Verify API endpoint is correct

---

#### Issue 9: PowerPoint Generation Fails

**Symptoms**:
```
Error: template.pptx not found
```

**Solutions**:
1. Ensure `template.pptx` exists in root directory
2. Check file permissions (read access required)
3. Verify PowerPoint template is valid (open in PowerPoint)

---

#### Issue 10: Backwards Compatibility Warning

**Symptoms**:
Old scripts fail with new CSV format

**Solutions**:
- All scripts updated to use backwards-compatible CSV reading
- Uses `dict.get('column', '')` for optional columns
- Old 3-column CSVs still supported

---

### Debug Mode

Enable detailed logging by setting environment variable:

```powershell
$env:DEBUG = "1"
python app.py
```

---

## Best Practices

### 1. Configuration Management
- Keep backup of `config.txt` for different customers/platforms
- Use descriptive naming: `config_Micron_F4.txt`
- Version control configuration files

### 2. AI Matching Strategy
- **Enable AI for final deliverables**: Higher accuracy, worth the time
- **Disable AI for quick iterations**: Faster feedback during development
- Monitor `AI_iPLM_Matching_Report.txt` for insights

### 3. Data Quality
- Ensure OCC file is up-to-date before extraction
- Verify VID names don't have typos/extra spaces
- Review `vidList.txt`, `COList.txt`, `CVList.txt` after extraction

### 4. Output Review
- Always review `Output_PR_Map.csv` for "Not Found" entries
- Check AI confidence scores in `Output_PR_Map_AI_iPLM_Enhanced.csv`
- Validate PR mappings in `{occ_filename}_mapped.xlsx` before delivery

### 5. Performance Optimization
- Use `target_branch` to limit Git search scope
- Exclude added VIDs if not needed: `exclude_added_vids=true`
- Run during off-peak hours if network is slow

---

## Quick Reference Card

### Essential Commands

```powershell
# Full workflow execution
python app.py

# Enable AI matching
python toggle_ai.py on

# Disable AI matching
python toggle_ai.py off

# Check AI status
python toggle_ai.py status

# Individual script execution
python extract_VIDList_OCC.py      # Step 1: Extract VIDs
python vidPRextract.py             # Step 2: Match PRs
python port_PR_to_OCC.py           # Step 3: Update OCC
python vidListCountSummary.py      # Step 4: Summary slides
python processMapVIDs_generateReport.py  # Step 5: Delta Report
```

### Key Files

| File | Purpose |
|------|---------|
| `config.txt` | Main configuration |
| `certificates/config.json` | Azure OpenAI credentials |
| `template.pptx` | PowerPoint template |
| `requirements.txt` | Python dependencies |
| `Output_PR_Map.csv` | Rule-based matching results |
| `Output_PR_Map_AI_iPLM_Enhanced.csv` | AI-enhanced results |
| `DeltaReport.pptx` | Final deliverable |

### Critical Paths

- **OCC Input**: As specified in `config.txt` (`occ` parameter)
- **Deliverables**: `./results/vid_summary_docs/` and root directory
- **Logs**: `AI_iPLM_Matching_Report.txt`
- **Intermediate**: `vidList.txt`, `COList.txt`, `CVList.txt`, `prList.txt`

---

## Support & Contact

For issues not covered in this guide:

1. Check existing documentation:
   - `AI_CONFIG_GUIDE.md` - AI feature details
   - `MIGRATION_GUIDE.md` - Upgrade instructions
   - `WORKFLOW_DIAGRAM.md` - Process flow diagrams
   - `COMPLETE_SUMMARY.md` - Technical specifications

2. Review log files:
   - `AI_iPLM_Matching_Report.txt`
   - PowerShell terminal output

3. Contact:
   - Internal Lam Research IT support for Azure/database access
   - Tool maintainer for script issues

---

## Appendix

### A. ConfigOption Exclusion Patterns

Complete list of excluded ConfigOption patterns for AI matching:

```python
CO_EXCLUDE_TERMS = [
    'ECATDevice_',
    'ExpirationDate',
    'EthernetAddress',
    'FabHostIPAddress',
    'UniqueID',
    'ImageVersion'
]
```

### B. Module Type Keywords

Complete list of module types excluded from VID matching:

```
TM, Service, Alarm, EDA, DDS, EtherCAT, Backend, Host, UIS, CAL,
Cool, Cover, Pass, Part, Port, RB, VRB, ALID, CEID, ECID, SVID,
DVVAL, RcpVars, AllRcpVars, VC, TransferChamber, AtmArm,
PM01-PM96 (all numbered PM variants)
```

### C. CSV Output Formats

**Output_PR_Map.csv (4 columns)**:
```csv
VID Name,Match,PR Name,Data Type
AirLock1,Exact,PR123456,VID
ConfigVar1,Partial,PR789012,CV
ConfigOpt1,Not Found,,CO
```

**Output_PR_Map_AI_iPLM_Enhanced.csv (7 columns)**:
```csv
VID Name,Rule-Based Match,Rule-Based PR,Data Type,AI Suggested PR,AI Confidence Score,AI Reasoning
AirLock1,Exact,PR123456,VID,,,
UnmatchedVID,Not Found,,VID,PR345678,85.0,Similar to matched VID pattern...
```

### D. Environment Variables

Optional environment variables for advanced control:

| Variable | Purpose | Default |
|----------|---------|---------|
| `DEBUG` | Enable verbose logging | `0` (disabled) |
| `PYTHONPATH` | Python module search path | Current directory |

---

**Document Version**: 1.0  
**Last Updated**: 2024  
**Utility Version**: vidPRextract v3 with AI integration  
**Target Audience**: Lam Research Release Engineers, Software Validation Teams
