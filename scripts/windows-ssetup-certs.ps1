# ================================================================================
# BTHL Healthcare DaaS - Self-Signed Certificate Generation for Windows
# File: scripts\setup-certs.ps1
# Path: C:\bthl-healthcare-daas\scripts\setup-certs.ps1
#
# Description: Generates self-signed certificates for development environment
# Supports: 127.0.0.1, localhost, 0.0.0.0, and custom hostnames
#
# Usage:
#   Run as Administrator:
#   powershell -ExecutionPolicy Bypass -File C:\bthl-healthcare-daas\scripts\setup-certs.ps1
# ================================================================================

param(
    [string]$CertDir = "C:\bthl-healthcare-daas\certs",
    [int]$ValidityDays = 3650,
    [int]$KeySize = 4096
)

# Check if running as Administrator
if (-NOT ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")) {
    Write-Host "This script requires Administrator privileges." -ForegroundColor Red
    Write-Host "Please run as Administrator." -ForegroundColor Red
    exit 1
}

Write-Host "================================================" -ForegroundColor Green
Write-Host "BTHL Healthcare DaaS - Certificate Setup" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Green

# Create certificate directory
New-Item -ItemType Directory -Force -Path $CertDir | Out-Null
Set-Location $CertDir

Write-Host "`nCreating certificates in: $CertDir" -ForegroundColor Yellow

