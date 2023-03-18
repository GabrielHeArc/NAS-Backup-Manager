#!/bin/bash

git checkout . &&
git checkout main &&
git pull &&
source .venv/bin/activate &&
pip install --upgrade pip &&
pip install -r requirements.txt &&
sudo systemctl restart nginx &&
sudo systemctl restart nginx.service &&
sudo systemctl restart NAS-Backup-Manager.service && \
echo "Deployed successfully!" || echo "Deploy failed!"