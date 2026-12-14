Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "D:\christina\07_Desktop_App"
WshShell.Run """D:\christina\07_Desktop_App\node_modules\electron\dist\electron.exe"" .", 0, False
