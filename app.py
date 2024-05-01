import datetime
from flask import Flask, Response, render_template, redirect, url_for, request
from paramiko import SSHException
from scp import SCPClient
from CustomException import ErrorInCommandOutput
from paramiko.ssh_exception import NoValidConnectionsError
import os
from dotenv import load_dotenv, find_dotenv
import requests
from apscheduler.schedulers.background import BackgroundScheduler
from chatbot import run_bot, response_message
from cli import chatbot_cli
from tools import (
    create_curl_string,
    get_folders,
    convert_cron_notation,
    parse_date_and_time,
    generate_script,
    get_free_space_on_disk,
    create_temp_folder,
    load_config,
    send_message,
    generate_cronjob,
    ssh_connection,
    ssh_command,
    write_cronjob_file,
    get_channel,
    get_disk_usage_for_folder,
)

app = Flask(__name__)
app.cli.add_command(chatbot_cli)

load_dotenv(find_dotenv())
messages = load_config()

scheduler = BackgroundScheduler(daemon=True)
scheduler.start()


@app.route("/")
def main_page():
    """
    Summary : Main page with list of folders. User can add folder or remove folder from list of folders selected for backup. User can also choose a date and time for backup for cronjob.
    Method : GET
    Parameters : None
    route : /

    """
    return render_template(
        "index.html", folders=get_folders(), app_title=os.environ.get("APP_TITLE")
    )


@app.route("/add", methods=["GET"])
def add_folder():
    """
    Summary : Add folder to list of folders selected for backup
    Method : GET
    Parameter : new_folder
    route : /add?new_folder=folder_name

    """
    new_folder = request.args.get("new_folder")
    with open("config.txt", "r+") as file:
        list_folders = file.readlines()
        new_folder = f"{new_folder} \n"
        if new_folder not in list_folders:
            file.write(new_folder)
        else:
            return Response("Duplicate : Folder already in list", status=409)
    return redirect(url_for("main_page"), code=302)


@app.route("/remove", methods=["GET"])
def remove():
    """
    Summary : Remove folder from list of folders selected for backup
    Method : GET
    Parameter : to_remove
    route : /remove?to_remove=folder_name

    """
    to_remove = request.args.get("to_remove")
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
        return Response(messages["500_error"], status=500)

    return redirect(url_for("main_page"), code=302)


@app.route("/generate", methods=["POST"])  # TODO REFACTOR
def generate():
    """
    Summary : Generate script for backup and send it to NAS for execution
    Method : POST
    Data : list of folders selected for backup, date and time for cronjob
    route : /generate
    """
    folders = request.form.getlist("folder")
    create_temp_folder()  # create temp folder for backup on Raspberry

    cron_data, date_string = parse_date_and_time(request.form.getlist("date_and_time"))
    cron_notation = convert_cron_notation(date_string)

    script = generate_script(
        folders, name_folder_backup=request.form.getlist("date_and_time")[0]
    )
    with open("script.sh", "w") as f:
        f.write(script)

    # ternary condition
    started = True if test_startup().status_code == 200 else False

    return render_template(
        "gen_script.html",
        app_title=os.environ.get("APP_TITLE"),
        script=script,
        cron_data=cron_data,
        cron_notation=cron_notation,
        started=started,
    )


@app.route("/get_space", methods=["GET"])
def get_space():
    folder = request.args.get("folder")
    try:
        free_space = get_free_space_on_disk()
    except SSHException as e:
        return Response(
            f"{messages['Error_while_checking_free_space_on_disk']} : {e}", status=500
        )
    except ErrorInCommandOutput as e:
        return Response(
            f"{messages['Error_while_checking_free_space_on_disk']} {e}", status=500
        )
    except Exception as e:
        return Response(
            f"{messages['Something_went_wrong_while_checking_free_space_on_disk']} : {e}",
            status=500,
        )

    try:
        disk_usage = get_disk_usage_for_folder(folder)
    except SSHException as e:
        return Response(
            f"Error while checking disk usage for folders to backup : {e}", status=500
        )
    except ErrorInCommandOutput as e:
        return Response(
            f"Error in command while checking disk usage for folders to backup: {e}",
            status=500,
        )
    except Exception as e:
        return Response(
            f"Something went wrong while checking disk usage for folders to backup: {e}",
            status=500,
        )

    try:
        free_space = int(free_space)
        disk_usage = int(disk_usage)
    except Exception as e:
        return Response(
            f"Error while converting free space and disk usage to int : {e}", status=500
        )

    try:
        if free_space >= disk_usage:
            send_message("Space OK")
            return Response(status=200)
        else:
            raise Exception("Not enough space on disk")
    except Exception:
        send_message("Not enough space on disk")


