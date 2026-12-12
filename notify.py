import configparser #for reading configuration files

config = configparser.ConfigParser() #creates a new empty config reader object stored in the variable config
config.read('config.ini') #reads the configuration file

TOKEN = config.get('telegram', 'token') #retrieves the Telegram bot token from the configuration
CHAT_ID = config.get('telegram', 'chat_id') #retrieves the Telegram chat ID from the configuration
THRESHOLD = int(config.get('trigger', 'threshold_ms')) #retrieves the trigger threshold from the configuration and converts it to an integer

'''
print("Token loaded:", TOKEN[:10] + "...")
print("Chat ID:", CHAT_ID)
print("Threshold:", THRESHOLD, "ms")
'''
import urllib.request #for sending HTTP requests
import urllib.parse #for encoding URL parameters
import ssl #for handling SSL certificates
'''
def send_telegram(text):
    url = "https://api.telegram.org/bot" + TOKEN + "/sendMessage" #constructs the Telegram API URL for sending messages, /sendMessage is the specific action to send a message
    data = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": text}).encode() #encodes the chat ID and message text as URL parameters, converts that dictionary into the specific text format web requests expect
    #.encode() converts the encoded parameters into bytes, which is the format required for sending in an HTTP request
    urllib.request.urlopen(url, data=data) #sends the HTTP request to the Telegram API with the encoded parameters
'''
def send_telegram(text):
    url = "https://api.telegram.org/bot" + TOKEN + "/sendMessage"
    data = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": text}).encode()
    context = ssl._create_unverified_context()
    urllib.request.urlopen(url, data=data, context=context)
'''
send_telegram("Test message from my Ox64 project!")
print("Sent!")
'''

import db
import db_m4

def check_for_fast_reaction():
    row = db.get_recent_scores(1)
    if not row:
        return

    latest = row[0]
    if latest['ms'] < THRESHOLD:
        message = latest["uid"] + " reacted in " + str(latest["ms"]) + " ms - that's fast!"
        send_telegram(message)
        db_m4.save_event("notification", message)
        print("Notification sent:", message)

import time 

last_seen_id = 0 # Track the ID of the last seen score
def watch_loop():
    global last_seen_id #tells Python that the function will be using the global variable last_seen_id, not a local one
    print("watching for the fast reaction...")
    while True:
        rows = db.get_recent_scores(1)
        if rows:
            latest = rows[0]
            if latest["id"] != last_seen_id:
                last_seen_id = latest["id"]
                if latest["ms"] < THRESHOLD:
                    message = latest["uid"] + " reacted in " + str(latest["ms"]) + " ms - that's fast!"
                    send_telegram(message)
                    db_m4.save_event("notification", message)
                    print("Notification sent:", message)
        time.sleep(1)
watch_loop()