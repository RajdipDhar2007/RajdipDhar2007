# Hourly kick for the profile workflows (GitHub's own cron is throttled to every 5-9h).
$gh = (Get-Command gh -ErrorAction Stop).Source
foreach ($w in 'greeting.yml','3d-chart.yml','featured.yml','stats.yml') {
  & $gh workflow run $w --repo RajdipDhar2007/RajdipDhar2007 | Out-Null
}