@app.route("/send_cron_job", methods=["POST"])
def send_cron_job():
    """
    Summary : Send cronjob to raspberry pi
    Method : POST
    Data : cron_notation
    route : /send_cron_job

    """
    cron_notation = request.form.get("cron_notation")
    try:
        ssh = ssh_connection(
            os.environ.get("IP_RASPBERRY"),
            username=os.environ.get("USERNAME_RASPBERRY"),
            password=os.environ.get("PASSWORD_RASPBERRY"),
        )
        stdout = ssh_command(ssh, "crontab -l")
        stdout[-1] = generate_cronjob(
            cron_notation, os.environ.get("TIME_AFTER_START_UP"), 60
        )
    except ErrorInCommandOutput as e:
        return Response(f"{messages['error_in_command']} : {e}", status=500)
    except Exception as e:
        return Response(
            f"{messages['something_went_wrong_while_connecting_to_raspberry_and_cronjob']} : {e}",
            status=500,
        )

    write_cronjob_file(stdout)

    try:
        with SCPClient(ssh.get_transport()) as scp:
            scp.put(
                os.environ.get("NAME_FILE_CRONJOB"),
                f"~/{os.environ.get('NAME_FOLDER')}/{os.environ.get('NAME_FILE_CRONJOB')}",
            )
            scp.put("script.sh", f"~/{os.environ.get('NAME_FOLDER')}")
    except Exception as e:
        return Response(
            f"{messages['something_went_wrong_while_transfering_cronjob']} : {e}",
            status=500,
        )

    try:
        ssh_command(ssh, f"chmod a+x ~/{os.environ.get('NAME_FOLDER')}/script.sh")
        ssh_command(
            ssh,
            f"dos2unix -n -q ~/{os.environ.get('NAME_FOLDER')}/{os.environ.get('NAME_FILE_CRONJOB')} ~/{os.environ.get('NAME_FOLDER')}/{os.environ.get('NAME_FILE_CRONJOB')}_converted || echo \"Error while converting file with dos2unix\" >&2",
        )
        ssh_command(
            ssh,
            f"crontab < ~/{os.environ.get('NAME_FOLDER')}/{os.environ.get('NAME_FILE_CRONJOB')}_converted",
        )
    except ErrorInCommandOutput as e:
        return Response(
            f"{messages['something_went_wrong_while_sending_cronjob']} : {e}",
            status=500,
        )
    ssh.close()

    send_message(f"{messages['cronjob_sent_to_raspberry']} : {cron_notation}")

    if test_startup().status_code == 200:
        return redirect(url_for("status"), code=302)
    else:
        return redirect(url_for("main_page"), code=302)


@app.route("/send_key", methods=["POST"])
def send_key_to_nas():
    """
    Summary : Send public key to nas
    Method : POST
    Data : None
    route : /send_key

    """
    try:
        ssh = ssh_connection(
            os.environ.get("IP_RASPBERRY"),
            username=os.environ.get("USERNAME_RASPBERRY"),
            password=os.environ.get("PASSWORD_RASPBERRY"),
        )
        stdout = ssh_command(ssh, os.environ.get("PATH_TO_SCRIPT_SEND_KEY"))
        print(stdout)
    except SSHException as e:
        send_message(
            f"{messages['raspberry_cant_connect_to_nas_while_sending_public_key']} : {e}"
        )
        return Response(
            f"{messages['raspberry_cant_connect_to_nas_while_sending_public_key']} : {e}",
            status=500,
        )
    except ErrorInCommandOutput as e:
        send_message(f"{messages['error_in_command_while_sending_public_key']} : {e}")
        return Response(
            f"{messages['error_in_command_while_sending_public_key']} : {e}", status=500
        )

    send_message(messages["public_key_sent_to_nas"])
    return redirect(url_for("main_page"), code=302)


