import datetime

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
        script += f"echo \"START {folder.strip()} at $(date +%H:%M)\">> \"/mnt/USB/USB1_c1/{date}/backup_history.txt\" && "
        script += f"cp -r \"/mnt/HD/HD_a2/{folder.strip()}\" \"/mnt/USB/USB1_c1/{date}\" && "
        script += f"echo \"END {folder.strip()} at $(date +%H:%M)\">> \"/mnt/USB/USB1_c1/{date}/backup_history.txt\" && "

    script += f"echo \"BACKUP COMPLETED\">> \"/mnt/USB/USB1_c1/{date}/backup_history.txt\" &"

    return script
