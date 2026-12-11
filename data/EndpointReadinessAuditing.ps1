[CmdletBinding()]
param(
    [string]$OutputPath = "$env:TEMP\endpoint-readiness-audit.json",
    [int]$RecentErrorHours = 24
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Get-OsInventory {
    $os = Get-CimInstance -ClassName Win32_OperatingSystem
    $computer = Get-CimInstance -ClassName Win32_ComputerSystem

    [pscustomobject]@{
        ComputerName = $env:COMPUTERNAME
        UserName = $env:USERNAME    
        Manufacturer = $computer.Manufacturer
        Model = $computer.Model
        OperatingSystem = $os.Caption
        Version = $os.Version
        BuildNumber = $os.BuildNumber
        LastBootTime = $os.LastBootUpTime
        FreeMemoryGB = [math]::Round($os.FreePhysicalMemory / 1MB, 2)
    }
}

function Get-ServiceHealth {
    $requiredServices = @(
        "EventLog",
        "Winmgmt",
        "LanmanWorkstation",
        "Schedule",
        "BITS"
    )

    foreach ($serviceName in $requiredServices) {
        $service = Get-Service -Name $serviceName -ErrorAction SilentlyContinue

        [pscustomobject]@{
            Name = $serviceName
            Exists = $null -ne $service
            Status = if ($null -ne $service) {
                $service.Status.ToString()
            }
            else {
                "NotInstalled"
            }
            StartType = if ($null -ne $service) {
                $service.StartType.ToString()
            }
            else {
                "Unknown"
            }
            Compliance = if ($null -ne $service -and $service.Status -eq "Running") {
                "Healthy"
            }
            else {
                "Review"
            }
        }
    }
}

function Invoke-EndpointReadinessAudit {
    param(
        [string]$Destination,
        [int]$ErrorLookbackHours
    )

    $audit = [ordered]@{
        GeneratedAt = Get-Date
        Computer = Get-OsInventory
        Services = @(Get-ServiceHealth)
    }

    $audit |
        ConvertTo-Json -Depth 8 |
        Set-Content -Path $Destination -Encoding UTF8

    [pscustomobject]@{
        OutputPath = $Destination
        GeneratedAt = $audit.GeneratedAt
        ServiceCount = $audit.Services.Count
    }
}

Invoke-EndpointReadinessAudit `
    -Destination $OutputPath `
    -ErrorLookbackHours $RecentErrorHours