# Function to generate certificates using PowerShell cmdlets
function Generate-BTHLCertificates {
    # Define certificate parameters
    $rootCAParams = @{
        Subject = "CN=BTHL Healthcare DaaS Root CA, O=Beyond The Horizon Labs, L=Renton, S=Washington, C=US"
        KeyLength = $KeySize
        KeyAlgorithm = "RSA"
        HashAlgorithm = "SHA256"
        KeyUsage = "CertSign", "CRLSign", "DigitalSignature"
        TextExtension = @("2.5.29.19={critical}{text}CA=true")
        NotAfter = (Get-Date).AddDays($ValidityDays)
        CertStoreLocation = "Cert:\LocalMachine\My"
        KeyExportPolicy = "Exportable"
        Provider = "Microsoft Enhanced RSA and AES Cryptographic Provider"
    }
    
    Write-Host "Generating Root CA certificate..." -ForegroundColor Yellow
    $rootCA = New-SelfSignedCertificate @rootCAParams
    
    # Export Root CA
    $rootCAPath = Join-Path $CertDir "bthl-ca.crt"
    Export-Certificate -Cert $rootCA -FilePath $rootCAPath | Out-Null
    
    # Export Root CA with private key (PFX)
    $rootCAPfxPath = Join-Path $CertDir "bthl-ca.pfx"
    $rootCAPassword = ConvertTo-SecureString -String "bthl2024ca" -Force -AsPlainText
    Export-PfxCertificate -Cert $rootCA -FilePath $rootCAPfxPath -Password $rootCAPassword | Out-Null
    
    # DNS names and IPs for the certificate
    $dnsNames = @(
        "localhost",
        "bthl-healthcare-daas.local",
        "*.bthl-healthcare-daas.local",
        "dev.bthl-healthcare-daas.local",
        "api.bthl-healthcare-daas.local",
        "db.bthl-healthcare-daas.local",
        $env:COMPUTERNAME
    )
    
    $ipAddresses = @(
        "127.0.0.1",
        "::1",
        "0.0.0.0"
    )
    
    # Create server certificate parameters
    $serverParams = @{
        Subject = "CN=bthl-healthcare-daas.local, O=Beyond The Horizon Labs, L=Renton, S=Washington, C=US"
        DnsName = $dnsNames
        KeyLength = $KeySize
        KeyAlgorithm = "RSA"
        HashAlgorithm = "SHA256"
        KeyUsage = "DigitalSignature", "KeyEncipherment", "DataEncipherment"
        TextExtension = @(
            "2.5.29.37={text}1.3.6.1.5.5.7.3.1,1.3.6.1.5.5.7.3.2"  # Server Auth, Client Auth
        )
        NotAfter = (Get-Date).AddDays($ValidityDays)
        CertStoreLocation = "Cert:\LocalMachine\My"
        Signer = $rootCA
        KeyExportPolicy = "Exportable"
        Provider = "Microsoft Enhanced RSA and AES Cryptographic Provider"
    }
    
    # Add IP addresses as text extension
    $sanExtension = "2.5.29.17={text}"
    foreach ($dns in $dnsNames) {
        $sanExtension += "DNS=$dns&"
    }
    foreach ($ip in $ipAddresses) {
        $sanExtension += "IPAddress=$ip&"
    }
    $sanExtension = $sanExtension.TrimEnd("&")
    $serverParams.TextExtension += $sanExtension
    
    Write-Host "Generating server certificate..." -ForegroundColor Yellow
    $serverCert = New-SelfSignedCertificate @serverParams
    
    # Export server certificate
    $serverCertPath = Join-Path $CertDir "bthl-server.crt"
    Export-Certificate -Cert $serverCert -FilePath $serverCertPath | Out-Null
    
    # Export server certificate with private key (PFX)
    $serverPfxPath = Join-Path $CertDir "bthl-server.pfx"
    $serverPassword = ConvertTo-SecureString -String "bthl2024server" -Force -AsPlainText
    Export-PfxCertificate -Cert $serverCert -FilePath $serverPfxPath -Password $serverPassword | Out-Null
    
    # Generate client certificate
    $clientParams = @{
        Subject = "CN=bthl-client, O=Beyond The Horizon Labs, L=Renton, S=Washington, C=US"
        KeyLength = $KeySize
        KeyAlgorithm = "RSA"
        HashAlgorithm = "SHA256"
        KeyUsage = "DigitalSignature", "KeyEncipherment"
        TextExtension = @("2.5.29.37={text}1.3.6.1.5.5.7.3.2")  # Client Auth
        NotAfter = (Get-Date).AddDays($ValidityDays)
        CertStoreLocation = "Cert:\LocalMachine\My"
        Signer = $rootCA
        KeyExportPolicy = "Exportable"
    }
    
    Write-Host "Generating client certificate..." -ForegroundColor Yellow
    $clientCert = New-SelfSignedCertificate @clientParams
    
    # Export client certificate
    $clientCertPath = Join-Path $CertDir "bthl-client.crt"
    Export-Certificate -Cert $clientCert -FilePath $clientCertPath | Out-Null
    
    # Export client certificate with private key
    $clientPfxPath = Join-Path $CertDir "bthl-client.pfx"
    $clientPassword = ConvertTo-SecureString -String "bthl2024client" -Force -AsPlainText
    Export-PfxCertificate -Cert $clientCert -FilePath $clientPfxPath -Password $clientPassword | Out-Null
    
    # Install Root CA to Trusted Root store
    Write-Host "`nInstalling Root CA to Trusted Root store..." -ForegroundColor Yellow
    $store = New-Object System.Security.Cryptography.X509Certificates.X509Store "Root", "LocalMachine"
    $store.Open("ReadWrite")
    $store.Add($rootCA)
    $store.Close()
    
    return @{
        RootCA = $rootCA
        ServerCert = $serverCert
        ClientCert = $clientCert
    }
}

# Generate certificates
$certs = Generate-BTHLCertificates

# Convert PFX to PEM format for compatibility
Write-Host "`nConverting certificates to PEM format..." -ForegroundColor Yellow

# Create conversion script
$conversionScript = @'
# Convert PFX to PEM using OpenSSL (if available)
$opensslPath = Get-Command openssl -ErrorAction SilentlyContinue
if ($opensslPath) {
    Write-Host "Converting certificates using OpenSSL..." -ForegroundColor Yellow
    
    # Convert Root CA
    openssl pkcs12 -in bthl-ca.pfx -out bthl-ca.pem -nodes -password pass:bthl2024ca
    openssl x509 -in bthl-ca.pem -out bthl-ca.crt
    openssl rsa -in bthl-ca.pem -out bthl-ca.key
    
    # Convert Server certificate
    openssl pkcs12 -in bthl-server.pfx -out bthl-server.pem -nodes -password pass:bthl2024server
    openssl x509 -in bthl-server.pem -out bthl-server.crt
    openssl rsa -in bthl-server.pem -out bthl-server.key
    
    # Convert Client certificate
    openssl pkcs12 -in bthl-client.pfx -out bthl-client.pem -nodes -password pass:bthl2024client
    openssl x509 -in bthl-client.pem -out bthl-client.crt
    openssl rsa -in bthl-client.pem -out bthl-client.key
    
    Write-Host "Conversion complete!" -ForegroundColor Green
} else {
    Write-Host "OpenSSL not found. Install OpenSSL for PEM conversion." -ForegroundColor Yellow
    Write-Host "You can install OpenSSL via: choco install openssl" -ForegroundColor Yellow
}
'@

