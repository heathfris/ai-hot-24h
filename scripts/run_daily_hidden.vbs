Option Explicit

Dim shell, fso, skillRoot, runner, slot, command, exitCode
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

If WScript.Arguments.Count <> 1 Then
  WScript.Echo "Usage: run_daily_hidden.vbs morning|evening"
  WScript.Quit 2
End If

slot = LCase(WScript.Arguments(0))
If slot <> "morning" And slot <> "evening" Then
  WScript.Echo "Slot must be morning or evening"
  WScript.Quit 2
End If

skillRoot = fso.GetParentFolderName(WScript.ScriptFullName)
runner = fso.BuildPath(skillRoot, "run_daily.ps1")
If Not fso.FileExists(runner) Then
  WScript.Echo "Runner is missing: " & runner
  WScript.Quit 1
End If

command = "powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File """ & runner & """ -Slot " & slot
exitCode = shell.Run(command, 0, True)
WScript.Quit exitCode
