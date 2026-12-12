import sqlite3
from datetime import datetime

DB_FILE = "/root/M4_final/events.db" #a valiable that holding the name of the file where all the data will live

def create_table():
    conn = sqlite3.connect(DB_FILE) #this opens (or creates, if it doesn't exist) the database file named in DB_FILE
    conn.execute("CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, time TEXT, type TEXT, detail TEXT)") # make table callled events with 4 columns, id, time, type, and detail
    conn.commit() # save the changes to the database
    conn.close() # close the connection to the database

def save_event(event_type, detail): #taking two input parameters, event_type and detail, which are expected to be strings
    conn = sqlite3.connect(DB_FILE) # open the database file
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S") # get the current date and time in a specific format
    conn.execute("INSERT INTO events (time, type, detail) VALUES (?, ?, ?)", (now, event_type, detail)) # insert a new row into the events table with the current time, event type, and detail
    conn.commit() # save the changes to the database
    conn.close() # close the connection to the database

def get_events(limit): # taking one input parameter, limit, which is expected to be an integer, "how many events to retrieve from the database like the last 10 events"
    conn = sqlite3.connect(DB_FILE) # open the database file
    conn.row_factory = sqlite3.Row # set the row factory to sqlite3.Row to access columns by name
    rows = conn.execute("SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,)).fetchall() # execute a query to select all rows from the events table, ordered by id in descending order, and limit the number of rows returned) (newst first)
    conn.close()
    return rows # return the rows retrieved from the database

'''
TESTING THE DATABASE FUNCTIONS
create_table()
save_event("test", "it worked") 
for row in get_events(10): # retrieve the last 10 events from the database and print them to the console
    print(row["id"], row["time"], row["type"], row["detail"])
'''
