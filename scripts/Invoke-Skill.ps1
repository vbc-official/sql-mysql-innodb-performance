<#
.SYNOPSIS
PowerShell runner for standalone skill repository sql-mysql-innodb-performance.
#>
[CmdletBinding()]
param(
    [ValidateSet('Info', 'Checklist', 'Template', 'Validate', 'InstallLocal')]
    [string]$Mode = 'Info',
    [string]$Path = '',
    [string]$TargetDir = '.agents/skills/sql-mysql-innodb-performance'
)

$ErrorActionPreference = 'Stop'
$SkillId = '062'
$SkillSlug = 'sql-mysql-innodb-performance'
$RepoUrl = 'https://github.com/vbc-official/sql-mysql-innodb-performance.git'

$RequiredInputs = @(
    @{ Field = 'MySQL Version & Config'; Detail = 'Output of SHOW VARIABLES LIKE ''innodb_%'' and transaction_isolation.' },
    @{ Field = 'InnoDB Status & Metrics'; Detail = 'SHOW ENGINE INNODB STATUS and performance_schema lock/wait summaries.' },
    @{ Field = 'Schema & Primary Keys'; Detail = 'SHOW CREATE TABLE for hot tables including PK types and secondary indexes.' },
    @{ Field = 'Host Resources'; Detail = 'Total RAM, vCPU, and NVMe/SSD IOPS capacity.' }
)
$Checklist = @(
    'Tuned my.cnf / parameter group diff (buffer pool, redo log, flush, isolation).',
    'Clustered PK and secondary index optimization DDL.',
    'Deadlock root-cause analysis from INNODB STATUS / data_locks.',
    'Online DDL execution plan (INSTANT/INPLACE or gh-ost).'
)

switch ($Mode) {
    'Info' {
        [PSCustomObject]@{
            Id = $SkillId
            Slug = $SkillSlug
            Title = 'MySQL InnoDB Buffer Pool, Index, and Lock Contention Tuning'
            Category = 'Database & SQL Engineering'
            RequiredInputs = $RequiredInputs.Count
            ChecklistItems = $Checklist.Count
            CloneCommand = "git clone $RepoUrl $TargetDir"
        } | Format-List
    }
    'Checklist' {
        for ($i = 0; $i -lt $Checklist.Count; $i++) {
            Write-Output ("{0}. [ ] {1}" -f ($i + 1), $Checklist[$i])
        }
    }
    'Template' {
        $outPath = if ($Path) { $Path } else { "$SkillSlug-input.json" }
        $tpl = [ordered]@{}
        foreach ($item in $RequiredInputs) { $tpl[$item.Field] = '' }
        $tpl | ConvertTo-Json -Depth 4 | Set-Content -Path $outPath -Encoding UTF8
        Write-Output "Created template at $outPath"
    }
    'Validate' {
        if (-not $Path -or -not (Test-Path $Path)) { throw "Provide an existing JSON file via -Path." }
        $payload = Get-Content -Path $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        $missing = @()
        $present = @()
        foreach ($item in $RequiredInputs) {
            $f = $item.Field
            $val = $payload.$f
            if ($null -eq $val -or [string]::IsNullOrWhiteSpace([string]$val)) { $missing += $f } else { $present += $f }
        }
        [PSCustomObject]@{ Skill = $SkillSlug; Ready = ($missing.Count -eq 0); Present = $present; Missing = $missing } | ConvertTo-Json -Depth 4
        if ($missing.Count -gt 0) { exit 2 }
    }
    'InstallLocal' {
        git clone $RepoUrl $TargetDir
    }
}
