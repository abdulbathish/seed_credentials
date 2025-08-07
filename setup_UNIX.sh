#!/bin/bash

# Text formatting
BOLD="\e[1m"
RED="\e[31m"
GREEN="\e[32m"
YELLOW="\e[33m"
BLUE="\e[34m"
RESET="\e[0m"

echo -e "${BOLD}=========================================
Credential Request Processor Setup
=========================================${RESET}"

# Check if Python 3.8+ is installed
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: Python 3 is not installed${RESET}"
    exit 1
fi

python_version=$(python3 -c 'import sys; version=sys.version_info; print(f"{version.major}.{version.minor}")')
major_version=$(echo "$python_version" | cut -d. -f1)
minor_version=$(echo "$python_version" | cut -d. -f2)
if [ "$major_version" -lt 3 ] || ([ "$major_version" -eq 3 ] && [ "$minor_version" -lt 8 ]); then
    echo -e "${RED}Error: This application requires Python 3.8 or higher"
    echo "Your current Python version is: $python_version"
    echo -e "Please install a compatible Python version${RESET}"
    exit 1
fi

# Check system memory
total_mem=$(free -g | awk '/^Mem:/{print $2}')
if [ "$total_mem" -lt 8 ]; then
    echo -e "${YELLOW}Warning: System has less than 8GB RAM (${total_mem}GB detected)"
    echo -e "Performance may be impacted${RESET}"
    sleep 5
fi

# Create directory structure
echo -e "\n${BLUE}Creating directory structure...${RESET}"
directories=(
    "logs"
    "output"
    "input"
    "scripts"
    "tools"
)

for dir in "${directories[@]}"; do
    if [ ! -d "$dir" ]; then
        mkdir -p "$dir"
        echo "Created: $dir"
    fi
done

# Remove existing virtual environment if present
if [ -d "venv" ]; then
    echo -e "\n${YELLOW}Removing existing virtual environment...${RESET}"
    rm -rf venv
fi

# Create and activate virtual environment
echo -e "\n${BLUE}Creating new virtual environment...${RESET}"
python3 -m venv venv
source venv/bin/activate

# Upgrade pip and install essential tools
echo -e "\n${BLUE}Upgrading pip and installing essential tools...${RESET}"
python -m pip install --upgrade pip
python -m pip install --upgrade setuptools wheel

# Install project dependencies
echo -e "\n${BLUE}Installing dependencies...${RESET}"
pip install -r requirements.txt

# Create empty source file if doesn't exist
if [ ! -f "input/source_list.txt" ]; then
    echo -e "\n${BLUE}Creating empty source_list.txt...${RESET}"
    touch "input/source_list.txt"
fi

mkdir -p tools
# Create salt input template if doesn't exist
if [ ! -f "tools/salts.json" ]; then
    echo -e "\n${BLUE}Creating salt input template...${RESET}"
    cat > "tools/salts.json" << EOF
{
  "uin_hash_salt": [
    {
      "id": "0",
      "salt": "salt_value_0"
    },
    {
      "id": "1",
      "salt": "salt_value_1"
    }
  ]
}
EOF
fi

# Write .env.example with minimal required keys
echo -e "\n${BLUE}Writing .env.example...${RESET}"
cat > ".env.example" << EOF
# Server Configuration
server_url=

# Regproc (Client Credentials)
regproc_client_id=
regproc_secret_key=
regproc_app_id=

# Application Settings
ssl_verify=true
# debug=false  # optional

# Credential Settings
auth_credential_type=auth
auth_partner_id=
auth_recepiant=
auth_user=
print_credential_type=print
print_partner_id=
EOF

# Create .env file if it doesn't exist
if [ ! -f ".env" ]; then
    echo -e "\n${BLUE}Creating .env from .env.example...${RESET}"
    cp .env.example .env
fi

echo -e "\n${BLUE}Creating run scripts...${RESET}"

cat > "scripts/run_salt_formatter.sh" << 'EOF'
#!/bin/bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"
if [ -d "venv" ]; then source venv/bin/activate; fi
python tools/salt_formater.py
EOF

cat > "scripts/run_auth_uin.sh" << 'EOF'
#!/bin/bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"
if [ -d "venv" ]; then source venv/bin/activate; fi
python main.py --types auth_uin --optimize
EOF

cat > "scripts/run_vid_type.sh" << 'EOF'
#!/bin/bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"
if [ -d "venv" ]; then source venv/bin/activate; fi
python main.py --types auth_vid --workers 25 --memory 8 --detailed-report
EOF

chmod +x scripts/*.sh

echo -e "\n${GREEN}=========================================
Setup completed successfully!
=========================================

Environment Details:${RESET}"
python -V
pip list

echo -e "\n${BLUE}Directory Structure Created:
- src/: Source code
- logs/: Application logs
- output/: Results and reports
- input/: Input files

Configuration Files:
- .env.example: Minimal environment variables template
- .env: Environment variables (requires configuration)
- tools/salts.json: Salt configuration template (requires update)

Run Scripts Created:
- scripts/run_salt_formatter.sh: Format salt configuration
- scripts/run_auth_uin.sh: Run auth_uin credential requests
- scripts/run_vid_type.sh: Run VID credential requests (with report)

Important Steps:
1. Configure the .env file with your server and credential settings
2. Update tools/salts.json with your salt configuration
3. Run scripts/run_salt_formatter.sh to generate salt module
4. Place your input RID list in input/source_list.txt
5. Run the appropriate script for your needs${RESET}"

# Check if salt directory exists
if [ ! -d "src" ]; then
    echo -e "\n${YELLOW}Warning: src directory not found. Salt formatter may not work properly.${RESET}"
fi

echo -e "\n${BOLD}=========================================\n${RESET}"