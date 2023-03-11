import datetime
import os
from urllib import request
from paramiko import SSHClient, AutoAddPolicy
from scp import SCPClient

def get_folders():
    with open("config.txt", "r") as f:
        d = f.readlines()
        lists_folder = []
        for i in d:
            lists_folder.append(i)
    return lists_folder

def convert_cron_notation(date_format):
    date = date_format.split(" ")[0]
    time = date_format.split(" ")[1]

    month = date.split("-")[1]
    day = date.split("-")[2]
    hour = time.split(":")[0]
    minute = time.split(":")[1]

    return f"{minute} {hour} {day} {month} *"

def parse_date_and_time(date_and_time):
    date = date_and_time[0]
    time = date_and_time[1]

    full_date = date + " " + time
    date_format_input = datetime.datetime.strptime(full_date, "%Y-%m-%d %H:%M")
    date_format_output = datetime.datetime.strftime(date_format_input, "%d of %b %Y at %H:%M")
    return date_format_output, full_date

def script(folders):
    script = ""
    date = datetime.datetime.now().date()

    script += f"mkdir -p /mnt/USB/USB1_c1/{date} && "
    for folder in folders:
        script += f"echo \"START {folder.strip()} at $(date +%H:%M)\">> \"/mnt/USB/USB1_c1/{date}/backup_history.txt\" && "
        script += f"./{os.environ.get('TELEGRAM_SCRIPT')} {os.environ.get('TOKEN_BOT_TELEGRAM')} {os.environ.get('CHAT_ID_TELEGRAM')} 'START backup for folder {folder.strip()}' && "
        script += f"cp -r \"/mnt/HD/HD_a2/{folder.strip()}\" \"/mnt/USB/USB1_c1/{date}\" && "
        script += f"echo \"END {folder.strip()} at $(date +%H:%M)\">> \"/mnt/USB/USB1_c1/{date}/backup_history.txt\" && "
        script += f"./{os.environ.get('TELEGRAM_SCRIPT')} {os.environ.get('TOKEN_BOT_TELEGRAM')} {os.environ.get('CHAT_ID_TELEGRAM')} 'END backup for folder {folder.strip()}' && "


    script += f"echo \"BACKUP COMPLETED\">> \"/mnt/USB/USB1_c1/{date}/backup_history.txt\" && "
    script += f"./{os.environ.get('TELEGRAM_SCRIPT')} {os.environ.get('TOKEN_BOT_TELEGRAM')} {os.environ.get('CHAT_ID_TELEGRAM')} 'BACKUP COMPLETED' || "
    script += f"echo \"Error\">> \"/mnt/USB/USB1_c1/{date}/backup_history.txt\" & "

    return script


def send_script_for_telegram_notification():
    try:
        ssh = SSHClient()
        ssh.set_missing_host_key_policy(AutoAddPolicy())
        ssh.connect(os.environ.get("IP_NAS"), username=os.environ.get("USERNAME_NAS"), password=os.environ.get("PASSWORD_NAS"))

        with SCPClient(ssh.get_transport()) as scp:
            scp.put(os.environ.get("TELEGRAM_SCRIPT"), f"~/{os.environ.get('TELEGRAM_SCRIPT')}")

        ssh.exec_command(f"chmod a+x {os.environ.get('TELEGRAM_SCRIPT')}")

    except Exception as e:
        raise e

def get_free_space_on_disk():
    try:
        ssh = SSHClient()
        ssh.set_missing_host_key_policy(AutoAddPolicy())
        ssh.connect(os.environ.get("IP_NAS"), username=os.environ.get("USERNAME_NAS"), password=os.environ.get("PASSWORD_NAS"))
        stdin, stdout, stderr = ssh.exec_command("df /mnt/USB/USB1_c1")
        free_space = stdout.readlines()[1].split(" ")[-5]
        return free_space
    except Exception as e:
        raise e

def get_disk_usage_for_folder_list(folder_list):
    try:
        ssh = SSHClient()
        ssh.set_missing_host_key_policy(AutoAddPolicy())
        ssh.connect(os.environ.get("IP_NAS"), username=os.environ.get("USERNAME_NAS"), password=os.environ.get("PASSWORD_NAS"))

        disk_usage_dict = {}
        for folder in folder_list:
            stdin, stdout, stderr = ssh.exec_command(f"du -s /mnt/HD/HD_a2/{folder.strip()}")
            disk_usage = stdout.readline()
            disk_usage_dict[folder.strip()] = disk_usage.split("\t")[0]
    except Exception as e:
        raise e

    size = 0
    for _, value in disk_usage_dict.items():
        size += int(value)

    return size