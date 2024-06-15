import requests
import os
import json
from tools import send_message, get_channel


headers = {
    "accept": "application/json",
    "User-Agent": "Telegram Bot SDK - (https://github.com/irazasyed/telegram-bot-sdk)",
    "content-type": "application/json",
}


def run_bot():
    """Run chat bot."""
    # send_message("Chatbot running", channel="chatbot")
    if get_message():
        response_message(get_message())
    # print("Running chat bot...")  # DEBUG


def post_request(url, payload, headers):
    return requests.post(url, json=payload, headers=headers)


def define_payload(update_id=0, limit=-1, timeout=0):
    return {"offset": update_id, "limit": limit, "timeout": timeout}


def read_update_id():
    with open(f"{os.environ.get('PATH_TO_FOLDER')}/update_id.txt", "r") as file:
        send_message(f"Reading : {int(file.read())}", "chatbot")
        return int(file.read())


def response_message(message):
    # split by word
    message = message.split(" ")
    command = str(message[0].lower())
    parameter = str(message[1].lower()) if len(message) > 1 else None
    print(f"message : {command}")
    print(f"parameter : {parameter}")

    with open(f"{os.environ.get('PATH_TO_FOLDER')}/chatbot_command.json", "r") as file:
        data = json.load(file)

    for obj in data:
        if obj.get("command") == command:
            if parameter:
                print(parameter)
                requests.get(
                    f"http://{os.environ.get('IP_HOST')}/{obj.get('action')}/{parameter.capitalize()}"
                )
            else:
                requests.get(f"http://{os.environ.get('IP_HOST')}/{obj.get('action')}")
            send_message(obj.get("message"), obj.get("channel"))
            break
        if command == "help":
            for obj in data:
                send_message(f"{obj.get('name')} : {obj.get('command')}", "chatbot")
            break


def get_message():
    TOKEN = get_channel("chatbot")
    url_update = f"https://api.telegram.org/bot{os.environ.get(TOKEN)}/getUpdates"
    response = requests.post(
        url_update, json=define_payload(read_update_id(), None, None), headers=headers
    )

    send_message("Debug", "chatbot")
    json_response = json.loads(response.text)

    if not json_response["result"]:
        return False

    return json_response["result"][0]["message"]["text"]


def write_update_id(update_id):
    with open(f"{os.environ.get('PATH_TO_FOLDER')}/update_id.txt", "w") as file:
        file.write(str(update_id))