@app.route("/send_key", methods=["GET"])
def send_key_api():
    """
    Summary : Send public key to nas
    Method : GET
    Parameters : None
    route : /send_key

    """
    try:
        ssh = ssh_connection(
            os.environ.get("IP_RASPBERRY"),
            username=os.environ.get("USERNAME_RASPBERRY"),
            password=os.environ.get("PASSWORD_RASPBERRY"),
        )
        stdout = ssh_command(ssh, os.environ.get("PATH_TO_SCRIPT_SEND_KEY"))
        print(stdout)
    except SSHException as e:
        send_message(
            f"{messages['raspberry_cant_connect_to_nas_while_sending_public_key']} : {e}"
        )
        return Response(
            f"{messages['raspberry_cant_connect_to_nas_while_sending_public_key']} : {e}",
            status=500,
        )
    except ErrorInCommandOutput as e:
        send_message(
            f"{messages['raspberry_cant_connect_to_nas_while_sending_public_key']} : {e}"
        )
        return Response(
            f"{messages['raspberry_cant_connect_to_nas_while_sending_public_key']} : {e}",
            status=500,
        )

    send_message(messages["public_key_sent_to_nas"])
    return Response(f"{messages['public_key_sent_to_nas']}", status=200)


@app.route("/backup_pi", methods=["GET"])
def backup_pi_api():
    """
    Summary : Start backup of raspberry pi
    Method : GET
    Parameters : None
    route : /backup_pi

    """
    try:
        ssh = ssh_connection(
            os.environ.get("IP_RASPBERRY"),
            username=os.environ.get("USERNAME_RASPBERRY"),
            password=os.environ.get("PASSWORD_RASPBERRY"),
        )
        stdout = ssh_command(ssh, os.environ.get("PATH_TO_SCRIPT_BACKUP_PI"))
        print(stdout)
    except SSHException as e:
        send_message(
            f"{messages['raspberry_cant_connect_to_nas_while_starting_backup_pi']} : {e}"
        )
        return Response(
            f"{messages['raspberry_cant_connect_to_nas_while_starting_backup_pi']} : {e}",
            status=500,
        )
    except ErrorInCommandOutput as e:
        send_message(
            f"{messages['raspberry_cant_connect_to_nas_while_starting_backup_pi']} : {e}"
        )
        return Response(
            f"{messages['raspberry_cant_connect_to_nas_while_starting_backup_pi']} : {e}",
            status=500,
        )

    send_message(messages["starting_backup_pi"])
    return Response(f"{messages['starting_backup_pi']}", status=200)


@app.route("/backup_pi", methods=["POST"])
def backup_pi():
    """
    Summary : Start backup of raspberry pi
    Method : POST
    Data : None
    route : /backup_pi

    """
    try:
        ssh = ssh_connection(
            os.environ.get("IP_RASPBERRY"),
            username=os.environ.get("USERNAME_RASPBERRY"),
            password=os.environ.get("PASSWORD_RASPBERRY"),
        )
        stdout = ssh_command(ssh, os.environ.get("PATH_TO_SCRIPT_BACKUP_PI"))
        print(stdout)
    except SSHException as e:
        send_message(
            f"{messages['raspberry_cant_connect_to_nas_while_starting_backup_pi']} : {e}"
        )
        return Response(
            f"{messages['raspberry_cant_connect_to_nas_while_starting_backup_pi']} : {e}",
            status=500,
        )
    except ErrorInCommandOutput as e:
        send_message(
            f"{messages['raspberry_cant_connect_to_nas_while_starting_backup_pi']} : {e}"
        )
        return Response(
            f"{messages['raspberry_cant_connect_to_nas_while_starting_backup_pi']} : {e}",
            status=500,
        )

    send_message(messages["starting_backup_pi"])
    return redirect(url_for("main_page"), code=302)


