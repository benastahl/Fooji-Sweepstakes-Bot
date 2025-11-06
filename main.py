import threading
import json
import time
import requests
import urllib3
import colorama
import os
import bcolors
import sys
import uuid

from datetime import datetime
from termcolor import colored
from random_address import real_random_address
from bs4 import BeautifulSoup
from json.decoder import JSONDecodeError
from _utils import log
from discord_webhook import DiscordWebhook, DiscordEmbed
from requests.adapters import HTTPAdapter, Retry

colorama.init()
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
retry = Retry(connect=3, backoff_factor=0.5)
adapter = HTTPAdapter(max_retries=retry)
running_count, carted_count, submitting_count, checkouts_count, declines_count, cookie_count = 0, 0, 0, 0, 0, 0
statusLock = threading.Lock()

script_name = "Fooji Bot"


class Task:

    def __init__(self, campaign_key, settings, proxy):

        # General
        self.s = requests.session()
        self.user_agent = "Mozilla/5.0 (Windows NT 10.0; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/39.0.2171.71 Safari/537.36 Edge/12.0"
        self.success_webhook = settings["success_webhook"]

        self.capMonster_api_key = settings["capMonster_api_key"]
        self.recaptchaSiteKey = settings["recaptchaSiteKey"]
        self.google_api_key = settings["google_api_key"]

        # Task
        self.task_number = None
        self.entry_url = None
        self.campaign_key = campaign_key
        self.fooji_url = f"https://{campaign_key}.fooji.com/"

        self.fingerprint = uuid.uuid1()
        # self.ipv4 = proxy.split(":")[0]
        self.organizationId = None
        self.periods = None
        self.has_ended = True

        self.randAddress = real_random_address()
        self.address1 = self.randAddress.get('address1')
        self.city = self.randAddress.get('city')
        self.state = self.randAddress.get('state')
        self.postalCode = self.randAddress.get('postalCode')

        # Proxy
        self.proxy = {}

    def proxy_config(self):
        parsed_proxy = None
        try:
            (IPv4, Port, username, password) = self.proxy.split(':')
            ip = IPv4 + ':' + Port
            parsed_proxy = {
                "http": "http://" + username + ":" + password + "@" + ip,
                "https": "http://" + username + ":" + password + "@" + ip,
            }
        except ValueError:
            self.log("Invalid proxy.", "f")
            exit(1)
        self.proxy = parsed_proxy

    @staticmethod
    def form_to_data(_request, form_id):
        HTML = BeautifulSoup(_request.text, "html.parser")
        FORM = HTML.find("form", {"id": form_id})
        FORM_DATA = {}
        for INPUT in FORM.find_all("input"):
            name = INPUT.get("name")
            value = INPUT.get("value")
            if not name:
                continue
            FORM_DATA[name] = value

        if form_id == "paymentFrm":
            return FORM["action"], FORM_DATA
        return FORM_DATA

    def send_webhook(self):
        color = 3066993

        webhook = DiscordWebhook(url=self.success_webhook)

        # create embed object for webhook
        embed = DiscordEmbed(title="Successful Entry!", color=color, url=self.entry_url)

        # set footer
        embed.set_footer(text=f'{script_name} Bot')

        # set timestamp (default is now)
        embed.set_timestamp()

        # add embed object to webhook
        webhook.add_embed(embed)

        webhook.execute()

    @staticmethod
    def status_update(*args):
        global running_count, carted_count, submitting_count, checkouts_count, declines_count, cookie_count

        statusLock.acquire()
        if "cookie" in args:
            cookie_count += 1
        elif "run" in args:
            running_count += 1
        elif "cart" in args:
            carted_count += 1
        elif "submit" in args:
            submitting_count += 1
        elif "checkout" in args:
            submitting_count -= 1
            carted_count -= 1
            running_count -= 1
            checkouts_count += 1
        elif "decline" in args:
            submitting_count -= 1
            carted_count -= 1
            running_count -= 1
            declines_count += 1
        if sys.platform.startswith("win"):
            os.system(
                f"title {script_name} Bot - Running: {running_count} - Carted: {carted_count} - Submitting: {submitting_count} - Checkouts: {checkouts_count} - Cookies: {cookie_count} - Declines: {declines_count}")
        statusLock.release()

    def log(self, text, status):
        if status == 's':
            print(colored(
                f"[{datetime.now().strftime('%m-%d-%Y %H:%M:%S')}] - [{self.task_number + 1}] - [{script_name}] - {text}",
                'green'))
        if status == 'f':
            print(colored(
                f"[{datetime.now().strftime('%m-%d-%Y %H:%M:%S')}] - [{self.task_number + 1}] - [{script_name}] - {text}",
                'red'))

        if status == 'p':
            print(colored(
                f"[{datetime.now().strftime('%m-%d-%Y %H:%M:%S')}] - [{self.task_number + 1}] - [{script_name}] - {text}",
                'cyan'))

        if status == 'd':
            print(colored(
                f"[{datetime.now().strftime('%m-%d-%Y %H:%M:%S')}] - [{self.task_number + 1}] - [{script_name}] - {text}",
                'yellow'))

        if status == "S":
            print(
                bcolors.OK + f"[{datetime.now().strftime('%m-%d-%Y %H:%M:%S')}] - [{self.task_number + 1}] - [{script_name}] - " + bcolors.OKMSG + f"{text}" + bcolors.ENDC)

        if status == "F":
            print(
                bcolors.ERR + f"[{datetime.now().strftime('%m-%d-%Y %H:%M:%S')}] - [{self.task_number + 1}] - [{script_name}] - " + bcolors.ERRMSG + f"{text}" + bcolors.ENDC)

    def captcha(self):
        s = requests.session()

        self.log("Collecting captcha token...", "p")
        capMonsterApiKey = self.capMonster_api_key
        createTaskUrl = "https://api.capmonster.cloud/createTask"
        createTaskPayload = {
            "clientKey": capMonsterApiKey,
            "task":
                {
                    "type": "NoCaptchaTaskProxyless",
                    "websiteURL": self.fooji_url,
                    "websiteKey": self.recaptchaSiteKey
                }
        }
        createTask = s.post(createTaskUrl, json=createTaskPayload)
        taskId = createTask.json()["taskId"]

        getGRecapUrl = "https://api.capmonster.cloud/getTaskResult"
        getGRecapPayload = {
            "clientKey": capMonsterApiKey,
            "taskId": taskId
        }

        self.log("Waiting on captcha response...", "d")
        while True:
            time.sleep(2)
            getGRecap = s.post(getGRecapUrl, json=getGRecapPayload)
            captchaStatus = getGRecap.json()["status"]
            if captchaStatus == "processing":
                continue
            break
        self.log("Got response token.", "s")
        token = getGRecap.json()["solution"]["gRecaptchaResponse"]
        return token

    def handle(self, _request):

        try:
            json_response = _request.json()
        except JSONDecodeError:
            json_response = "None Found"

        if _request.status_code == 200 or _request.status_code == 201:
            return True
        elif _request.status_code == 403 or _request.status_code == 428 or _request.status_code == 418:
            self.log(f"Access Denied. (Code {_request.status_code})", "f")
        elif _request.status_code == 404:
            self.log(f"Failed to find page. (Code 404, Request URL: {_request.request.url}, Response: {json_response})",
                     "f")
        elif _request.status_code == 500:
            self.log(
                f"Internal Server Error. Request was done incorrectly. (Code: 500, Request URL: {_request.request.url}, Response: {json_response})",
                "f")
        else:
            response = f"Unknown error occurred. (Code: {_request.status_code}, Request URL: {_request.request.url}, Response: {json_response}"
            self.log(response, "f")

        exit(1)

    def collect_address_data(self):
        resultData = None

        self.log("Collecting address data...", "p")

        formatted_address = f"{self.address1} {self.city} {self.state}, {self.state} {self.postalCode}"

        # Collect address data
        placesGET = self.s.get(
            f"https://maps.googleapis.com/maps/api/geocode/json?address={formatted_address}=&key={self.google_api_key}")
        if placesGET.status_code != 200:
            self.log(f"Failed to request Places API. ({placesGET.text})", "F")
            exit(1)

        try:
            resultData = placesGET.json()["results"][0]
        except JSONDecodeError:
            self.log(f"Failed to collect result data from api. ({placesGET.text})", "F")
            exit(1)
        print(resultData)
        exit(1)
        return {
                  "note": "",
                  "label": "",
                  "city": "Wayland",
                  "state": "MA",
                  "zip": "01778",
                  "country": "US",
                  "latitude": 42.3646983,
                  "longitude": -71.3496622,
                  "place_id": "ChIJje7iNAiF44kRHD0bFE_znH8",
                  "address2": "",
                  "address1": "25 Michael Rd"
                }

    def collect_campaign_data(self):
        self.log("Collecting campaign data...", "p")

        collectCampaignDATA = {
            "URL": "https://front-end-api.fooji.com/v1/campaign",
            "PARAMS": {
                "campaign_key": self.campaign_key,
                "timestamp": int(datetime.now().timestamp()),
                "client": "microsite"
            },
            "HEADERS": {
                "host": "front-end-api.fooji.com",
                "origin": self.fooji_url,
                "referer": self.fooji_url + "/",
                "user-agent": self.user_agent
            }
        }
        collectCampaignGET = self.s.get(collectCampaignDATA["URL"], params=collectCampaignDATA["PARAMS"], headers=collectCampaignDATA["HEADERS"], proxies=self.proxy)
        self.handle(collectCampaignGET)
        if not collectCampaignGET.json()["success"]:
            self.log("Failed to get campaign information.", "F")

        self.periods = collectCampaignGET.json()["result"]["schedule"]["periods"]
        self.organizationId = collectCampaignGET.json()["result"]["organization_id"]
        self.has_ended = collectCampaignGET.json()["result"]["has_ended"]

    def valid_period(self):
        self.log("Looking for valid entry period...", "p")
        for period in self.periods:
            start = datetime.fromisoformat(period["starts_at"][:-1] + '+00:00').time()
            end = datetime.fromisoformat(period["ends_at"][:-1] + '+00:00').time()
            now = datetime.now().time()

            if start <= end:
                if not start <= now < end:
                    continue
                return f"{period['starts_at']}/{period['ends_at']}"
            else:  # over midnight e.g., 23:30-04:15
                if start <= now or now < end:
                    return f"{period['starts_at']}/{period['ends_at']}"

                continue

    def anonymous_start(self, period):
        self.log("Starting via anonymous entry...", "p")

        startDATA = {
            "URL": "https://front-end-api.fooji.com/v1/campaign/anonymous/start",
            "DATA": {
                "fingerprint": self.fingerprint,
                "workflow_key": self.campaign_key,
                "client": "microsite"
            },
            "HEADERS": {
                "host": "front-end-api.fooji.com",
                "origin": self.fooji_url,
                "referer": self.fooji_url + "/"
            }
        }
        startPOST = self.s.post(startDATA["URL"], json=startDATA["DATA"], headers=startDATA["HEADERS"], proxies=self.proxy)
        self.handle(startPOST)
        if not startPOST.json()["success"]:
            self.log("Failed to start entry into campaign.", "F")
            exit(1)

        self.log("Verifying start entry data...", "p")

        verifyDATA = {
            "URL": "https://auth-api.fooji.com/auth/anonymous",
            "DATA": {
                "fingerprint": self.fingerprint,
                "fingerprint_description": self.user_agent,
                "fooji_data": {
                    "workflow_key": self.campaign_key,
                    "organization_id": self.organizationId,
                    "campaign_user": {
                        "campaign_key": self.campaign_key,
                        "channel": "anonymous",
                        "identifier": self.fingerprint,
                        "user_key": f"{self.campaign_key}-anonymous-{self.fingerprint}"
                    },
                    "period": period
                },
                "language": "en",
                "client": "microsite"
            },
            "HEADERS": {
                "host": "auth-api.fooji.com",
                "origin": self.fooji_url,
                "referer": self.fooji_url + "/",
                "user-agent": self.user_agent
            }
        }
        verifyPOST = self.s.post(verifyDATA["URL"], json=verifyDATA["DATA"], headers=verifyDATA["HEADERS"], proxies=self.proxy)

    def Fooji(self):
        # self.collect_campaign_data()
        # while True:
        #     entry_period = self.valid_period()
        #     if entry_period:
        #         self.log("Valid entry period detected.", "s")
        #         break
        #     self.log("Not valid entry period", 'f')
        #     time.sleep(3)
        #
        # self.anonymous_start(entry_period)
        address_data = self.collect_address_data()


