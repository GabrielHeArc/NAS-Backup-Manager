#!/bin/bash

sudo systemctl restart nginx &&
sudo systemctl restart nginx.service &&
sudo systemctl restart NBM.service && \
echo "Deployed successfully!" || echo "Deploy failed!"
