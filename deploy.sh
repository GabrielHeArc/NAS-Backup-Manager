#!/bin/bash

git checkout .
git checkout main
git pull
. ./venv/bin/activate
pip install -r requirements.txt
sudo systemctl restart nginx
sudo systemctl restart nginx.service
sudo systemctl restart NAS-Backup-Manager.service