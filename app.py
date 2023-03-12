import datetime
from flask import Flask, Response, render_template, redirect, url_for, request
from paramiko import SSHClient, AutoAddPolicy, SSHException
from scp import SCPClient
from CustomException import ErrorInCommandOutput
import app
import os
from dotenv import load_dotenv, find_dotenv
import requests


from tools import get_folders, convert_cron_notation, parse_date_and_time, generate_script, get_free_space_on_disk, get_disk_usage_for_folder_list, create_temp_folder, load_config, send_message, generate_cronjob, ssh_connection, ssh_command

app = Flask(__name__)
load_dotenv(find_dotenv())
messages = load_config()


@app.route("/")
def main_page():
    """
    Summary : Main page with list of folders. User can add folder or remove folder from list of folders selected for backup. User can also choose a date and time for backup for cronjob.
    Method : GET
    Parameters : None
    route : /

    """
    return render_template('index.html', folders=get_folders(), app_title=os.environ.get("APP_TITLE"))


@app.route("/add", methods=['GET'])
def add_folder():
    """
    Summary : Add folder to list of folders selected for backup
    Method : GET
    Paramets : new_folder
    route : /add?new_folder=folder_name

    """
    new_folder = request.args.get('new_folder')
    with open("config.txt", "r+") as file:
        list_folders = file.readlines()
        new_folder = f"{new_folder} \n"
        if new_folder not in list_folders:
            file.write(new_folder)
        else:
            # TODO : error page
            return Response("Duplicate : Folder already in list", status=409)
    return redirect(url_for('main_page'), code=302)


@app.route("/remove", methods=['GET'])
def remove():
    """
    Summary : Remove folder from list of folders selected for backup
    Method : GET
    Paramets : to_remove
    route : /remove?to_remove=folder_name

    """
    to_remove = request.args.get('to_remove')
    status_code = 404

    # read file and store item in list
    with open("config.txt", "r") as f:
        list_folders = f.readlines()
        # convert bytes to string and put in list
        list_folders = [str(folder) for folder in list_folders]

    # write file and remove item in parameter from list if it exists
    with open("config.txt", "w") as f:
        for folder in list_folders:
            if folder.strip() != to_remove.strip():
                f.write(folder)
            else:
                status_code = 302

    if status_code != 302:
        return Response("Not found", status=404)

    return redirect(url_for('main_page'), code=302)


@app.route("/generate", methods=['POST'])  # TODO REFACTOR
def generate():
    """
    Summary : Generate script for backup and send it to NAS for execution
    Method : POST
    Data : list of folders selected for backup, date and time for cronjob
    route : /generate
    """
    folders = request.form.getlist('folder')
    create_temp_folder()  # create temp folder for backup on Raspberry

    cron_data, date_string = parse_date_and_time(
        request.form.getlist('date_and_time'))
    cron_notation = convert_cron_notation(date_string)

    script = generate_script(folders)
    with open('script.sh', "w") as f:
        f.write(script)

    free_space = get_free_space_on_disk()  # TODO REFACTOR
    disk_usage = get_disk_usage_for_folder_list(folders)  # TODO REFACTOR
    free_space = int(free_space)  # TODO REFACTOR
    disk_usage = int(disk_usage)  # TODO REFACTOR
    try:
        if free_space >= disk_usage:
            pass
        else:
            raise Exception("Not enough space on disk")
    except:
        return render_template('memory_error.html')

    return render_template('gen_script.html',  app_title=os.environ.get("APP_TITLE"), script=script, cron_data=cron_data, cron_notation=cron_notation)


@app.route("/send_script", methods=['POST']) # TODO REFACTOR AND TO REMOVE
def run_script():
    """
    Summary : Send script to NAS for direct execution
    Method : POST
    Data : script
    route : /send_script

    """
    try:
        ssh = ssh_connection(os.environ.get("IP_NAS"), os.environ.get(
            "USERNAME_NAS"), os.environ.get("PASSWORD_NAS"))
        if not send_message(messages['script_sent_to_nas']):
            return Response("Can't send message to Telegram", status=500)

        with open("script.sh", "r") as f:
            script = f.read()
        ssh_command(ssh, script)

    except ErrorInCommandOutput as e:
        return Response(f"Error in the command : {e}", status=500)
        ssh.close()
    except:
        raise SSHException("Can't connect to NAS")

    return redirect(url_for('main_page'), code=302)


# TO REFACTOR _____________________________________________________________________________________________________________________________