@app.route("/open_port", methods=["GET"])
def open_port():
    """
    Summary : Start backup of raspberry pi
    Method : GET
    Parameters : None
    route : /open_port

    """
    try:
        ssh = ssh_connection(
            os.environ.get("IP_RASPBERRY"),
            username=os.environ.get("USERNAME_RASPBERRY"),
            password=os.environ.get("PASSWORD_RASPBERRY"),
        )
        stdout = ssh_command(ssh, os.environ.get("PATH_TO_SCRIPT_PORT_FORWARDING"))
        print(stdout)
    except SSHException as e:
        send_message(f"{messages['raspberry_not_reachable_while_opening_port']} : {e}")
        return Response(
            f"{messages['raspberry_not_reachable_while_opening_port']} : {e}",
            status=500,
        )
    except ErrorInCommandOutput as e:
        send_message(f"{messages['error_in_command_while_opening_port']} : {e}")
        return Response(
            f"{messages['error_in_command_while_opening_port']} : {e}", status=500
        )

    send_message(messages["opening_port"])
    return Response(f"{messages['opening_port']}", status=200)


@app.route("/run_script", methods=["POST"])
def run_script():
    """
    Summary : Send script to NAS for direct execution
    Method : POST
    Data : script
    route : /run_script

    """
    try:
        ssh = ssh_connection(
            os.environ.get("IP_NAS"),
            os.environ.get("USERNAME_NAS"),
            os.environ.get("PASSWORD_NAS"),
        )
        if not send_message(messages["script_sent_to_nas"]):
            return Response("Can't send message to Telegram", status=500)

        with open("script.sh", "r") as f:
            script = f.read()
        ssh_command(ssh, script)

    except ErrorInCommandOutput as e:
        return Response(f"Error in the command: {e}", status=500)

    except SSHException:
        return Response("Can't connect to NAS", status=500)

    except Exception as e:
        return Response(
            f"Something went wrong while sending script to NAS : {e}", status=500
        )

    return redirect(url_for("main_page"), code=302)


@app.route("/status", methods=["GET"])
def status():
    """
    Summary : Get status of backup
    Method : GET
    Parameters : None
    route : /status

    """

    app.logger.info("Getting status of backup")
    try:
        ssh = ssh_connection(
            os.environ.get("IP_NAS"),
            username=os.environ.get("USERNAME_NAS"),
            password=os.environ.get("PASSWORD_NAS"),
        )
    except SSHException:
        return Response("Can't connect to NAS", status=500)

    today_date = datetime.datetime.now().strftime("%Y-%m-%d")
    try:
        stdout = ssh_command(
            ssh, f"cat /mnt/USB/USB1_c1/{today_date}/backup_history.txt 2>/dev/null"
        )
    except ErrorInCommandOutput as e:
        return Response(f"Error in the command : {e}", status=500)
    except Exception as e:
        return Response(
            f"Something went wrong while sending command to NAS : {e}", status=500
        )
    ssh.close()

    with open("script.sh", "r") as f:
        script = f.read()

    # status_list content are folder names in the current script and they will be checked for displaying status
    status_list = {}
    with open("config.txt", "r+") as f:
        for line in f:
            if line[:-1] in script:
                status_list[line.strip()] = list()

    with open(os.environ.get("NAME_FILE_STATUS"), "w") as f:
        for line in stdout:
            f.write(line)

    status_complete = messages["backup_in_progress"]
    # Read file add check if word "START" or "END" is in line
    with open(os.environ.get("NAME_FILE_STATUS"), "r") as f:
        for line in f:
            if messages["start_backup_for_folder"] in line:
                status_list[line.split(" ")[1]].insert(0, line.split(" ")[3])

            if messages["end_backup_for_folder"] in line:
                status_list[line.split(" ")[1]].insert(1, line.split(" ")[3])

            if messages["backup_completed"] in line:
                status_complete = messages["backup_completed"]

    return render_template(
        "status.html",
        app_title=os.environ.get("APP_TITLE"),
        status_list=status_list,
        status_complete=status_complete,
    )


