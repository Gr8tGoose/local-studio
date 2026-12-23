on run
    set supportPath to (POSIX path of (path to application support from user domain)) & "Local Studio/"
    set pythonPath to (POSIX path of (path to home folder)) & "ComfyUI-Installs/ComfyUI/standalone-env/bin/python"
    try
        do shell script "curl -fsS --max-time 2 http://127.0.0.1:8190/api/state >/dev/null"
    on error
        do shell script "nohup " & quoted form of pythonPath & " " & quoted form of (supportPath & "server.py") & " >> " & quoted form of (supportPath & "studio.log") & " 2>&1 < /dev/null &"
        delay 2
    end try
    open location "http://127.0.0.1:8190"
end run
