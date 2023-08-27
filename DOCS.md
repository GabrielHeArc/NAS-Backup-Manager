# Documentation

## API routes

### app.`main_page` [function]

Summary : Main page with list of folders. User can add folder or remove folder from list of folders selected for backup. User can also choose a date and time for backup for cronjob.
Method : GET
Parameters : None
route : /

### app.`add_folder` [function]

Summary : Add folder to list of folders selected for backup
Method : GET
Parameter : new_folder
route : /add?new_folder=folder_name

### app.`remove` [function]

Summary : Remove folder from list of folders selected for backup
Method : GET
Parameter : to_remove
route : /remove?to_remove=folder_name

### app.`generate` [function]

Summary : Generate script for backup and send it to NAS for execution
Method : POST
Data : list of folders selected for backup, date and time for cronjob
route : /generate

### app.`send_cron_job` [function]

Summary : Send cronjob to raspberry pi
Method : POST
Data : cron_notation
route : /send_cron_job

### app.`send_key_to_nas` [function]

Summary : Send public key to nas
Method : POST
Data : None
route : /send_key

### app.`send_key_api` [function]

Summary : Send public key to nas
Method : GET
Parameters : None
route : /send_key

### app.`run_script` [function]

Summary : Send script to NAS for direct execution
Method : POST
Data : script
route : /run_script

### app.`status` [function]

Summary : Get status of backup
Method : GET
Parameters : None
route : /status

### app.`start_nas_button` [function]

Summary : Start NAS
Method : GET
Parameters : None
route : /start_nas

### app.`start_nas_api` [function]

Summary : Start NAS
Method : POST
Data : None
route : /start_nas

### app.`send_telegram_message` [function]

Summary : Send message to telegram
Method : GET
Parameters : message
route : /send_telegram_message

### CustomException.`ErrorInCommandOutput` [class] [inherits: `Exception`]

Raised when there is an error in the output of the command

### tools.`load_config` [function]

Summary : Load config.ini file
:return: dict => with all config

### tools.`ssh_connection` [function]

Summary : Connect to ssh server
:param ip: ip of the server
:param username: username of the server
:param password: password of the server
:return: ssh connection

### tools.`ssh_command` [function]

Summary : Execute command on ssh server
:param ssh: ssh connection
:param command: command to execute
:return: list => with all output of the command

### tools.`write_cronjob_file` [function]

Summary : Write cronjob file
:param file: cronjob file
return: None

### tools.`send_message` [function]

Summary : Send message to telegram
:param message: message to send
:return: True if message is sent, False if not

### tools.`get_folders` [function]

Summary : Get folders to backup
:return: list => with all folders to backup

### tools.`convert_cron_notation` [function]

Summary : Convert date and time in format "yyyy-mm-dd HH:mm" to "mm HH dd MM *" for cronjob
:param date_format: date and time in format "yyyy-mm-dd HH:mm"
:return: date and time in format "mm HH dd MM*"

### tools.`parse_date_and_time` [function]

Summary : Convert date and time in format "yyyy-mm-dd HH:mm" to "dd of MMMM yyyy at HH:mm" and "yyyy-mm-dd HH:mm"
:param date_and_time: list of date and time
:return: tuple => with date and time in format "dd of MMMM yyyy at HH:mm" and date and time in format "yyyy-mm-dd HH:mm"

### tools.`create_curl_string` [function]

Summary : Create curl string
:param endpoint: endpoint of the server
:param message: message to send to the server
:return: curl string

### tools.`generate_cronjob` [function]

Summary : Create cronjob
:param cron_notation: cron notation
:param sleep_1: time to sleep before send key
:param sleep_2: time to sleep before execute script
:return: cronjob

### tools.`generate_script` [function]

Summary : Create script to execute on NAS
:param folders: list of folders to backup
:return: Text script to execute on NAS

### tools.`get_free_space_on_disk` [function]

Summary : Get free space on disk
:return: free space on disk

### tools.`get_disk_usage_for_folder_list` [function]

Summary : Get disk usage for folder list
:param folder_list: list of folder to get disk usage
:return: disk usage for folder list

### tools.`create_temp_folder` [function]

Summary : Create temp folder on raspberry pi
:return: None
