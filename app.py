from flask import Flask, render_template, redirect, url_for, request
from paramiko import SSHClient, AutoAddPolicy
from scp import SCPClient
import app
import os
from dotenv import load_dotenv, find_dotenv

from tools import get_folders, convert_cron_notation, parse_date_and_time, script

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
    # TODO: fix bug: can add duplicata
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
    app_title = os.environ.get("APP_TITLE")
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
        stdout[-1] = F"{cron_notation} sshpass -p {os.environ.get('PASSWORD_NAS')} ssh {os.environ.get('USERNAME_NAS')}@{os.environ.get('IP_NAS')} < ~/{os.environ.get('NAME_FOLDER')}/script.sh \n"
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

    # _, ssh_stdout, error = ssh.exec_command('echo "\n" | cronitor discover')


    ssh.close()
    return redirect(url_for('main_page'))

@app.route("/status", methods=['GET'])
def status():
    try:
        ssh = SSHClient()
        ssh.set_missing_host_key_policy(AutoAddPolicy())
        ssh.connect(os.environ.get("IP_NAS"), username=os.environ.get("USERNAME_NAS"), password=os.environ.get("PASSWORD_NAS"))
    except:
        raise Exception("Can't connect to NAS")

    ssh_stdin, ssh_stdout, ssh_stderr = ssh.exec_command(f"cat /mnt/USB/USB1_c1/2023-01-15/backup_history.txt") #TODO Make date variable
    stdout=ssh_stdout.readlines()
    # print(stdout) #TODO Remove
    ssh.close()

    with open("script.sh", "r") as f:
        script = f.read()

    # status_list content are folder names in the current script and they will be checked for displaying status
    status_list = {}
    with open("config.txt", "r+") as f:
        for line in f:
            if line[:-2] in script:
                # print(line.strip())
                status_list[line.strip()] = tuple(["", ""])
    # for i in status_list:
    #     print(i)

    with open(os.environ.get('NAME_FILE_STATUS'), "w") as f:
        for line in stdout:
            f.write(line)


    # Read file add check if word "START" or "END" is in line
    # a = 0
    global start_time
    global end_time
    with open(os.environ.get('NAME_FILE_STATUS'), "r") as f:
        start_time = ""
        end_time = ""
        for line in f:
            if "END" in line:
                for i in status_list.keys():
                    if i in line.strip():
                        end_time = line.split(" ")[3]
                        status_list[i] = tuple([start_time.strip(), end_time.strip()])
            if "START" in line:
                for i in status_list.keys():
                    if i in line.strip():
                        start_time = line.split(" ")[3]
                        status_list[i] = tuple([start_time.strip(), end_time.strip()])
                        print(end_time.strip())

    # print(status_list)

    # with open(os.environ.get('NAME_FILE_STATUS'), "r") as f:
        # for line in f:


    return render_template('status.html',  app_title=os.environ.get("APP_TITLE"), status_list=status_list)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=os.environ.get("APP_PORT"), debug=True)