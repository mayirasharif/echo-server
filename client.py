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

client_clock = VectorClock(1)




reader = client.makefile("r", encoding="utf-8")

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

# User input loop

while True:

    procedure = input("Enter operation (Press enter to quit):").upper()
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
    response = f"{procedure},{a},{b}, {clock.text}"

    
    client.sendall(marshal(response).encode("utf-8"))
    server_letter = reader.readline()

    if not server_letter:
        print("Server disconnect")
        break

    try:
        status, value, recieved_clock = unmarshal(server_letter)
        client_clock.receive(recieved_clock)
    except ValueError as exc:
        print(f"Client failure: {exc}")
        continue
    if status == "COMPLETE":
        print(f"Result from server: {value}")
    else:
        print(f"Server error: {value}")
    

reader.close()
client.close()
