import datetime
import os
from flask import Response
from paramiko import SSHClient, AutoAddPolicy
import requests
from scp import SCPClient
from configparser import ConfigParser
import urllib.parse

from CustomException import ErrorInCommandOutput


def load_config():
    config = ConfigParser()
    config.read('config.ini')
    return dict(config['messages'])

def format_telegram_message(message):
    """
    Summary : Format message to send to telegram
    :param message: message to send
    :return: message formatted

    """
    message = message.replace(" ", "%20")
    message = message.replace("\n", "%0A")
    return message


def ssh_connection(ip, username, password):
    ssh = SSHClient()
    ssh.set_missing_host_key_policy(AutoAddPolicy()) # TODO change to RejectPolicy, but need to create endpoint to send key to NAS before
    ssh.connect(ip, username=username, password=password)

    return ssh


def ssh_command(ssh, command):
    _, ssh_stdout, ssh_stderr = ssh.exec_command(command)
    stdout = ssh_stdout.readlines()
    stderr = ssh_stderr.read().decode('utf-8')
    if stderr != "":
        raise ErrorInCommandOutput(stderr)
    return stdout

def send_message(message):
    """
    Summary : Send message to telegram
    :param message: message to send

    """
    url = f"http://{os.environ.get('TEMPORARY_HOST_FOR_TESTING')}/send_telegram_message"
    params = {"message": message}
    encoded_params = urllib.parse.urlencode(params)
    encoded_url = url + '?' + encoded_params
    response = requests.get(encoded_url)  # this sends the message

    # ternary operator in return if true return 1 else return 0
    return True if response.status_code == 200 else False

def get_folders():
    with open("config.txt", "r") as f:
        d = f.readlines()
        lists_folder = []
        for i in d:
            lists_folder.append(i)
    return lists_folder


def convert_cron_notation(date_format):
    """
    Summary : Convert date and time in format "yyyy-mm-dd HH:mm" to "mm HH dd MM *" for cronjob
    :param date_format: date and time in format "yyyy-mm-dd HH:mm"
    :return: date and time in format "mm HH dd MM *"

    """
    date = date_format.split(" ")[0]
    time = date_format.split(" ")[1]

    month = date.split("-")[1]
    day = date.split("-")[2]
    hour = time.split(":")[0]
    minute = time.split(":")[1]

    return f"{minute} {hour} {day} {month} *"


def parse_date_and_time(date_and_time):
    """
    Summary : Convert date and time in format "yyyy-mm-dd HH:mm" to "dd of MMMM yyyy at HH:mm" and "yyyy-mm-dd HH:mm"
    :param date_and_time: list of date and time
    :return: tuple => with date and time in format "dd of MMMM yyyy at HH:mm" and date and time in format "yyyy-mm-dd HH:mm"

    """
    date = date_and_time[0]
    time = date_and_time[1]

    full_date = date + " " + time
    date_format_input = datetime.datetime.strptime(full_date, "%Y-%m-%d %H:%M")
    date_format_output = datetime.datetime.strftime(
        date_format_input, "%d of %b %Y at %H:%M")
    return date_format_output, full_date

def create_curl_string(message):
    url = f"http://{os.environ.get('TEMPORARY_HOST_FOR_TESTING')}/send_telegram_message"
    params = {"message": message}
    encoded_params = urllib.parse.urlencode(params)
    encoded_url = url + '?' + encoded_params
    return encoded_url


def generate_cronjob(cron_notation, message_1, message_2, sleep_1, sleep_2):
    cronjob = ""
    cronjob += F"{cron_notation} wakeonlan {os.environ.get('MAC_ADDRESS')} "
    cronjob += F"&& curl -sSf {create_curl_string(message_1)} "
    cronjob += F"&& sleep {sleep_1} "
    cronjob += F"&& curl -sSf {create_curl_string(message_2)} "
    cronjob += F"&& sleep {sleep_2}"
    cronjob += F"\n"
    return cronjob
    # stdout[-1] = F"{cron_notation} wakeonlan {os.environ.get('MAC_ADDRESS')} && curl -sSf 192.168.0.235:5000/send_telegram_message?message=\"Test de message\" && sleep 300 && curl -sSf {os.environ.get('IP_RASPBERRY')}/send_telegram_script && sshpass -p {os.environ.get('PASSWORD_NAS')} ssh {os.environ.get('USERNAME_NAS')}@{os.environ.get('IP_NAS')} < ~/{os.environ.get('NAME_FOLDER')}/script.sh \n"


def generate_script(folders):
    # TODO REFACTOR THIS FUNCTION
    """
    Summary : Create script to execute on NAS
    :param folders: list of folders to backup
    :return: Text script to execute on NAS

    """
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
        ssh.connect(os.environ.get("IP_NAS"), username=os.environ.get(
            "USERNAME_NAS"), password=os.environ.get("PASSWORD_NAS"))

        with SCPClient(ssh.get_transport()) as scp:
            scp.put(os.environ.get("TELEGRAM_SCRIPT"),
                    f"~/{os.environ.get('TELEGRAM_SCRIPT')}")

        ssh.exec_command(f"chmod a+x {os.environ.get('TELEGRAM_SCRIPT')}")

    except Exception as e:
        raise e


def get_free_space_on_disk():
    try:
        ssh = SSHClient()
        ssh.set_missing_host_key_policy(AutoAddPolicy())
        ssh.connect(os.environ.get("IP_NAS"), username=os.environ.get(
            "USERNAME_NAS"), password=os.environ.get("PASSWORD_NAS"))
        stdin, stdout, stderr = ssh.exec_command("df /mnt/USB/USB1_c1")
        free_space = stdout.readlines()[1].split(" ")[-5]
        return free_space
    except Exception as e:
        raise e


def get_disk_usage_for_folder_list(folder_list):
    try:
        ssh = SSHClient()
        ssh.set_missing_host_key_policy(AutoAddPolicy())
        ssh.connect(os.environ.get("IP_NAS"), username=os.environ.get(
            "USERNAME_NAS"), password=os.environ.get("PASSWORD_NAS"))

        disk_usage_dict = {}
        for folder in folder_list:
            stdin, stdout, stderr = ssh.exec_command(
                f"du -s /mnt/HD/HD_a2/{folder.strip()}")
            disk_usage = stdout.readline()
            disk_usage_dict[folder.strip()] = disk_usage.split("\t")[0]
    except Exception as e:
        raise e

    size = 0
    for _, value in disk_usage_dict.items():
        size += int(value)

    return size


def create_temp_folder():
    try:
        with SSHClient() as ssh:
            ssh.set_missing_host_key_policy(AutoAddPolicy())
            ssh.connect(os.environ.get("IP_RASPBERRY"), username=os.environ.get(
                "USERNAME_RASPBERRY"), password=os.environ.get("PASSWORD_RASPBERRY"))
            ssh.exec_command(f"mkdir ~/{os.environ.get('NAME_FOLDER')}")
    except:
        raise Exception("Can't connect to raspberry pi")