@app.route("/start_nas", methods=["GET"])
def start_nas_api():
    """
    Summary : Start NAS
    Method : GET
    Parameters : None
    route : /start_nas

    """
    try:
        send_message(f"{messages['testing_nas_startup']}")
        ssh = ssh_connection(
            os.environ.get("IP_RASPBERRY"),
            username=os.environ.get("USERNAME_RASPBERRY"),
            password=os.environ.get("PASSWORD_RASPBERRY"),
        )
        ssh_command(
            ssh,
            f"ping -c {os.environ.get('NUMBER_OF_PING_BEFORE')} {os.environ.get('IP_NAS')} || echo 'error' >&2",
        )
    except ErrorInCommandOutput:
        send_message(
            f"{messages['nas_is_not_started']} {messages['trying_to_start_nas']}"
        )
        ssh_command(ssh, f"wakeonlan {os.environ.get('MAC_ADDRESS')}")
        try:
            ssh_command(
                ssh,
                f"ping -c {os.environ.get('NUMBER_OF_PING_AFTER')} {os.environ.get('IP_NAS')} || echo 'error' >&2",
            )
        except ErrorInCommandOutput as e:
            send_message(messages["nas_failed_to_start"])
            return Response(
                f"{messages['nas_failed_to_start']} : Error => {e}", status=500
            )
        except SSHException:
            send_message(messages["error_while_checking_nas_state"])
            return Response("Can't connect to Raspberry", status=500)
        ssh_command(ssh, f"curl -sSf {create_curl_string('send_key')}")
    except SSHException:
        send_message(messages["error_while_checking_nas_state"])
        return Response("Can't connect to Raspberry", status=500)
    finally:
        ssh.close()

    send_message(messages["wakeonlan_command_sent_to_raspberry"])
    return Response(messages["wakeonlan_command_sent_to_raspberry"], status=200)


@app.route("/start_nas", methods=["POST"])
def start_nas_button():
    """
    Summary : Start NAS
    Method : POST
    Data : None
    route : /start_nas

    """
    try:
        ssh = ssh_connection(
            os.environ.get("IP_RASPBERRY"),
            username=os.environ.get("USERNAME_RASPBERRY"),
            password=os.environ.get("PASSWORD_RASPBERRY"),
        )
        ssh_command(ssh, f"wakeonlan {os.environ.get('MAC_ADDRESS')}")
        send_message(messages["wakeonlan_command_sent_to_raspberry"])
    except ErrorInCommandOutput:
        send_message(messages["error_while_starting_nas"])
        return Response(messages["error_while_starting_nas"], status=500)
    except SSHException:
        send_message(messages["can_connect_to_raspberry_while_starting_nas"])
        return Response(
            messages["can_connect_to_raspberry_while_starting_nas"], status=500
        )
    finally:
        ssh.close()

    send_message(messages["nas_is_started"])

    return redirect(url_for("main_page"), code=302)


@app.route("/test_startup", methods=["GET"])
def test_startup():
    """
    Summary : Test if NAS is started
    Method : GET
    Parameters : None
    route : /test_startup

    """
    try:
        ssh = ssh_connection(
            os.environ.get("IP_RASPBERRY"),
            username=os.environ.get("USERNAME_RASPBERRY"),
            password=os.environ.get("PASSWORD_RASPBERRY"),
        )
        ssh_command(
            ssh,
            f"ping -c {os.environ.get('NUMBER_OF_PING_BEFORE')} {os.environ.get('IP_NAS')} || echo 'error' >&2",
        )
    except ErrorInCommandOutput as e:
        send_message(messages["nas_is_not_started"])
        return Response(f"{messages['nas_is_not_started']} : Error => {e}", status=500)
    except SSHException:
        send_message(messages["can_connect_to_raspberry_while_checking_nas_state"])
        return Response(
            messages["can_connect_to_raspberry_while_checking_nas_state"], status=500
        )
    finally:
        ssh.close()

    send_message(messages["nas_is_started"])
    return Response(messages["nas_is_started"], status=200)


