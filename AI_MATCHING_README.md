# AI-Based VID to PR Matching

This directory contains AI-powered scripts to automatically match unmatched VIDs to PRs using **Azure OpenAI**.

## **IMPORTANT: Azure OpenAI Configuration**

This system uses **Lam Research's internal Azure OpenAI endpoint**, not the public OpenAI API. The configuration is already set up in `certificates/config.json`:

```json
{
    "openai": {
        "api_key": "your-lam-azure-key",
        "api_base": "https://dfapidmdev-gw.lamrc.net/"
    }
}
```

✅ **No additional setup required** - the system automatically uses the Azure endpoint.

## Scripts

### 1. `ai_match_vids.py` (Basic AI Matching)
Uses OpenAI's GPT-4 to suggest PR matches based on:
- Similar VIDs that were successfully matched
- Pattern analysis of VID names
- Frequency of PRs in the dataset

**Usage:**
```bash
py ai_match_vids.py
```

**Output:**
- `Output_PR_Map_AI_Enhanced.csv` - Original CSV with AI suggestions added
- `AI_Matching_Report.txt` - Detailed report of all suggestions

### 2. `ai_match_vids_iplm.py` (Enhanced with iPLM)
Enhanced version that also fetches PR details from iPLM database to provide better context.

**Usage:**
```bash
py ai_match_vids_iplm.py
```

**Output:**
- `Output_PR_Map_AI_iPLM_Enhanced.csv` - Enhanced CSV with AI + iPLM suggestions
- `AI_iPLM_Matching_Report.txt` - Detailed report

## Configuration

### OpenAI API Key
The Azure OpenAI configuration is already in `certificates/config.json`. **You should not need to modify this.**

If you need to update it:
```json
{
    "openai": {
        "api_key": "your-azure-key",
        "api_base": "https://dfapidmdev-gw.lamrc.net/"
    },
    "phabricator": {
        "api_token": "..."
    }
}
```

### ConfigOption Exclusions
The following ConfigOption terms are **automatically excluded** from AI matching (they are system-specific and shouldn't be matched):
- `ECATDevice_*`
- `ExpirationDate`
- `EthernetAddress`
- `FabHostIPAddress`
- `UniqueID`
- `ImageVersion`

These exclusions are applied in `vidPRextract.py` when determining which VIDs are eligible for AI matching.

### Confidence Threshold
Adjust the confidence threshold in the scripts (default: 60%):
```python
CONFIDENCE_THRESHOLD = 60  # Only include suggestions with ≥60% confidence
```

## How It Works

### 1. Load Existing Mappings
The script reads `Output_PR_Map.csv` and separates VIDs into:
- **Matched**: VIDs that already have PRs
- **Unmatched**: VIDs without PRs

### 2. Find Similar VIDs
For each unmatched VID, the script finds similar successfully-matched VIDs using:
- Substring matching
- Common prefixes/suffixes
- Word overlap
- Character similarity

### 3. Build Context
The script analyzes:
- Which PRs are most commonly used
- What VIDs each PR is associated with
- Patterns in VID naming

### 4. AI Analysis (ai_match_vids.py)
GPT-4 analyzes:
- The unmatched VID name
- Similar matched VIDs and their PRs
- PR frequency patterns
- VID naming conventions

### 5. Enhanced AI Analysis (ai_match_vids_iplm.py)
Additionally fetches from iPLM:
- PR titles
- PR descriptions
- PR suggested solutions
- Product information
- VIDs mentioned in PR checkin messages

### 6. Generate Suggestions
AI provides:
- Suggested PR(s)
- Confidence score (0-100%)
- Reasoning explanation
- Alternative PR suggestions
- VID category classification

## Output Format

### Enhanced CSV Columns
- `VID Name` - Original VID
- `Match` - Original match (if any)
- `PR Name` - Original PR (if any)
- `AI Suggested PR` - AI's suggested PR
- `AI Confidence` - Confidence percentage
- `AI Reasoning` - Why this PR was suggested

### Report Format
```
VID: BiasRFFrequencyPresetDefault
  Suggested PR: PR-123456
  Confidence: 85%
  Reasoning: This VID relates to RF frequency settings and PR-123456 
             addresses RF frequency configuration changes. Similar VIDs 
             like RFFrequencyMax were also mapped to this PR.
  Alternatives: PR-123457, PR-123458
```

## Best Practices

1. **Review AI Suggestions**: Always manually review suggestions before applying
2. **Check Confidence**: Focus on suggestions with ≥70% confidence
3. **Verify Context**: Cross-reference with PR descriptions in iPLM
4. **Iterative Process**: Run the script after manual corrections to improve future matches
5. **Backup Data**: Keep backups of your original CSV files

## Tuning Parameters

### Similarity Threshold
In `ai_match_vids.py`, adjust the similarity cutoff:
```python
if similarity > 0.3:  # Only consider if similarity > 30%
```

### Number of Similar VIDs
Show more/fewer similar VIDs to AI:
```python
similar = find_similar_vids(vid, matched, top_n=10)  # Default: 10
```

### AI Model
Switch between models for speed/accuracy tradeoff:
```python
model="gpt-4o"        # Best quality, slower, more expensive
model="gpt-4o-mini"   # Good balance
model="gpt-3.5-turbo" # Faster, cheaper, less accurate
```

### Temperature
Control AI creativity/consistency:
```python
temperature=0.3  # Lower = more consistent, Higher = more creative
```

## Troubleshooting

### "OpenAI API key not found"
- Add your API key to `certificates/config.json`

### "Could not fetch iPLM data"
- Check VPN connection
- Verify HANA database credentials
- Install pyodbc: `py -m pip install pyodbc`

### "No similar VIDs found"
- Normal for very unique VIDs
- AI will still attempt matching based on name patterns and PR frequency

### Low confidence scores
- Indicates uncertain matches
- Consider manual investigation
- May need more training data (matched VIDs)

## Cost Estimation

OpenAI API costs (approximate):
- GPT-4: ~$0.03 per VID
- GPT-4-mini: ~$0.003 per VID
- GPT-3.5-turbo: ~$0.001 per VID

Example: 100 unmatched VIDs with GPT-4o ≈ $3.00

## Integration with Workflow

Add to `app.py`:
```python
# After vidPRextract.py completes
run_script("ai_match_vids_iplm.py")
```

Or run manually:
```bash
py app.py           # Run main workflow
py ai_match_vids_iplm.py  # Then run AI matching
```
