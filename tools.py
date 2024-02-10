import json
import datetime
import os
from paramiko import SSHClient, AutoAddPolicy, SSHException
import requests
from configparser import ConfigParser
import urllib.parse

from CustomException import ErrorInCommandOutput


def load_config():
    """
    Summary : Load config.ini file
    :return: dict => with all config

    """
    config = ConfigParser()
    config.read('config.ini')
    return dict(config['messages'])


def ssh_connection(ip, username, password):
    """
    Summary : Connect to ssh server
    :param ip: ip of the server
    :param username: username of the server
    :param password: password of the server
    :return: ssh connection

    """
    ssh = SSHClient()
    ssh.set_missing_host_key_policy(AutoAddPolicy())
    ssh.connect(ip, username=username, password=password)
    return ssh


def ssh_command(ssh, command):
    """
    Summary : Execute command on ssh server
    :param ssh: ssh connection
    :param command: command to execute
    :return: list => with all output of the command

    """
    _, ssh_stdout, ssh_stderr = ssh.exec_command(command)
    stdout = ssh_stdout.readlines()
    stderr = ssh_stderr.read().decode('utf-8')
    if stderr != "":
        raise ErrorInCommandOutput(stderr)
    return stdout


def write_cronjob_file(file):
    """
    Summary : Write cronjob file
    :param file: cronjob file
    return: None
    """
    with open(os.environ.get('NAME_FILE_CRONJOB'), "w") as f:  # type: ignore
        for line in file:
            f.write(line)


def send_message(message, channel="rpi-notifier"):
    """
    Summary : Send message to telegram
    :param message: message to send
    :return: True if message is sent, False if not
    """
    url = f"http://{os.environ.get('IP_HOST')}/send_telegram_message"
    params = {"message": message, "channel": channel}
    encoded_params = urllib.parse.urlencode(params)
    encoded_url = url + '?' + encoded_params
    response = requests.get(encoded_url)  # this sends the message
    return True if response.status_code == 200 else False


def get_folders():
    """
    Summary : Get folders to backup
    :return: list => with all folders to backup

    """
    with open("config.txt", "r") as f:
        d = f.readlines()
        lists_folder = []
        for i in d:
            lists_folder.append(i)
    return lists_folder


def convert_cron_notation(date_format):
    """
    Summary : Convert date and time in format
    "yyyy-mm-dd HH:mm" to "mm HH dd MM *" for cronjob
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
    Summary : Convert date and time in format "yyyy-mm-dd HH:mm" to "dd of
    MMMM yyyy at HH:mm" and "yyyy-mm-dd HH:mm"
    :param date_and_time: list of date and time
    :return: tuple => with date and time in format "dd of MMMM yyyy at HH:mm"
    and date and time in format "yyyy-mm-dd HH:mm"

    """
    date = date_and_time[0]
    time = date_and_time[1]

    full_date = date + " " + time
    date_format_input = datetime.datetime.strptime(full_date, "%Y-%m-%d %H:%M")
    date_format_output = datetime.datetime.strftime(
        date_format_input, "%d of %b %Y at %H:%M")
    return date_format_output, full_date


def create_curl_string(endpoint, message=""):
    """
    Summary : Create curl string
    :param endpoint: endpoint of the server
    :param message: message to send to the server
    :return: curl string

    """
    url = f"http://{os.environ.get('IP_HOST')}/{endpoint}"

    if message == "":
        return url
    params = {"message": message}
    encoded_params = urllib.parse.urlencode(params)
    encoded_url = url + '?' + encoded_params
    return encoded_url


def generate_cronjob(cron_notation, sleep_1, sleep_2):
    """
    Summary : Create cronjob
    :param cron_notation: cron notation
    :param sleep_1: time to sleep before send key
    :param sleep_2: time to sleep before execute script
    :return: cronjob

    """
    backup_start_in_one_minute = "backup_start_in_one_minute"
    backup_process_started = "backup_process_started"
    nas_failed_to_start = "nas_failed_to_start"
    nas_failed_to_start_stopping_process = "nas_failed_to_start_stopping_process"
    nas_failed_to_start_backup_aborted = "nas_failed_to_start_backup_aborted"

    """
    curl http://192.168.0.200/send_telegram_message?message=Process+started
    && curl -sSf http://192.168.0.200/test_startup
    && (echo "START NAS" > ~/cronlog; ping -c 3 192.168.0.52; sleep 10; curl -sSf http://192.168.0.200/test_startup || curl -sSf http://192.168.0.200/send_telegram_message?message=Start+failed+Process+aborted+started;exit 1)
    && sleep 10
    && curl -sSf http://192.168.0.200/send_key
    && curl -sSf http://192.168.0.200/send_telegram_message?message=Backup+will+start+in+1+minute
    && sleep 10
    && echo "START BACKUP" >> ~/cronlog
    """

    cronjob = ""
    cronjob += F"{cron_notation} "
    cronjob += F" curl -sSf {create_curl_string('send_telegram_message', load_config()[backup_process_started])} "
    cronjob += F"&& curl -sSf {create_curl_string('test_startup')} "
    # WARNING This line and line below are in same instruction with parenthesis
    cronjob += F"|| (curl -sSf {create_curl_string('start_nas')}; sleep {os.environ.get('TIME_AFTER_START_UP')}; curl -sSf {create_curl_string('test_startup')} "
    cronjob += F"|| (curl -sSf {create_curl_string('send_telegram_message', load_config()[nas_failed_to_start_backup_aborted])};exit 1)) "
    cronjob += F"&& sleep {sleep_1} "
    cronjob += f"&& curl -sSf {create_curl_string('send_key')} "
    cronjob += F"&& curl -sSf {create_curl_string('send_telegram_message', load_config()[backup_start_in_one_minute])} "
    cronjob += F"&& sleep {sleep_2} "
    # TODO REFACTOR LINE BELOW
    cronjob += F"&& ssh {os.environ.get('USERNAME_NAS')}@{os.environ.get('IP_NAS')} < ~/{os.environ.get('NAME_FOLDER')}/script.sh"
    cronjob += F"\n"
    return cronjob


