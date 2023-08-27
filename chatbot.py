import requests
import os
import json
from tools import send_message, get_channel


headers = {
    "accept": "application/json",
    "content-type": "application/json"
}


def run_bot():
    """Run chat bot."""
    if get_message():
        response_message(get_message())
        write_update_id(read_update_id()+1)
    print("Running chat bot...")


def post_request(url, payload, headers):
    return requests.post(url, json=payload, headers=headers)


def define_payload(update_id=0, limit=-1, timeout=0):
    return {
        "offset": update_id,
        "limit": limit,
        "timeout": timeout
    }


def read_update_id():
    with open("update_id.txt", "r") as file:
        return int(file.read())


def response_message(message):
        with open('chatbot_command.json', 'r') as file:
            data = json.load(file)

        for obj in data:
            if obj.get("name").lower() == message.lower():
                requests.get(f"http://{os.environ.get('IP_HOST')}/{obj.get('action')}")
                send_message(obj.get("message"), obj.get("channel"))
                break
            if message.lower() == "help":
                for obj in data:
                    send_message(obj.get("name"), "chatbot")
                break


def get_message():
    TOKEN = get_channel("chatbot")
    url_update = f"https://api.telegram.org/bot{os.environ.get(TOKEN)}/getUpdates"
    return post_request(url_update, define_payload(read_update_id(), 0, 0), headers).json().get("result")[0].get("message").get("text") if post_request(url_update, define_payload(read_update_id(), 0, 0), headers).json().get("result") else None


def write_update_id(update_id):
    with open("update_id.txt", "w") as file:
        file.write(str(update_id))