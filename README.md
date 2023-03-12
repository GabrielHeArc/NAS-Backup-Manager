# Backup-NAS

## Description

This is a web app that allows you to backup your files to a remote server. It is designed to be used with a Raspberry Pi, but it should work on any Linux machine.

## Installation

### Requirements

- Python 3.10
- pip
- virtualenv

### Setup

1. Clone the repository
2. Create a virtual environment
3. Install the requirements
4. Copy `.env.example` in `.env` file in the root directory
5. Edit the `.env` file with your settings
6. Deploy the app

## API

### Endpoints

| Function | URL | Result | Details |
|----------|-----|--------| ------- |
| `main_page()`| **/** */ | index page | Display page with box to add folder to list, list of folder with checkbox to choose folder for backup, buttons to remove folder, date picker for choose date and time and a submit button |
| `add_folder()` | **/add** | add a folder to the backup list | - |
| `remove_folder()` | **/remove** | remove a folder from the backup list | - |
| `generate()` | **/generate** | generate the backup script | - Create a folder in Raspberry to host temporary files, parse date and time for cron notation and full notation, send script telegram to NAS, get free space on backup disk, get usage of disk for folder to backup |
| `run_script()` | **/send_script** | send the backup script to the NAS and run it | Send backup script to the NAS and run it, send a Telegram notification |
| `send_cron_job()` | **/send_cron_job** | send the cron job to the NAS | Create text for cron file, Send cron job to the NAS cron file : convert the temp file generated, etc. |
| `status()` | **/status** | get the status of the backup | - |
| `start_nas` | **/start_nas** | start the NAS | - |
| `send_telegram_script()` | **/send_telegram_script** | send the telegram script to the NAS | - |
| `send_telegram_message()` | **/send_telegram_message** | send a telegram message to the user | Take the message as parameter |