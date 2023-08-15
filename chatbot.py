import requests
import os


url = f"https://api.telegram.org/bot{os.environ.get('TOKEN_RPI_NOTIFIER_BOT')}/getUpdates"


def run_bot():
    """Run chat bot."""
    if get_message():
        print(get_message())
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
    if message == "help":
        url = f"https://api.telegram.org/bot{os.environ.get('TOKEN_NBM_CHAT_BOT')}/sendMessage?chat_id=5936757149&text=This+is+help"
        print(requests.get(url).json())


def get_message():
    return post_request(url, define_payload(read_update_id(), 0, 0), headers).json().get("result")[0].get("message").get("text") if post_request(url, define_payload(read_update_id(), 0, 0), headers).json().get("result") else None


headers = {
    "accept": "application/json",
    "content-type": "application/json"
}


def write_update_id(update_id):
    with open("update_id.txt", "w") as file:
        file.write(str(update_id))
