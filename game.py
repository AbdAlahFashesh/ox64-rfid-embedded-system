import time 
import db
import random
from mfrc522 import Pin, RC522

db.create_reaction_table() # Create the players and scores tables in the database if they don't exist

led = Pin(24, "out") # Initialize the LED pin (GPIO 24) as an output
button = Pin(28, "in", pull_up=True) # Initialize the button pin (GPIO 28) as an input with a pull-up resistor. reads 1 when not pressed, 0 when pressed
reader = RC522() # Initialize the RFID reader

def wait_for_player():
    print("scan your card to play...")
    uid = None
    while uid is None:
        uid = reader.read_uid() # Read the UID from the RFID reader
        time.sleep(0.2) #loop will keep running until a card is scanned, with a short delay to avoid excessive CPU usage

    uid_text = ":".join("%02x" % b for b in uid) # Convert the UID bytes to a hexadecimal string
    name = db.get_player_name(uid_text) # Retrieve the player's name from the database using the UID if it exists and if not it will return None

    if name is None:
        name = input("New card! Enter your name: ") # Prompt the user to enter their name if the card is new
        db.register_player(uid_text, name) # Register the new player in the database
        print("Welcome, " + name + "!")
    else:
        print("Welcome back, " + name + "!")
    return uid_text, name # Return the player's UID and name and it returns to the main loop where it will call the play_round function with the uid and name as arguments

def play_round(uid, name):
    print("Get ready...")
    led.off() # Turn off the LED to indicate the start of the round
    delay = random.uniform(2, 5) # Generate a random delay between 2 and 5 seconds
    time.sleep(delay) # Wait for the random delay

    led.on() # Turn on the LED to signal the player to react
    start_time = time.monotonic() # Record the start time of the reaction. monotonic() returns the value (in fractional seconds).

    while button.value() == 1: # Wait for the player to press the button (value 0 indicates pressed)(1 means not pressed)
        pass

    end_time = time.monotonic() # Record the end time of the reaction
    led.off()
    reaction_time = int((end_time - start_time) * 1000) # Calculate the reaction time in milliseconds
    print(name + " reacted in " + str(reaction_time) + " ms")

    db.save_score(uid, reaction_time) # Save the player's reaction time to the database

try:
    while True:
        uid, name = wait_for_player() # Wait for a player to scan their card and get their UID and name
        play_round(uid, name) # Start a round of the game for the player with the given UID and name
        print("------")
        time.sleep(1) 
except KeyboardInterrupt:
    led.off()
    print("Goodbye!")
    
