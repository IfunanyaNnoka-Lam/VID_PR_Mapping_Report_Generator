import subprocess
import threading
import time

def run_script(script_name):
    try:
        subprocess.run(["python", script_name], check=True)
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        # If python fails, try with py (Python 3 launcher)
        try:
            subprocess.run(["py", script_name], check=True)
        except subprocess.CalledProcessError as e:
            print("Error while running " + script_name + ": " + str(e))
def main():
    
    thread1 = threading.Thread(target=run_script, args=("extract_VIDList_OCC.py",))
    thread2 = threading.Thread(target=run_script, args=("fetchCodeDiff.py",))
    thread3 = threading.Thread(target=run_script, args=("ppt_slide_edit.py",))

    
    thread1.start()
    thread2.start()
    thread3.start()

    thread1.join()
    thread2.join()
    thread3.join()

    run_script("vidPRextract.py")
    run_script("port_PR_to_OCC.py")
    run_script("vidListCountSummary.py")
    run_script("processMapVIDs_generateReport.py")

    
if __name__ == "__main__":
    main()
