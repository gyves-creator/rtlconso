# À lancer UNE fois (clic droit → Exécuter avec PowerShell) : crée la tâche planifiée
# qui met à jour rtlconso_en_cours.txt sur le Bureau toutes les 30 minutes.
$script = Join-Path $PSScriptRoot "rtlconso_en_cours.ps1"
$action  = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$script`""
$declencheur = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 30)
Register-ScheduledTask -TaskName "Le Fil Conso - articles en cours" -Action $action -Trigger $declencheur -Force | Out-Null
& $script
Write-Host "Tâche créée. Le fichier rtlconso_en_cours.txt est sur votre Bureau."
