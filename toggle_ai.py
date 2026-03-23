"""
Quick toggle script for AI matching configuration
Usage: py toggle_ai.py [on|off]
"""
import sys

def toggle_ai_matching(enable=True):
    """Toggle AI matching in config.txt"""
    
    # Read current config
    try:
        with open("config.txt", "r", encoding="utf-8") as f:
            lines = f.readlines()
    except FileNotFoundError:
        print("❌ Error: config.txt not found")
        return
    
    # Check if enable_ai_matching exists
    found = False
    new_lines = []
    
    for line in lines:
        if line.strip().lower().startswith("enable_ai_matching="):
            new_lines.append(f"enable_ai_matching={'true' if enable else 'false'}\n")
            found = True
        else:
            new_lines.append(line)
    
    # If not found, add it
    if not found:
        new_lines.append(f"enable_ai_matching={'true' if enable else 'false'}\n")
    
    # Write back
    with open("config.txt", "w", encoding="utf-8") as f:
        f.writelines(new_lines)
    
    status = "✅ ENABLED" if enable else "❌ DISABLED"
    print(f"{status} - AI matching is now {'ON' if enable else 'OFF'}")
    print(f"\nUpdated config.txt:")
    print(f"  enable_ai_matching={'true' if enable else 'false'}")

def show_current_status():
    """Show current AI matching status"""
    try:
        with open("config.txt", "r", encoding="utf-8") as f:
            for line in f:
                if line.strip().lower().startswith("enable_ai_matching="):
                    value = line.split("=", 1)[1].strip().lower()
                    enabled = value in ["true", "yes", "1", "on", "enabled"]
                    status = "✅ ENABLED" if enabled else "❌ DISABLED"
                    print(f"Current status: {status}")
                    print(f"  Setting: {line.strip()}")
                    return
        
        # Not found - default is enabled
        print("Current status: ✅ ENABLED (default)")
        print("  Setting: Not specified in config.txt (uses default)")
        
    except FileNotFoundError:
        print("❌ Error: config.txt not found")

if __name__ == "__main__":
    print("=" * 60)
    print("AI Matching Configuration Toggle")
    print("=" * 60)
    
    if len(sys.argv) > 1:
        arg = sys.argv[1].lower()
        
        if arg in ["status", "check", "show"]:
            show_current_status()
        elif arg in ["on", "enable", "true", "yes", "1"]:
            toggle_ai_matching(True)
        elif arg in ["off", "disable", "false", "no", "0"]:
            toggle_ai_matching(False)
        else:
            print("❌ Invalid argument")
            print("\nUsage: py toggle_ai.py [command]")
            print("\nCommands:")
            print("  on      - Enable AI matching")
            print("  off     - Disable AI matching")
            print("  status  - Show current status")
            print("\nExamples:")
            print("  py toggle_ai.py on")
            print("  py toggle_ai.py off")
            print("  py toggle_ai.py status")
    else:
        print("\nUsage: py toggle_ai.py [command]")
        print("\nCommands:")
        print("  on      - Enable AI matching")
        print("  off     - Disable AI matching")
        print("  status  - Show current status")
        print("\nExamples:")
        print("  py toggle_ai.py on      # Turn on AI matching")
        print("  py toggle_ai.py off     # Turn off AI matching")
        print("  py toggle_ai.py status  # Check if it's enabled")
        print("\n" + "-" * 60)
        show_current_status()
