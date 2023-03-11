import datetime
from flask import Flask, Response, render_template, redirect, url_for, request
from paramiko import SSHClient, AutoAddPolicy
from scp import SCPClient
import app
import os
from dotenv import load_dotenv, find_dotenv
import requests

from tools import get_folders, convert_cron_notation, parse_date_and_time, script, send_script_for_telegram_notification, get_free_space_on_disk, get_disk_usage_for_folder_list

app = Flask(__name__)
load_dotenv(find_dotenv())

@app.route("/")
def main_page():
    return render_template('index.html', folders=get_folders(), app_title=os.environ.get("APP_TITLE"))

@app.route("/<name_folder>/remove", methods=['GET'])
def remove(name_folder):
    with open("config.txt", "r+") as f:
        d = f.readlines()
        f.seek(0)
        for i in d:
            if i != name_folder:
                f.write(i)
        f.truncate()
    return redirect(url_for('main_page'))

@app.route("/add_folder", methods=['GET'])
def add_folder():
    new_folder = request.args.get('new_folder')
    with open("config.txt", "r+") as f:
        d = f.readlines()
        if new_folder not in d:
            f.write(new_folder)
            f.write("\n")
        else:
            print("already in")
    return redirect(url_for('main_page'))

@app.route("/generate", methods=['POST'])
def generate():
    folders = request.form.getlist('folder')

    try:
        with SSHClient() as ssh:
            ssh.set_missing_host_key_policy(AutoAddPolicy())
            ssh.connect(os.environ.get("IP_RASPBERRY"), username=os.environ.get("USERNAME_RASPBERRY"), password=os.environ.get("PASSWORD_RASPBERRY"))
            ssh.exec_command(f"mkdir ~/{os.environ.get('NAME_FOLDER')}")
    except:
        raise Exception("Can't connect to raspberry pi")

    cron_data, date_string = parse_date_and_time(request.form.getlist('date_and_time'))
    cron_notation = convert_cron_notation(date_string)

    scri = script(folders)
    with open('script.sh', "w") as f:
        f.write(scri)

    send_script_for_telegram_notification()
    free_space = get_free_space_on_disk()
    disk_usage = get_disk_usage_for_folder_list(folders)
    free_space = int(free_space)
    disk_usage = int(disk_usage)
    try:
        if free_space >= disk_usage:
            pass
        else:
            raise Exception("Not enough space on disk")
    except:
        return render_template('memory_error.html')


    return render_template('gen_script.html',  app_title=os.environ.get("APP_TITLE"), script=scri, cron_data=cron_data, cron_notation=cron_notation)


@app.route("/send_script", methods=['POST'])
def run_script():
    try:
        ssh = SSHClient()
        ssh.set_missing_host_key_policy(AutoAddPolicy())
        ssh.connect(os.environ.get("IP_NAS"), username=os.environ.get("USERNAME_NAS"), password=os.environ.get("PASSWORD_NAS"))
    except:
        raise Exception("Can't connect to NAS")

    with open("script.sh", "r") as f:
        script = f.read()
    message = "Script sent to NAS for execution"

    url = f"https://api.telegram.org/bot{os.environ.get('TOKEN_BOT_TELEGRAM')}/sendMessage?chat_id={os.environ.get('CHAT_ID_TELEGRAM')}&text={message}"
    requests.get(url).json() # this sends the message
    ssh_stdin, ssh_stdout, ssh_stderr = ssh.exec_command(script)
    stdout=ssh_stdout.readlines()
    ssh.close()
    return redirect(url_for('main_page'))

