#Requires -Version 5.1
[CmdletBinding()]
param([switch]$NoBuild)

$ErrorActionPreference = 'Stop'

function New-RandomHex([int]$Length) {
    $bytes = [byte[]]::new($Length)
    $generator = [Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $generator.GetBytes($bytes)
        return [BitConverter]::ToString($bytes).Replace('-', '').ToLowerInvariant()
    } finally {
        $generator.Dispose()
    }
}

function Initialize-TicketEnvironment {
    $target = Join-Path $PSScriptRoot '.env'
    if (Test-Path -LiteralPath $target) {
        Write-Host 'Reusing the existing .env.'
        if (Select-String -LiteralPath $target -Quiet -Pattern '^SECRET_KEY=change_this_to_a_long_random_secret') {
            Write-Warning 'Replace the example SECRET_KEY before deployment.'
        }
        return
    }

    $template = Get-Content -LiteralPath (Join-Path $PSScriptRoot '.env.example') -Encoding UTF8
    $password = New-RandomHex 24
    $lines = @(
        'TICKET_BIND_IP=127.0.0.1'
        "TICKET_DB_PASSWORD=$password"
        "DATABASE_URL=postgresql+asyncpg://admin:$password@postgres:5432/mydb"
        "SECRET_KEY=$(New-RandomHex 48)"
        $template | Where-Object { $_ -notmatch '^(DATABASE_URL|SECRET_KEY|TICKET_BIND_IP|TICKET_DB_PASSWORD)=' }
    )

    # Restrict the empty file first, then publish it without replacing an existing .env.
    $temp = Join-Path $PSScriptRoot ('.env.setup.' + [Guid]::NewGuid().ToString('N'))
    [IO.File]::Open($temp, [IO.FileMode]::CreateNew).Dispose()
    try {
        if ([Environment]::OSVersion.Platform -eq [PlatformID]::Win32NT) {
            $acl = Get-Acl -LiteralPath $temp
            $acl.SetAccessRuleProtection($true, $false)
            $owner = [Security.Principal.WindowsIdentity]::GetCurrent().User
            $acl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new($owner, 'FullControl', 'Allow'))
            Set-Acl -LiteralPath $temp -AclObject $acl
        } else {
            & chmod 600 $temp
            if ($LASTEXITCODE -ne 0) { throw 'Cannot restrict access to .env.' }
        }
        [IO.File]::WriteAllLines($temp, [string[]]$lines, [Text.UTF8Encoding]::new($false))
        [IO.File]::Move($temp, $target)
    } finally {
        if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp -Force }
    }
    Write-Host 'Created .env. Keep a private backup together with your database.'
}

Push-Location -LiteralPath $PSScriptRoot
try {
    if (-not (Get-Command docker -CommandType Application -ErrorAction SilentlyContinue)) {
        throw 'Install Docker Desktop with Linux containers, then reopen your terminal.'
    }
    docker compose version | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Docker Compose v2 is required.' }
    $engine = docker info --format '{{.OSType}}'
    if ($LASTEXITCODE -ne 0) { throw 'Start Docker Desktop and retry.' }
    if ($engine -ne 'linux') { throw 'Switch Docker Desktop to Linux containers and retry.' }

    Initialize-TicketEnvironment
    $mode = if ($NoBuild) { '--no-build' } else { '--build' }
    docker compose up $mode -d --wait --wait-timeout 180
    if ($LASTEXITCODE -ne 0) {
        throw 'Startup failed. Check docker compose ps and docker compose logs --tail=80 app panel postgres redis'
    }
    docker compose exec app python -m create_superuser --if-needed
    if ($LASTEXITCODE -ne 0) { throw 'Setup incomplete. Retry with: .\setup.cmd --no-build' }

    Write-Host 'Sign in with your staff username and password at http://127.0.0.1:9002'
} catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 1
} finally {
    Pop-Location
}