def generate_script(folders, name_folder_backup):
    """
    Summary : Create script to execute on NAS
    :param folders: list of folders to backup
    :return: Text script to execute on NAS

    """
    script = ""
    # date = datetime.datetime.now().date()

    error_while_backing_up_folder = "error_while_backing_up_folder"
    start_backup_for_folder = "start_backup_for_folder"
    end_backup_for_folder = "end_backup_for_folder"
    unknown_error = "unknown_error"
    backup_completed = "backup_completed"

    script += f"mkdir -p \"/mnt/USB/USB1_c1/{name_folder_backup}\" && "
    for folder in folders:
        # script += f"curl -sSf {os.environ.get('IP_RASPBERRY')}/get_space?folder={folder} && "
        script += f"echo \"{load_config()[start_backup_for_folder]} {folder.strip()} at $(date +%H:%M)\" >> \"/mnt/USB/USB1_c1/{name_folder_backup}/backup_history.txt\" "
        script += f"&& curl -sSf {create_curl_string('send_telegram_message', f'{load_config()[start_backup_for_folder]} {folder.strip()}')} "
        script += f"&& cp -r \"/mnt/HD/HD_a2/{folder.strip()}\" \"/mnt/USB/USB1_c1/{name_folder_backup}\" "
        script += f"|| curl -sSf {create_curl_string('send_telegram_message', f'{load_config()[error_while_backing_up_folder]} {folder.strip()}')} "
        script += f"&& echo \"{load_config()[end_backup_for_folder]} {folder.strip()} at $(date +%H:%M)\" >> \"/mnt/USB/USB1_c1/{name_folder_backup}/backup_history.txt\" "
        script += f"&& curl -sSf {create_curl_string('send_telegram_message', f'{load_config()[end_backup_for_folder]} {folder.strip()}')} "
        script += f"|| curl -sSf {create_curl_string('send_telegram_message', f'{load_config()[error_while_backing_up_folder]} {folder.strip()}')} && "

    script += f"echo \"{load_config()[backup_completed]}\">> \"/mnt/USB/USB1_c1/{name_folder_backup}/backup_history.txt\" "
    script += f"&& curl -sSf {create_curl_string('send_telegram_message', f'{load_config()[backup_completed]}')} "
    script += f"|| echo \"{load_config()[unknown_error]}\">> \"/mnt/USB/USB1_c1/{name_folder_backup}/backup_history.txt\" & "

    return script


def get_free_space_on_disk():
    """
    Summary : Get free space on disk
    :return: free space on disk

    """
    try:
        ssh = ssh_connection(os.environ.get("IP_NAS"), os.environ.get(
            "USERNAME_NAS"), os.environ.get("PASSWORD_NAS"))
        stdout = ssh_command(ssh, "df /mnt/USB/USB1_c1")
        free_space = stdout[1].split(" ")[-5]
        return free_space
    except ErrorInCommandOutput as e:
        raise e
    except Exception as e:
        raise e


def get_disk_usage_for_folder_list(folder_list):
    """
    Summary : Get disk usage for folder list
    :param folder_list: list of folder to get disk usage
    :return: disk usage for folder list

    """
    try:
        ssh = ssh_connection(os.environ.get("IP_NAS"), os.environ.get(
            "USERNAME_NAS"), os.environ.get("PASSWORD_NAS"))
        disk_usage_dict = {}
        for folder in folder_list:
            stdout = ssh_command(ssh, f"du -s /mnt/HD/HD_a2/{folder.strip()}")
            disk_usage_dict[folder.strip()] = stdout[0].split("\t")[0]
    except ErrorInCommandOutput as e:
        raise e
    except SSHException as e:
        raise e
    except Exception as e:
        raise e

    size = 0
    for _, value in disk_usage_dict.items():
        size += int(value)

    return size


def get_disk_usage_for_folder(folder):
    """
    Summary : Get disk usage for folder
    :param folder: folder to get disk usage
    :return: disk usage for folder

    """
    try:
        ssh = ssh_connection(os.environ.get("IP_NAS"), os.environ.get(
            "USERNAME_NAS"), os.environ.get("PASSWORD_NAS"))

        stdout = ssh_command(ssh, f"du -s /mnt/HD/HD_a2/{folder.strip()}")
        size = stdout[0].split("\t")[0]
    except ErrorInCommandOutput as e:
        raise e
    except SSHException as e:
        raise e
    except Exception as e:
        raise e

    return int(size)


def create_temp_folder():
    """
    Summary : Create temp folder on raspberry pi
    :return: None

    """
    try:
        with SSHClient() as ssh:
            ssh.set_missing_host_key_policy(AutoAddPolicy())
            ssh.connect(os.environ.get("IP_RASPBERRY"),  # type: ignore
                        username=os.environ.get(
                "USERNAME_RASPBERRY"),
                        password=os.environ.get("PASSWORD_RASPBERRY"))
            ssh.exec_command(f"mkdir ~/{os.environ.get('NAME_FOLDER')}")
    except Exception:
        raise Exception("Can't connect to raspberry pi")


def get_channel(channel_name="rpi-notifier"):
    """
    Summary : Read json file
    :return: dict => with all data from json file
    """
    with open(f"{os.environ.get('PATH_TO_FOLDER')}/telegram_bot_manager.json", "r") as f:
        data = json.load(f)
    return data[channel_name]