$conversionScript | Out-File -FilePath (Join-Path $CertDir "convert-to-pem.ps1") -Encoding UTF8

# Create verification script
$verifyScript = @'
Write-Host "Verifying certificates..." -ForegroundColor Yellow
Write-Host "========================" -ForegroundColor Yellow

$certs = Get-ChildItem -Path Cert:\LocalMachine\My | Where-Object { $_.Subject -like "*BTHL*" }

foreach ($cert in $certs) {
    Write-Host "`nCertificate: $($cert.Subject)" -ForegroundColor Cyan
    Write-Host "  Thumbprint: $($cert.Thumbprint)"
    Write-Host "  Valid From: $($cert.NotBefore)"
    Write-Host "  Valid To: $($cert.NotAfter)"
    Write-Host "  Issuer: $($cert.Issuer)"
    
    if ($cert.Subject -like "*Root CA*") {
        Write-Host "  Type: Root CA" -ForegroundColor Green
    } elseif ($cert.Subject -like "*server*") {
        Write-Host "  Type: Server Certificate" -ForegroundColor Green
        Write-Host "  DNS Names: $($cert.DnsNameList.Unicode -join ', ')"
    } elseif ($cert.Subject -like "*client*") {
        Write-Host "  Type: Client Certificate" -ForegroundColor Green
    }
}

# Check if certificates are in correct stores
$rootStore = Get-ChildItem -Path Cert:\LocalMachine\Root | Where-Object { $_.Subject -like "*BTHL Healthcare DaaS Root CA*" }
if ($rootStore) {
    Write-Host "`nRoot CA is installed in Trusted Root store" -ForegroundColor Green
} else {
    Write-Host "`nRoot CA is NOT in Trusted Root store" -ForegroundColor Red
}
'@

$verifyScript | Out-File -FilePath (Join-Path $CertDir "verify-certs.ps1") -Encoding UTF8

# Update db-config.yaml with certificate paths
Write-Host "`nUpdating db-config.yaml with certificate paths..." -ForegroundColor Yellow

