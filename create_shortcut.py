import os
import subprocess

def create_desktop_shortcut():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    bat_path = os.path.join(script_dir, "start.bat")
    
    # Check if start.bat exists
    if not os.path.exists(bat_path):
        print(f"Error: Launcher batch file not found at {bat_path}")
        return

    # Escaping backslashes for VBScript
    bat_path_esc = bat_path.replace("\\", "\\\\")
    script_dir_esc = script_dir.replace("\\", "\\\\")
    
    vbs_content = f"""
Set oWS = WScript.CreateObject("WScript.Shell")
sLinkFile = oWS.SpecialFolders("Desktop") & "\\DIP Study Buddy.lnk"
Set oLink = oWS.CreateShortcut(sLinkFile)
oLink.TargetPath = "{bat_path_esc}"
oLink.WorkingDirectory = "{script_dir_esc}"
oLink.Description = "Digital Image Processing RAG Study Buddy Agent"
oLink.IconLocation = "shell32.dll, 14"
oLink.Save
"""
    
    vbs_path = os.path.join(script_dir, "create_shortcut.vbs")
    try:
        with open(vbs_path, "w", encoding="utf-8") as f:
            f.write(vbs_content)
        
        # Execute VBScript
        subprocess.check_call(["cscript.exe", "//Nologo", vbs_path])
        print("Desktop shortcut 'DIP Study Buddy' has been successfully created!")
    except Exception as e:
        print(f"Error creating shortcut: {e}")
    finally:
        if os.path.exists(vbs_path):
            try:
                os.remove(vbs_path)
            except Exception:
                pass

if __name__ == "__main__":
    create_desktop_shortcut()
