#!/bin/bash
# Run this on the EC2 machine:   bash start_ui.sh
# It installs Docker if needed, builds the page and starts it. Run it again after a change.
set -e
cd "$(dirname "$0")"

if ! command -v docker > /dev/null; then
    if command -v dnf > /dev/null; then
        sudo dnf install -y docker                                # Amazon Linux
    else
        sudo apt-get update && sudo apt-get install -y docker.io  # Ubuntu
    fi
fi
sudo systemctl enable --now docker

sudo docker build -t hr-agent-ui .
sudo docker rm -f hr-agent-ui > /dev/null 2>&1 || true  # remove the old container, if there is one
sudo docker run -d --name hr-agent-ui --restart unless-stopped -p 8501:8501 hr-agent-ui

echo "Ready. Open http://<public IP of this machine>:8501"
