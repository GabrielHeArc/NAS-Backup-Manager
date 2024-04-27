from flask.cli import AppGroup
import requests
import os
from tools import send_message, load_config

chatbot_cli = AppGroup("chatbot", help="Chatbot CLI group.")


@chatbot_cli.command("start")
def start():
    chatbot_started = "chatbot_started"
    """Start chat bot."""
    requests.get(f"http://{os.environ.get('IP_HOST')}/start_chatbot")
    send_message(load_config()[chatbot_started], channel="chatbot")
    print("STARTING CHAT BOT...")


@chatbot_cli.command("stop")
def stop():
    chatbot_stopped = "chatbot_stopped"
    """Stop chat bot."""
    requests.get(f"http://{os.environ.get('IP_HOST')}/stop_chatbot")
    send_message(load_config()[chatbot_stopped], channel="chatbot")
    print("STOPPING CHAT BOT...")
