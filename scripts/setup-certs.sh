#!/bin/bash
# ================================================================================
# BTHL Healthcare DaaS - Self-Signed Certificate Generation for Linux
# File: scripts/setup-certs.sh
# Path: /var/www/bthlcorp.com/bthl-healthcare-daas/scripts/setup-certs.sh
#
# Description: Generates self-signed certificates for development environment
# Supports: 127.0.0.1, localhost, 0.0.0.0, and custom hostnames
#
# Usage:
#   bash /var/www/bthlcorp.com/bthl-healthcare-daas/scripts/setup-certs.sh
# ================================================================================

set -e

# Color codes
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# Default paths
CERT_DIR="${CERT_DIR:-/var/www/bthlcorp.com/bthl-healthcare-daas/certs}"
CERT_VALIDITY_DAYS=3650  # 10 years
CERT_BITS=4096

echo -e "${GREEN}================================================${NC}"
echo -e "${GREEN}BTHL Healthcare DaaS - Certificate Setup${NC}"
echo -e "${GREEN}================================================${NC}"

# Create certificate directory
mkdir -p "$CERT_DIR"
cd "$CERT_DIR"

# Generate OpenSSL configuration
cat > openssl.cnf << 'EOF'
[req]
default_bits = 4096
distinguished_name = req_distinguished_name
req_extensions = v3_req
prompt = no

[req_distinguished_name]
C = US
ST = Washington
L = Renton
O = Beyond The Horizon Labs
OU = Healthcare DaaS Development
CN = bthl-healthcare-daas.local

[v3_req]
keyUsage = nonRepudiation, digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth, clientAuth
subjectAltName = @alt_names

[alt_names]
DNS.1 = localhost
DNS.2 = bthl-healthcare-daas.local
DNS.3 = *.bthl-healthcare-daas.local
DNS.4 = dev.bthl-healthcare-daas.local
DNS.5 = api.bthl-healthcare-daas.local
DNS.6 = db.bthl-healthcare-daas.local
IP.1 = 127.0.0.1
IP.2 = ::1
IP.3 = 0.0.0.0
EOF

echo -e "${YELLOW}Generating Root CA...${NC}"

# Generate Root CA private key
openssl genrsa -out bthl-ca.key $CERT_BITS

# Generate Root CA certificate
openssl req -x509 -new -nodes \
    -key bthl-ca.key \
    -sha256 \
    -days $CERT_VALIDITY_DAYS \
    -out bthl-ca.crt \
    -subj "/C=US/ST=Washington/L=Renton/O=BTHL Root CA/CN=BTHL Healthcare DaaS Root CA"

echo -e "${YELLOW}Generating server certificates...${NC}"

# Generate server private key
openssl genrsa -out bthl-server.key $CERT_BITS

# Generate certificate signing request
openssl req -new \
    -key bthl-server.key \
    -out bthl-server.csr \
    -config openssl.cnf

# Generate server certificate signed by Root CA
openssl x509 -req \
    -in bthl-server.csr \
    -CA bthl-ca.crt \
    -CAkey bthl-ca.key \
    -CAcreateserial \
    -out bthl-server.crt \
    -days $CERT_VALIDITY_DAYS \
    -sha256 \
    -extensions v3_req \
    -extfile openssl.cnf

echo -e "${YELLOW}Generating client certificates...${NC}"

# Generate client private key
openssl genrsa -out bthl-client.key $CERT_BITS

# Generate client certificate
openssl req -new \
    -key bthl-client.key \
    -out bthl-client.csr \
    -subj "/C=US/ST=Washington/L=Renton/O=BTHL/CN=bthl-client"

openssl x509 -req \
    -in bthl-client.csr \
    -CA bthl-ca.crt \
    -CAkey bthl-ca.key \
    -CAcreateserial \
    -out bthl-client.crt \
    -days $CERT_VALIDITY_DAYS \
    -sha256

# Generate PostgreSQL certificates
echo -e "${YELLOW}Generating PostgreSQL certificates...${NC}"

openssl genrsa -out postgresql-server.key $CERT_BITS
chmod 600 postgresql-server.key

openssl req -new \
    -key postgresql-server.key \
    -out postgresql-server.csr \
    -subj "/C=US/ST=Washington/L=Renton/O=BTHL/CN=postgresql.bthl-healthcare-daas.local"

openssl x509 -req \
    -in postgresql-server.csr \
    -CA bthl-ca.crt \
    -CAkey bthl-ca.key \
    -CAcreateserial \
    -out postgresql-server.crt \
    -days $CERT_VALIDITY_DAYS \
    -sha256

# Create combined certificate chain
cat bthl-server.crt bthl-ca.crt > bthl-chain.crt

# Generate Diffie-Hellman parameters for enhanced security
echo -e "${YELLOW}Generating DH parameters (this may take a while)...${NC}"
openssl dhparam -out dhparam.pem 2048

# Create certificate verification script
cat > verify-certs.sh << 'VERIFY_EOF'
#!/bin/bash
echo "Verifying certificates..."
echo "========================"

# Verify CA certificate
echo -n "CA Certificate: "
openssl x509 -in bthl-ca.crt -text -noout > /dev/null 2>&1 && echo "OK" || echo "FAILED"

# Verify server certificate
echo -n "Server Certificate: "
openssl verify -CAfile bthl-ca.crt bthl-server.crt > /dev/null 2>&1 && echo "OK" || echo "FAILED"

# Check certificate dates
echo -e "\nCertificate Validity:"
echo "CA cert expires: $(openssl x509 -in bthl-ca.crt -noout -enddate | cut -d= -f2)"
echo "Server cert expires: $(openssl x509 -in bthl-server.crt -noout -enddate | cut -d= -f2)"

