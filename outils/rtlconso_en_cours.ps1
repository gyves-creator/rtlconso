# Met à jour le fichier « rtlconso_en_cours.txt » sur le Bureau :
# les nouvelles adresses d'articles de rtlconso.fr, regroupées par jour (le plus récent en haut).
# Lancé automatiquement par la tâche planifiée créée avec installer_tache.ps1.
$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$jours = @("dimanche","lundi","mardi","mercredi","jeudi","vendredi","samedi")
$mois  = @("","janvier","février","mars","avril","mai","juin","juillet","août","septembre","octobre","novembre","décembre")
$bureau  = [Environment]::GetFolderPath("Desktop")
$fichier = Join-Path $bureau "rtlconso_en_cours.txt"

[xml]$plan = (Invoke-WebRequest -UseBasicParsing "https://rtlconso.fr/sitemap.xml").Content
$articles = foreach ($u in $plan.urlset.url) {
    if ($u.loc -like "*/actualite/?*" -and $u.lastmod) {
        [pscustomobject]@{ Url = $u.loc; Date = ([datetimeoffset]::Parse($u.lastmod)).ToLocalTime().DateTime }
    }
}
$lignes = New-Object System.Collections.Generic.List[string]
foreach ($groupe in ($articles | Group-Object { $_.Date.ToString("yyyy-MM-dd") } | Sort-Object Name -Descending)) {
    $d = [datetime]::ParseExact($groupe.Name, "yyyy-MM-dd", $null)
    $lignes.Add("")
    $lignes.Add("$($jours[[int]$d.DayOfWeek]) $($d.Day) $($mois[$d.Month]) $($d.Year)")
    $lignes.Add("")
    foreach ($a in ($groupe.Group | Sort-Object Date -Descending)) { $lignes.Add($a.Url) }
}
[IO.File]::WriteAllLines($fichier, $lignes, (New-Object Text.UTF8Encoding($true)))