@app.route("/send_cron_job", methods=['POST'])
def send_cron_job():
    cron_notation = request.form.get('cron_notation')
    try:
        ssh = ssh_connection(os.environ.get("IP_RASPBERRY"), username=os.environ.get(
            "USERNAME_RASPBERRY"), password=os.environ.get("PASSWORD_RASPBERRY"))
        stdout = ssh_command(ssh, "crontab -l")
        stdout[-1] = generate_cronjob(cron_notation, messages['start_up_command_sent'],
                                      messages['backup_start_in_one_minute'], 2, 2)
    except ErrorInCommandOutput as e:
        return Response(f"Error in the command : {e}", status=500)
    except:
        return Response("Something went wrong while connecting to Raspberry and sending cronjob", status=500)

    write_cronjob_file(stdout)

    with SCPClient(ssh.get_transport()) as scp:
        scp.put(os.environ.get("NAME_FILE_CRONJOB"),
                f"~/{os.environ.get('NAME_FOLDER')}/{os.environ.get('NAME_FILE_CRONJOB')}")
        scp.put("script.sh", f"~/{os.environ.get('NAME_FOLDER')}")

    try:
        ssh_command(
            ssh, f"chmod a+x ~/{os.environ.get('NAME_FOLDER')}/script.sh")
        ssh_command(ssh,
                    f"dos2unix -n -xxxq ~/{os.environ.get('NAME_FOLDER')}/{os.environ.get('NAME_FILE_CRONJOB')} ~/{os.environ.get('NAME_FOLDER')}/{os.environ.get('NAME_FILE_CRONJOB')}_converted || echo \"Error while converting file with dos2unix\" >&2")
        ssh_command(ssh,
                    f"crontab < ~/{os.environ.get('NAME_FOLDER')}/{os.environ.get('NAME_FILE_CRONJOB')}_converted")
    except ErrorInCommandOutput as e:
        return Response(f"Error in the command while sending cronjob : {e}", status=500)
    ssh.close()

    send_message(messages['cronjob_sent_to_raspberry'])
    return redirect(url_for('status'))


def write_cronjob_file(file):
    with open(os.environ.get('NAME_FILE_CRONJOB'), "w") as f:
        for line in file:
            f.write(line)


@app.route("/status", methods=['GET'])
def status():
    try:
        ssh = SSHClient()
        ssh.set_missing_host_key_policy(AutoAddPolicy())
        ssh.connect(os.environ.get("IP_NAS"), username=os.environ.get(
            "USERNAME_NAS"), password=os.environ.get("PASSWORD_NAS"))
    except:
        raise Exception("Can't connect to NAS")

    today_date = datetime.datetime.now().strftime("%Y-%m-%d")
    ssh_stdin, ssh_stdout, ssh_stderr = ssh.exec_command(
        f"cat /mnt/USB/USB1_c1/{today_date}/backup_history.txt")
    stdout = ssh_stdout.readlines()
    ssh.close()

    with open("script.sh", "r") as f:
        script = f.read()

    # status_list content are folder names in the current script and they will be checked for displaying status
    status_list = {}
    with open("config.txt", "r+") as f:
        for line in f:
            if line[:-1] in script:
                status_list[line.strip()] = list()

    with open(os.environ.get('NAME_FILE_STATUS'), "w") as f:
        for line in stdout:
            f.write(line)

    status_complete = "BACKUP IN PROGRESS"
    # Read file add check if word "START" or "END" is in line
    with open(os.environ.get('NAME_FILE_STATUS'), "r") as f:
        for line in f:
            if "START" in line:
                status_list[line.split(" ")[1]].insert(0, line.split(" ")[3])

            if "END" in line:
                status_list[line.split(" ")[1]].insert(1, line.split(" ")[3])

            if "BACKUP COMPLETE" in line:
                status_complete = "BACKUP COMPLETE"

    return render_template('status.html',  app_title=os.environ.get("APP_TITLE"), status_list=status_list, status_complete=status_complete)


@app.route("/start_nas", methods=['GET'])
def start_nas():
    try:
        with SSHClient() as ssh:
            ssh.set_missing_host_key_policy(AutoAddPolicy())
            ssh.connect(os.environ.get("IP_RASPBERRY"), username=os.environ.get(
                "USERNAME_RASPBERRY"), password=os.environ.get("PASSWORD_RASPBERRY"))
            ssh.exec_command(f"wakeonlan {os.environ.get('MAC_ADDRESS')}")
    except:
        raise Exception("Can't connect to raspberry pi")

    return redirect(url_for('main_page'))


# deprecated /!\ do not use
@app.route("/send_telegram_script", methods=['GET'])
def send_telegram_script():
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
        return Response(status=500)

    return Response(status=200)


@app.route("/send_telegram_message", methods=['GET'])
def send_telegram_message():
    message = request.args.get('message')
    url = f"https://api.telegram.org/bot{os.environ.get('TOKEN_BOT_TELEGRAM')}/sendMessage?chat_id={os.environ.get('CHAT_ID_TELEGRAM')}&text={message}"

    response = requests.get(url).json()
    if response['ok']:
        return Response(status=200)
    else:
        return Response(status=500)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=os.environ.get("APP_PORT"), debug=False)
