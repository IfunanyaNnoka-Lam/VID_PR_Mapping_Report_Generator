import json
import requests
import pickle
import subprocess
import re
import pandas as pd
from openpyxl import load_workbook

def read_config_file(config_path='config.txt'):
    """Read config.txt file and return configuration as dictionary"""
    config = {}
    try:
        with open(config_path, 'r') as f:
            for line in f:
                line = line.strip()
                if '=' in line and not line.startswith('#'):
                    key, value = line.split('=', 1)
                    config[key.strip()] = value.strip()
    except FileNotFoundError:
        print(f"Warning: {config_path} not found. Using default branch 'master'.")
    return config

def get_target_branch():
    """Get target branch from config.txt or derive from target_sw value"""
    config = read_config_file()
    
    if 'target_branch' in config and config['target_branch']:
        return config['target_branch']
    
    if 'target_sw' in config and config['target_sw']:
        target_sw = config['target_sw']
        match = re.search(r'(SP\d+)', target_sw)
        if match:
            return match.group(1)
    
    return 'master'

def phabCode_page(prompt):
    PHABRICATOR_URL = "https://phab.fremont.lamrc.net"

    CONDUIT_METHOD_COMMITS = "diffusion.commit.search"
    CONDUIT_METHOD_DIFFS = "differential.diff.search"
    CONDUIT_METHOD_QUERYDIFFS = "differential.query"
    CONDUIT_METHOD_RAWDIFF = "diffusion.rawdiffquery"
    CONDUIT_METHOD_FILEINFO = "file.search"
    raw_diff_contents = []

    def fetch_commit_message(pr_number, api_token, target_branch):
        api_endpoint = f'{PHABRICATOR_URL}/api/{CONDUIT_METHOD_COMMITS}'

        data = {
            'api.token': api_token,
            'constraints[repositories][0]': "PHID-REPO-3s7btpflei5mmbkrttko",
            'constraints[ancestorsOf][0]': target_branch,
            'constraints[query]': pr_number,
        }

        response = requests.post(api_endpoint, data=data, verify='./certificates/phab-ssl.pem')

        if response.status_code != 200:
            print("API request failed.")
            return

        response_data = response.json()
        commit_data = response_data["result"]["data"]
        commit_message = [commit["fields"]["message"] for commit in commit_data]
        diff_ids = [commit["fields"]["identifier"] for commit in commit_data]
        repo_ids = [commit["fields"]["repositoryPHID"] for commit in commit_data]
        return diff_ids, repo_ids, commit_message

    def fetch_diff_contents(diff_phid, api_token, repo_phid):
        api_endpoint = f'{PHABRICATOR_URL}/api/{CONDUIT_METHOD_RAWDIFF}'

        data = {
            'api.token': api_token,
            'commit': diff_phid,
            'repository': repo_phid
        }

        response = requests.post(api_endpoint, data=data, verify='./certificates/phab-ssl.pem')
        if response.status_code != 200:
            print("API request failed.")
            return
        response_data = response.json()
        file_id = response_data["result"]["filePHID"]
        return file_id

    def fetch_file_info(file_phid, api_token):
        api_endpoint = f'{PHABRICATOR_URL}/api/{CONDUIT_METHOD_FILEINFO}'

        data = {
            'api.token': api_token,
            'constraints[phids][0]': file_phid,
        }

        response = requests.post(api_endpoint, data=data, verify='./certificates/phab-ssl.pem')
        if response.status_code != 200:
            print("API request failed.")
            return
        response_data = response.json()
        return response_data

    def fetch_file_content(api_token, file_phid):
        file_info = fetch_file_info(file_phid, api_token)
        file_data_uri = file_info['result']['data'][0]['fields']['dataURI']

        headers = {
            'Authorization': 'Bearer {0}'.format(api_token)
        }

        response = requests.get(file_data_uri, headers=headers, verify='./certificates/phab-ssl.pem')

        if response.status_code != 200:
            print("File content request failed.")
            return

        content = response.text
        return content

    def filter_diff(diff_contents):
        lines = diff_contents.split('\n')
        filtered_lines = []
        isFound=False
        count=0
        prevCount=0
        for line in lines:
            if line.startswith("diff --git "):
                isFound=False
                file_name = line.split(" ")[2]
                if ".def" not in file_name and ".png" not in file_name:
                    filtered_lines.append(line)
                    isFound=True
            elif re.match("^[+-][^+-]", line) and isFound:
                if prevCount+1 != count and "updateBy" not in line and "updateDateTime" not in line:
                    if lines[count-10] not in filtered_lines:
                        filtered_lines.append(lines[count-10])
                    if lines[count-9] not in filtered_lines:
                        filtered_lines.append(lines[count-9])
                    if lines[count-8] not in filtered_lines:
                        filtered_lines.append(lines[count-8])
                    if lines[count-7] not in filtered_lines:
                        filtered_lines.append(lines[count-7])
                    if lines[count-6] not in filtered_lines:
                        filtered_lines.append(lines[count-6])
                    if lines[count-5] not in filtered_lines:
                        filtered_lines.append(lines[count-5])
                    if lines[count-4] not in filtered_lines:
                        filtered_lines.append(lines[count-4])
                    if lines[count-3] not in filtered_lines:
                        filtered_lines.append(lines[count-3])
                    if lines[count-2] not in filtered_lines:
                        filtered_lines.append(lines[count-2])
                    if lines[count-1] not in filtered_lines:
                        filtered_lines.append(lines[count-1])
                filtered_lines.append(line)
                prevCount=count
            count=count+1

        return '\n'.join(filtered_lines)

    def read_config():
        with open('./certificates/config.json', 'r') as config_file:
            config_data = json.load(config_file)
            return config_data.get('phabricator', {}).get('api_token')

    def get_api_token():
        api_token = read_config()
        if len(api_token) == 0:
            subprocess.run(['python', 'api_token_gui.py'])
            api_token = read_config()
        return api_token

    user_api_token = get_api_token()
    fallback_branch = get_target_branch()

    diff_ids, repo_ids, commit_message = fetch_commit_message(prompt, user_api_token, "master")
    
    if not diff_ids or len(diff_ids) == 0:
        print(f"  No results from 'master', trying '{fallback_branch}'...")
        diff_ids, repo_ids, commit_message = fetch_commit_message(prompt, user_api_token, fallback_branch)
    
    for i in range(len(diff_ids)):
        file_id = fetch_diff_contents(diff_ids[i], user_api_token, repo_ids[i])
        raw_diff_contents.append(filter_diff(fetch_file_content(user_api_token, file_id)))

    phab_mess=""
    index=0
    for msg in commit_message:
        phab_mess=phab_mess+msg+"\n"+raw_diff_contents[index]+"\n-----------------------------------------------------------------\n"
        index=index+1

    return phab_mess


a = open("prList.txt", "r")
prList = [line.strip() for line in a]
a.close()

with open("Output_code_diff.txt", "w", encoding="utf-8") as a:
    a.write("")

for prs in prList:
    print("Fetching Checkin details for " + prs + "...")
    with open("Output_code_diff.txt", "a", encoding="utf-8") as a:
        a.write(phabCode_page(prs) + "\n")

print("Completed!!")