$configPath = Join-Path (Split-Path $CertDir) "db-config.yaml"
if (Test-Path $configPath) {
    # Create Python script to update YAML
    $pythonScript = @"
import yaml
import os

config_file = r'$configPath'
cert_dir = r'$CertDir'

with open(config_file, 'r') as f:
    config = yaml.safe_load(f)

# Update SSL configuration
if 'ssl' not in config:
    config['ssl'] = {}

config['ssl'].update({
    'enabled': True,
    'ca_cert': os.path.join(cert_dir, 'bthl-ca.crt'),
    'server_cert': os.path.join(cert_dir, 'bthl-server.crt'),
    'server_key': os.path.join(cert_dir, 'bthl-server.key'),
    'server_pfx': os.path.join(cert_dir, 'bthl-server.pfx'),
    'client_cert': os.path.join(cert_dir, 'bthl-client.crt'),
    'client_key': os.path.join(cert_dir, 'bthl-client.key'),
    'client_pfx': os.path.join(cert_dir, 'bthl-client.pfx'),
    'pfx_password': 'bthl2024server',
    'verify_mode': 'optional',
    'protocols': ['TLSv1.2', 'TLSv1.3']
})

# Update database SSL configuration
if 'database' not in config:
    config['database'] = {}
if 'ssl' not in config['database']:
    config['database']['ssl'] = {}

config['database']['ssl'].update({
    'enabled': True,
    'sslmode': 'prefer',
    'sslcert': os.path.join(cert_dir, 'bthl-client.crt'),
    'sslkey': os.path.join(cert_dir, 'bthl-client.key'),
    'sslrootcert': os.path.join(cert_dir, 'bthl-ca.crt')
})

# Update web dashboard SSL
if 'web_dashboard' not in config:
    config['web_dashboard'] = {}

config['web_dashboard'].update({
    'ssl_enabled': True,
    'ssl_cert': os.path.join(cert_dir, 'bthl-server.crt'),
    'ssl_key': os.path.join(cert_dir, 'bthl-server.key'),
    'ssl_pfx': os.path.join(cert_dir, 'bthl-server.pfx'),
    'ssl_pfx_password': 'bthl2024server'
})

with open(config_file, 'w') as f:
    yaml.dump(config, f, default_flow_style=False, sort_keys=False)

print('Configuration updated successfully')
"@
    
    $pythonScript | Out-File -FilePath (Join-Path $CertDir "update-config.py") -Encoding UTF8
    
    # Try to run Python script
    $pythonExe = Get-Command python -ErrorAction SilentlyContinue
    if ($pythonExe) {
        python (Join-Path $CertDir "update-config.py")
    } else {
        Write-Host "Python not found. Please run update-config.py manually." -ForegroundColor Yellow
    }
}

# Create IIS binding script
$iisScript = @'
# Add HTTPS binding to IIS for BTHL Healthcare DaaS
Import-Module WebAdministration

$siteName = "BTHLHealthcareDaaS"
$port = 8267  # HTTPS port
$certThumbprint = (Get-ChildItem -Path Cert:\LocalMachine\My | Where-Object { $_.Subject -like "*bthl-healthcare-daas.local*" })[0].Thumbprint

# Create website if it doesn't exist
if (!(Get-Website -Name $siteName -ErrorAction SilentlyContinue)) {
    New-Website -Name $siteName -Port $port -PhysicalPath "C:\bthl-healthcare-daas" -Ssl
}

# Add HTTPS binding
New-WebBinding -Name $siteName -Protocol https -Port $port -IPAddress "*" -HostHeader "bthl-healthcare-daas.local"
New-WebBinding -Name $siteName -Protocol https -Port $port -IPAddress "*" -HostHeader "localhost"

# Assign certificate to binding
$binding = Get-WebBinding -Name $siteName -Protocol https
$binding.AddSslCertificate($certThumbprint, "My")

Write-Host "IIS HTTPS binding configured successfully" -ForegroundColor Green
'@

$iisScript | Out-File -FilePath (Join-Path $CertDir "configure-iis.ps1") -Encoding UTF8

# Display summary
Write-Host "`n================================================" -ForegroundColor Green
Write-Host "Certificate generation complete!" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Green
Write-Host ""
Write-Host "Certificate Information:" -ForegroundColor Yellow
Write-Host "  Root CA Thumbprint: $($certs.RootCA.Thumbprint)"
Write-Host "  Server Cert Thumbprint: $($certs.ServerCert.Thumbprint)"
Write-Host "  Client Cert Thumbprint: $($certs.ClientCert.Thumbprint)"
Write-Host ""
Write-Host "Certificate Files:" -ForegroundColor Yellow
Write-Host "  Location: $CertDir"
Write-Host "  PFX Password: bthl2024[ca|server|client]"
Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Cyan
Write-Host "1. Run convert-to-pem.ps1 if you need PEM format certificates"
Write-Host "2. Run verify-certs.ps1 to verify installation"
Write-Host "3. Restart the web dashboard to use SSL"
Write-Host "4. Access https://localhost:8266 or https://bthl-healthcare-daas.local:8266"
Write-Host ""
Write-Host "For IIS Integration:" -ForegroundColor Cyan
Write-Host "  Run: powershell -File $CertDir\configure-iis.ps1"
Write-Host ""
Write-Host "Note: The Root CA has been installed to your Trusted Root store." -ForegroundColor Green
Write-Host "      Browsers should trust the certificates automatically." -ForegroundColor Green
