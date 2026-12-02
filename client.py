import socket

client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
client.connect(('127.0.0.1', 8888))

class VectorClock():
    def __init__(self, process_id):
        self.process_id = process_id
        self.clock = [0, 0, 0, 0]

    def tick(self):
        self.clock[self.process_id] += 1

    def receive(self, msg_clock):
        if len(msg_clock) != 4:
            raise ValueError("Vector clock must have four components")

        # update the clock
        self.clock = [max(own, recieved) for own, recieved in zip(self.clock, msg_clock)]
        self.tick()


def log_client_event(clock, event):
    print(f"[Client {clock.process_id}] {event}\nVC = {clock.clock}")




reader = client.makefile("r", encoding="utf-8")
assigned_id = reader.readline().strip()
if assigned_id == "BUSY":
    print("Server is full; try again later.")
    reader.close()
    client.close()
    raise SystemExit
client_id = int(assigned_id)
client_clock = VectorClock(client_id)

# Parameter Marshaling / Unmarshaling
def marshal(msg):
    return msg.strip() + "\n"

def unmarshal(msg):
    parts = msg.strip().split(",", 2)
    if len(parts) != 3 or parts[0] not in ("COMPLETE", "ERR"):
        raise ValueError("Invalid server response")

    status, value, clock_text = parts
    # convert clock text
    clock = [int(component) for component in clock_text.split(":")]
    return status, value, clock

# Local Functions

## helper funcinots
def parse_clock(text):
    try:
        clock = [int(value) for value in text.strip().split(":")]
    except ValueError:
        raise ValueError("Enter four integers separated by colons, like 1:2:0:0")

    if len(clock) != 4 or any(value < 0 for value in clock):
        raise ValueError("A clock must contain four non-negative integers")
    return clock

# Compare function
def COMPARE_CLOCK(a, b):
    # Returns the earliest report based on [k]

    # Returns equal timestamps
    if a == b:
        return "equal"

    if all(x <= y for x, y in zip(a, b)):
        return "A_BEFORE_B"
    if all(y <= x for x, y in zip(a, b)):
        return "B_BEFORE_A"

    return "Concurrent"

def IMPORT_CLOCK(clock, timestamp_text):
    clock.receive(parse_clock(timestamp_text)) # tick
    log_client_event(clock, "RECEIVE imported clock")
    return clock.clock.copy()


# User input loop

while True:

    procedure = input("Enter operation (Press enter to quit):").strip().upper()
    if not procedure:
        break

    if procedure == "LOCAL_EVENT":
        client_clock.tick()
        print("Clock:", client_clock.clock)
        log_client_event(client_clock, "LOCAL_EVENT")
        continue

    if procedure == "SHOW_CLOCK":
        print("Clock:", client_clock.clock)
        continue

    if procedure == "EXPORT_CLOCK":
        client_clock.tick()
        log_client_event(client_clock, "SEND exported clock")
        print("Copy this clock:", ":".join(map(str, client_clock.clock)))
        continue

    if procedure == "COMPARE_CLOCK":
        try:
            a_clock = parse_clock(input("Enter timestamp A: "))
            b_clock = parse_clock(input("Enter timestamp B: "))
            res = COMPARE_CLOCK(a_clock, b_clock)
            print(res)
            continue
        except ValueError as exc:
            print(f"Invalid clock: {exc}")
            continue

    if procedure == "IMPORT_CLOCK":
        try:
            timestamp_text = input("Enter timestamp to import: ")
            updated_clock = IMPORT_CLOCK(client_clock, timestamp_text)
            print("Updated clock", updated_clock)
        except ValueError as exc:
            print(f"Invalid clock: {exc}")
        continue

    if procedure == "":
        break
    a = input("Enter first integer (Press enter to quit):")
    if a == "":
        break
    b = input("Enter second integer (Press enter to quit):")
    if b == "":
        break

    client_clock.tick()
    clock_text = ":".join(str(value) for value in client_clock.clock)
    response = f"{procedure},{a},{b}, {clock_text}"
    log_client_event(client_clock, f"SEND {procedure}({a},{b})")

    
    client.sendall(marshal(response).encode("utf-8"))
    server_letter = reader.readline()

    if not server_letter:
        print("Server disconnect")
        break

    try:
        status, value, recieved_clock = unmarshal(server_letter)
        client_clock.receive(recieved_clock)
        event = f"RECEIVE response {value}" if status == "COMPLETE" else f"RECEIVE error {value}"
        log_client_event(client_clock, event)
    except ValueError as exc:
        print(f"Client failure: {exc}")
        continue
    if status == "COMPLETE":
        print(f"Result from server: {value}")
    else:
        print(f"Server error: {value}")
    

reader.close()
client.close()
