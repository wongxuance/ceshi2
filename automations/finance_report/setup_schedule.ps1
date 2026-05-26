Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  财经信息自动化 - 计划任务安装" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

$PythonPath = "D:\Program Files\python\python.exe"
$ScriptPath = "D:\work\codex\智慧乡村\automations\finance_report\run_automation.py"
$TaskName = "FinanceReportAutomation"

# 检查是否已存在
$existing = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if ($existing) {
    Write-Host "发现已有任务，正在删除..." -ForegroundColor Yellow
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
}

# 创建任务 (每天早上8:00和晚上20:00)
$action1 = New-ScheduledTaskAction -Execute $PythonPath -Argument "`"$ScriptPath`""
$trigger1 = New-ScheduledTaskTrigger -Daily -At 08:00
$trigger2 = New-ScheduledTaskTrigger -Daily -At 20:00

$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

$principal = New-ScheduledTaskPrincipal -UserId "SYSTEM" -LogonType ServiceAccount -RunLevel Highest

Register-ScheduledTask -TaskName $TaskName `
    -Action $action1 `
    -Trigger $trigger1, $trigger2 `
    -Settings $settings `
    -Principal $principal `
    -Description "财经信息日报自动化 - 每日8:00/20:00生成并发送邮件报告"

Write-Host ""
Write-Host "✅ 计划任务已创建!" -ForegroundColor Green
Write-Host "   任务名称: $TaskName" -ForegroundColor Green
Write-Host "   运行时间: 每日 08:00 和 20:00" -ForegroundColor Green
Write-Host ""

# 显示任务信息
Get-ScheduledTask -TaskName $TaskName | Format-List TaskName, State, Description

Write-Host ""
Write-Host "下一步: 配置邮件发送参数" -ForegroundColor Yellow
Write-Host "运行: python `"$ScriptPath`"" -ForegroundColor Yellow
Write-Host "按照提示输入 Gmail 邮箱和应用密码" -ForegroundColor Yellow