@app.route("/send_cron_job", methods=['POST'])
def send_cron_job():
    try:
        ssh = SSHClient()
        ssh.set_missing_host_key_policy(AutoAddPolicy())
        ssh.connect(os.environ.get("IP_RASPBERRY"), username=os.environ.get("USERNAME_RASPBERRY"), password=os.environ.get("PASSWORD_RASPBERRY"))
        _, ssh_stdout, _ = ssh.exec_command("crontab -l")
        stdout = ssh_stdout.readlines()
        cron_notation = request.form.get('cron_notation')
        stdout[-1] = F"{cron_notation} wakeonlan {os.environ.get('MAC_ADDRESS')} && sleep 300 && curl -sSf {os.environ.get('IP_RASPBERRY')}/send_telegram_script && sshpass -p {os.environ.get('PASSWORD_NAS')} ssh {os.environ.get('USERNAME_NAS')}@{os.environ.get('IP_NAS')} < ~/{os.environ.get('NAME_FOLDER')}/script.sh \n"
    except:
        raise Exception("Can't connect to raspberry pi to send cronjob")

    with open(os.environ.get('NAME_FILE_CRONJOB'), "w") as f:
        for line in stdout:
            f.write(line)

    with SCPClient(ssh.get_transport()) as scp:
        scp.put(os.environ.get("NAME_FILE_CRONJOB"), f"~/{os.environ.get('NAME_FOLDER')}/{os.environ.get('NAME_FILE_CRONJOB')}")
        scp.put("script.sh", f"~/{os.environ.get('NAME_FOLDER')}")

    _, ssh_stdout, _ = ssh.exec_command(f"chmod a+x ~/{os.environ.get('NAME_FOLDER')}/script.sh")
    _, ssh_stdout, _ = ssh.exec_command(f"dos2unix -n ~/{os.environ.get('NAME_FOLDER')}/{os.environ.get('NAME_FILE_CRONJOB')} ~/{os.environ.get('NAME_FOLDER')}/{os.environ.get('NAME_FILE_CRONJOB')}_converted")
    _, ssh_stdout, error = ssh.exec_command(f"crontab < ~/{os.environ.get('NAME_FOLDER')}/{os.environ.get('NAME_FILE_CRONJOB')}_converted")
    ssh.close()

    message = "Cron job send to Raspberry pi"
    url = f"https://api.telegram.org/bot{os.environ.get('TOKEN_BOT_TELEGRAM')}/sendMessage?chat_id={os.environ.get('CHAT_ID_TELEGRAM')}&text={message}"
    requests.get(url).json() # this sends the message

    return redirect(url_for('status'))

@app.route("/status", methods=['GET'])
def status():
    try:
        ssh = SSHClient()
        ssh.set_missing_host_key_policy(AutoAddPolicy())
        ssh.connect(os.environ.get("IP_NAS"), username=os.environ.get("USERNAME_NAS"), password=os.environ.get("PASSWORD_NAS"))
    except:
        raise Exception("Can't connect to NAS")

    today_date = datetime.datetime.now().strftime("%Y-%m-%d")
    ssh_stdin, ssh_stdout, ssh_stderr = ssh.exec_command(f"cat /mnt/USB/USB1_c1/{today_date}/backup_history.txt")
    stdout=ssh_stdout.readlines()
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

    status_complete="BACKUP IN PROGRESS"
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
            ssh.connect(os.environ.get("IP_RASPBERRY"), username=os.environ.get("USERNAME_RASPBERRY"), password=os.environ.get("PASSWORD_RASPBERRY"))
            ssh.exec_command(f"wakeonlan {os.environ.get('MAC_ADDRESS')}")
    except:
        raise Exception("Can't connect to raspberry pi")

    return redirect(url_for('main_page'))

@app.route("/send_telegram_script", methods=['GET'])
def send_telegram_script():
    try:
        ssh = SSHClient()
        ssh.set_missing_host_key_policy(AutoAddPolicy())
        ssh.connect(os.environ.get("IP_NAS"), username=os.environ.get("USERNAME_NAS"), password=os.environ.get("PASSWORD_NAS"))

        with SCPClient(ssh.get_transport()) as scp:
            scp.put(os.environ.get("TELEGRAM_SCRIPT"), f"~/{os.environ.get('TELEGRAM_SCRIPT')}")
        ssh.exec_command(f"chmod a+x {os.environ.get('TELEGRAM_SCRIPT')}")
    except Exception as e:
        return Response(status=500)

    return Response(status=200)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=os.environ.get("APP_PORT"), debug=False)