def start_tasks():
    log("Collecting JSON info...", "BOT STARTUP", "p")

    # Tasks
    with open("tasks.json", "r") as f:
        tasks_file = json.load(f)

    # Proxies
    with open("proxies.txt", "r") as f:
        proxies = [line.replace("\n", "") for line in f.readlines()]

    # Settings
    with open("settings.json", "r") as f:
        settings_file = json.load(f)

    log("Setting up thread lock...", "BOT STARTUP", "p")

    accountNum = 0
    proxyNum = 0

    task_count = tasks_file["task_count"]
    for taskNum in range(task_count):

        taskInstance = Task(
            campaign_key=tasks_file["campaign_key"],
            settings=settings_file,
            proxy=proxies[proxyNum]
        )
        taskInstance.task_number = taskNum
        taskInstance.s.mount('http://', adapter)
        taskInstance.s.mount('https://', adapter)

        # Proxy Setup

        while True:
            try:
                taskInstance.proxy = proxies[proxyNum]
                # taskInstance.proxy_config()
                break
            except IndexError:
                taskInstance.log("Not enough proxies for tasks. Reusing proxies...", "d")
                proxyNum = 0
                continue

        accountNum += 1
        proxyNum += 1
        log(f'Starting task...', taskInstance.task_number + 1, "p")
        threading.Thread(target=taskInstance.Fooji, args=()).start()


if __name__ == "__main__":
    start_tasks()
