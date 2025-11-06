from termcolor import colored
from datetime import datetime
import bcolors


def log(text, sender, status):
    if status == 's':
        print(colored(
            f"[{datetime.now().strftime('%m-%d-%Y %H:%M:%S')}] - [{sender}] - [Fooji Bot] - {text}",
            'green'))
    if status == 'f':
        print(colored(
            f"[{datetime.now().strftime('%m-%d-%Y %H:%M:%S')}] - [{sender}] - [Fooji Bot] - {text}",
            'red'))
    if status == 'p':
        print(colored(
            f"[{datetime.now().strftime('%m-%d-%Y %H:%M:%S')}] - [{sender}] - [Fooji Bot] - {text}",
            'cyan'))
    if status == 'd':
        print(colored(
            f"[{datetime.now().strftime('%m-%d-%Y %H:%M:%S')}] - [{sender}] - [Fooji Bot] - {text}",
            'yellow'))
    if status == "S":
        print(
            bcolors.OK + f"[{datetime.now().strftime('%m-%d-%Y %H:%M:%S')}] - [{sender}] - [Fooji Bot] - " + bcolors.OKMSG + text + bcolors.ENDC)
    if status == "F":
        print(
            bcolors.ERR + f"[{datetime.now().strftime('%m-%d-%Y %H:%M:%S')}] - [{sender}] - [Fooji Bot] - " + bcolors.ERRMSG + f"{text}" + bcolors.ENDC)