@app.route("/send_telegram_message", methods=["GET"])
def send_telegram_message():
    """
    Summary : Send message to telegram
    Method : GET
    Parameters : message
    route : /send_telegram_message

    """
    message = request.args.get("message")
    channel = request.args.get("channel", default="nbm_manager")

    TOKEN = get_channel(channel)

    url = f"https://api.telegram.org/bot{os.environ.get(TOKEN)}/sendMessage?chat_id={os.environ.get('CHAT_ID')}&text={message}"

    response = requests.get(url).json()
    if response["ok"]:
        return Response(status=200)
    else:
        return Response(status=500)


@app.route("/shutdown_nas", methods=["POST"])
def shutdown_nas_button():
    """
    Summary : Shutdown NAS
    Method : GET
    Parameters : None
    route : /shutdown_nas

    """
    try:
        ssh = ssh_connection(
            os.environ.get("IP_NAS"),
            username=os.environ.get("USERNAME_NAS"),
            password=os.environ.get("PASSWORD_NAS"),
        )
        ssh_command(ssh, "halt")
        message = messages["shutdown_command_sent_to_raspberry"]
        status = 200
    except NoValidConnectionsError:
        message = messages["can_not_connect_to_nas"]
        status = 500
    except ErrorInCommandOutput:
        message = messages["error_while_shutting_down_nas"]
        status = 500
    except SSHException:
        message = messages["can_connect_to_raspberry_while_shutting_down_nas"]
        status = 500
    finally:
        send_message(message)
        ssh.close()

    return Response(message, status=status)


@app.route("/shutdown_nas", methods=["GET"])
def shutdown_nas_api():
    """
    Summary : Shutdown NAS
    Method : GET
    Parameters : None
    route : /shutdown_nas

    """
    try:
        print("Shutdown NAS")
        ssh = ssh_connection(
            os.environ.get("IP_NAS"),
            username=os.environ.get("USERNAME_NAS"),
            password=os.environ.get("PASSWORD_NAS"),
        )
        ssh_command(ssh, "halt")
        message = messages["shutdown_command_sent_to_raspberry"]
        status = 200
    except NoValidConnectionsError:
        message = messages["can_not_connect_to_nas"]
        status = 500
    except ErrorInCommandOutput as e:
        message = f"{messages['error_while_shutting_down_nas']}: {e}"
        status = 500
    except SSHException:
        message = messages["can_connect_to_raspberry_while_shutting_down_nas"]
        status = 500

    finally:
        print("Confirm shutdown")
        send_message(message)
        ssh.close()

    return Response(message, status=status)


@app.route("/start_chatbot", methods=["GET"])
def start_chatbot():
    scheduler.add_job(
        run_bot,
        "interval",
        seconds=int(os.environ.get("TELEGRAM_REFRESH_TIME")),
        id="run_bot",
        max_instances=4,
    )
    send_message(messages["chatbot_started"], channel="chatbot")
    return redirect(url_for("main_page"), code=302)


@app.route("/stop_chatbot", methods=["GET"])
def stop_chatbot():
    scheduler.remove_job("run_bot")
    send_message(messages["chatbot_stopped"], channel="chatbot")
    return redirect(url_for("main_page"), code=302)


@app.route("/new_message", methods=["GET"])
def new_message():
    message = request.args.get("message")
    response_message(message)
    print(message)
    return Response(status=200)


@app.route("/cancel_stop/<cancel>", methods=["GET"])
def cancel_stop(cancel: str):
    with open("cancel_stop.txt", "w") as f:
        f.write(cancel)

    return redirect(url_for("main_page"), code=302)


@app.route("/conditional_shutdown", methods=["GET"])
def conditional_shutdown():
    with open("cancel_stop.txt", "r") as f:
        cancel = f.read()
    if cancel == "False":
        print("cancel is False, shutdown now")
        shutdown_nas_api()
        return redirect(url_for("main_page"), code=302)
    else:
        print("cancel is True, do not shutdown")
        with open("cancel_stop.txt", "w") as f:
            f.write("False")
        return redirect(url_for("main_page"), code=302)


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=os.environ.get("APP_PORT"),
        debug=os.environ.get("FLASK_DEBUG"),
    )  # type: ignore
