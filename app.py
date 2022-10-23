import datetime
from flask import Flask, render_template, redirect, url_for, request
import paramiko
app = Flask(__name__)

@app.route("/")
def main_page():
    return render_template('index.html', folders=get_folders())

@app.route("/<name_folder>/remove", methods=['GET'])
def remove(name_folder):
    print(name_folder)
    with open("config.txt", "r+") as f:
        d = f.readlines()
        f.seek(0)
        for i in d:
            if i != name_folder:
                f.write(i)
        f.truncate()
    return redirect(url_for('main_page'))

@app.route("/add", methods=['GET'])
def add():
    # TODO: fix bug: can add duplicata
    new_folder = request.args.get('new_folder')
    with open("config.txt", "r+") as f:
        d = f.readlines()
        print(d)
        if new_folder not in d:
            print("OK")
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
    folders = request.form.getlist('folder')
    scri = script(folders)
    with open('script.sh', "w") as f:
        f.write(scri)
    return render_template('gen_script.html', script=scri)


def script(folders):
    script = ""
    date = datetime.datetime.now().date()
    print(folders)
    script += f"mkdir -p /mnt/USB/USB1_c1/{date} && "
    for folder in folders:
        script += f"echo \"START {folder[:-2]} at $(date +%H:%M)\">> \"/mnt/USB/USB1_c1/{date}/backup_history.txt\" && "
        script += f"cp -r \"/mnt/HD/HD_a2/{folder[:-2]}\" \"/mnt/USB/USB1_c1/{date}\" && "
        script += f"echo \"END {folder[:-2]} at $(date +%H:%M)\">> \"/mnt/USB/USB1_c1/{date}/backup_history.txt\" && "

    script += f"echo \"END OF SCRIPT\">> \"/mnt/USB/USB1_c1/{date}/backup_history.txt\" &"

    return script

@app.route("/sent", methods=['POST'])
def send():
        server = "192.168.0.51"
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect(server, username="sshd", password="FD5tvxQH2RquZjR")

        with open("script.sh", "r") as f:
            script = f.read()
        ssh_stdin, ssh_stdout, ssh_stderr = ssh.exec_command(script)
        stdout=ssh_stdout.readlines()
        ssh.close()
        print(stdout)
        return redirect(url_for('main_page'))


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')