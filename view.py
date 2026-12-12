import sys
import db

if len(sys.argv) > 1:
    limit = int(sys.argv[1]) # Get the limit from the command line argument
else:
    limit = 10 # Default limit if no argument is provided

rows = db.get_events(limit) # Retrieve the last 'limit' events from the database
for row in rows:
    print(row["id"], row["time"], row["type"], row["detail"]) # Print the event details to the console

