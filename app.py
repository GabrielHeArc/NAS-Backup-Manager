import datetime
from flask import Flask, render_template, redirect, url_for, request
import paramiko
import app
import os
app = Flask(__name__)

@app.route("/")
def main_page():
    app_title = os.environ.get("APP_TITLE")
    return render_template('index.html', folders=get_folders(), app_title=app_title)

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

def get_folders():
    with open("config.txt", "r") as f:
        d = f.readlines()
        lists_folder = []
        for i in d:
            lists_folder.append(i)
    return lists_folder

@app.route("/generate", methods=['POST'])
def generate():
    app_title = os.environ.get("APP_TITLE")
    folders = request.form.getlist('folder')
    cron_data, date_string = parse_date_and_time(request.form.getlist('date_and_time'))

    cron_notation = convert_cron_notation(date_string)

    scri = script(folders)
    with open('script.sh', "w") as f:
        f.write(scri)
    return render_template('gen_script.html',  app_title=app_title, script=scri, cron_data=cron_data, cron_notation=cron_notation)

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
    # print(time)

    full_date = date + " " + time
    date_format_input = datetime.datetime.strptime(full_date, "%Y-%m-%d %H:%M")
    date_format_output = datetime.datetime.strftime(date_format_input, "%d of %b %Y at %H:%M")
    return date_format_output, full_date

def script(folders):
    script = ""
    date = datetime.datetime.now().date()
    # print(folders)
    script += f"mkdir -p /mnt/USB/USB1_c1/{date} && "
    for folder in folders:
        script += f"echo \"START {folder[:-2]} at $(date +%H:%M)\">> \"/mnt/USB/USB1_c1/{date}/backup_history.txt\" && "
        script += f"cp -r \"/mnt/HD/HD_a2/{folder[:-2]}\" \"/mnt/USB/USB1_c1/{date}\" && "
        script += f"echo \"END {folder[:-2]} at $(date +%H:%M)\">> \"/mnt/USB/USB1_c1/{date}/backup_history.txt\" && "

    script += f"echo \"END OF SCRIPT\">> \"/mnt/USB/USB1_c1/{date}/backup_history.txt\" &"

    return script

@app.route("/send_script", methods=['POST'])
def run_script():
        ip_server = os.environ.get("IP_NAS")
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect(ip_server, username=os.environ.get("USERNAME_NAS"), password=os.environ.get("PASSWORD_NAS"))

        with open("script.sh", "r") as f:
            script = f.read()
        ssh_stdin, ssh_stdout, ssh_stderr = ssh.exec_command(script)
        stdout=ssh_stdout.readlines()
        ssh.close()
        return redirect(url_for('main_page'))


@app.route("/send_cron_job", methods=['POST'])
def send_cron_job():
        ip_raspberry = os.environ.get("IP_RASPBERRY")
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect(ip_raspberry, username=os.environ.get("USERNAME_RASPBERRY"), password=os.environ.get("PASSWORD_RASPBERRY"))

        ssh_stdin, ssh_stdout, ssh_stderr = ssh.exec_command("crontab -e")
        stdout=ssh_stdout.readlines()
        print(stdout)
        ssh.close()
        return redirect(url_for('main_page'))



if __name__ == '__main__':
    app.run()