# Display certificate details
echo -e "\nServer Certificate SANs:"
openssl x509 -in bthl-server.crt -text -noout | grep -A 1 "Subject Alternative Name"
VERIFY_EOF

chmod +x verify-certs.sh

# Set proper permissions
chmod 644 *.crt
chmod 600 *.key
chmod 644 dhparam.pem

# Create certificate installation script for browsers
cat > install-ca-cert.sh << 'INSTALL_EOF'
#!/bin/bash
# Install CA certificate to system trust store

CA_CERT="bthl-ca.crt"

if [ -f /etc/debian_version ]; then
    # Debian/Ubuntu
    sudo cp $CA_CERT /usr/local/share/ca-certificates/bthl-ca.crt
    sudo update-ca-certificates
elif [ -f /etc/redhat-release ]; then
    # RHEL/CentOS/Fedora
    sudo cp $CA_CERT /etc/pki/ca-trust/source/anchors/
    sudo update-ca-trust
elif [ -f /etc/arch-release ]; then
    # Arch Linux
    sudo cp $CA_CERT /etc/ca-certificates/trust-source/anchors/
    sudo trust extract-compat
else
    echo "Unsupported distribution. Please manually install the CA certificate."
fi

echo "CA certificate installed. You may need to restart your browser."
INSTALL_EOF

chmod +x install-ca-cert.sh

# Update db-config.yaml with certificate paths
CONFIG_FILE="../db-config.yaml"
if [ -f "$CONFIG_FILE" ]; then
    echo -e "${YELLOW}Updating db-config.yaml with certificate paths...${NC}"
    
    # Backup original config
    cp "$CONFIG_FILE" "${CONFIG_FILE}.bak"
    
    # Add certificate configuration using Python for proper YAML handling
    python3 << PYTHON_EOF
import yaml
import os

config_file = "$CONFIG_FILE"
cert_dir = "$CERT_DIR"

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
    'client_cert': os.path.join(cert_dir, 'bthl-client.crt'),
    'client_key': os.path.join(cert_dir, 'bthl-client.key'),
    'dhparam': os.path.join(cert_dir, 'dhparam.pem'),
    'verify_mode': 'optional',  # For development
    'protocols': ['TLSv1.2', 'TLSv1.3']
})

# Update database SSL configuration
if 'database' not in config:
    config['database'] = {}
if 'ssl' not in config['database']:
    config['database']['ssl'] = {}

config['database']['ssl'].update({
    'enabled': True,
    'sslmode': 'prefer',  # prefer, require, verify-ca, verify-full
    'sslcert': os.path.join(cert_dir, 'postgresql-server.crt'),
    'sslkey': os.path.join(cert_dir, 'postgresql-server.key'),
    'sslrootcert': os.path.join(cert_dir, 'bthl-ca.crt')
})

# Update web dashboard SSL
if 'web_dashboard' not in config:
    config['web_dashboard'] = {}

config['web_dashboard'].update({
    'ssl_enabled': True,
    'ssl_cert': os.path.join(cert_dir, 'bthl-server.crt'),
    'ssl_key': os.path.join(cert_dir, 'bthl-server.key'),
    'ssl_chain': os.path.join(cert_dir, 'bthl-chain.crt')
})

with open(config_file, 'w') as f:
    yaml.dump(config, f, default_flow_style=False, sort_keys=False)

print("Configuration updated successfully")
PYTHON_EOF
fi

# Generate nginx configuration for reverse proxy
cat > nginx-ssl.conf << 'NGINX_EOF'
# BTHL Healthcare DaaS - Nginx SSL Configuration
server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name bthl-healthcare-daas.local localhost;

    ssl_certificate /var/www/bthlcorp.com/bthl-healthcare-daas/certs/bthl-server.crt;
    ssl_certificate_key /var/www/bthlcorp.com/bthl-healthcare-daas/certs/bthl-server.key;
    ssl_dhparam /var/www/bthlcorp.com/bthl-healthcare-daas/certs/dhparam.pem;

    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;

    location / {
        proxy_pass http://127.0.0.1:8266;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

server {
    listen 80;
    listen [::]:80;
    server_name bthl-healthcare-daas.local localhost;
    return 301 https://$server_name$request_uri;
}
NGINX_EOF

echo -e "${GREEN}================================================${NC}"
echo -e "${GREEN}Certificate generation complete!${NC}"
echo -e "${GREEN}================================================${NC}"
echo
echo -e "${YELLOW}Certificate locations:${NC}"
echo "  CA Certificate: $CERT_DIR/bthl-ca.crt"
echo "  Server Certificate: $CERT_DIR/bthl-server.crt"
echo "  Server Key: $CERT_DIR/bthl-server.key"
echo
echo -e "${YELLOW}To verify certificates:${NC}"
echo "  cd $CERT_DIR && ./verify-certs.sh"
echo
echo -e "${YELLOW}To install CA certificate (for browser trust):${NC}"
echo "  cd $CERT_DIR && sudo ./install-ca-cert.sh"
echo
echo -e "${YELLOW}To use with nginx:${NC}"
echo "  sudo cp $CERT_DIR/nginx-ssl.conf /etc/nginx/sites-available/bthl-healthcare-daas"
echo "  sudo ln -s /etc/nginx/sites-available/bthl-healthcare-daas /etc/nginx/sites-enabled/"
echo "  sudo nginx -t && sudo systemctl reload nginx"
echo
echo -e "${GREEN}Next steps:${NC}"
echo "1. Restart the web dashboard to use SSL"
echo "2. Access https://localhost:8266 or https://bthl-healthcare-daas.local:8266"
echo "3. Import bthl-ca.crt into your browser's trusted CAs if needed"
