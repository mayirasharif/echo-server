import socket
import threading

# Create the Socket.
server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)



# Bind the socket to a Host and Port.
HOST = '127.0.0.1'
PORT = 8888
server_socket.bind((HOST, PORT))

# log events
def log_server_event(event):
    print(f"[Server] {event}\nVC = {server_clock.clock}")

# Server Clock.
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

server_clock = VectorClock(0)
clock_lock = threading.Lock()
# Listen for multiple clients.
server_socket.listen()

# (Project 3) - Limit to 3 clients. 
client_slots = [False, False, False]
client_ids_lock = threading.Lock()

# Our echo client function
def echo_to_client(client, addr):
    while True:
        # Echo message
        echo = client.recv(1024).decode()

        # Break if client disconnects (empty response)
        if echo == '':
            break

        # Print message
        print(f"{addr} says: {echo}")
        
        # Send message to client.
        client.send(echo.encode())
    client.close()

# Our RPC logic
def rpc_to_client(client, addr, client_id):
    # server clock ticks
    buffer = b''
    try:
        while True:
            data = client.recv(1024)
            if not data:
                break
            buffer += data

            while b'\n' in buffer:
                raw, buffer = buffer.split(b'\n', 1)
                try:
                    # add clock
                    procedure, a_text, b_text, received_clock = unmarshal(raw.decode("utf-8"))
                    with clock_lock:
                        server_clock.receive(received_clock)
                        log_server_event(f"RECEIVE from Client {client_id}")

                    if procedure not in procedures or procedures[procedure] is None:
                        raise ValueError("Procedure not supported")

                    try:
                        a = int(a_text)
                        b = int(b_text)
                    except ValueError:
                        raise ValueError("Invalid arguments")
                    

        
                    result = procedures[procedure](a, b)

                    with clock_lock:
                        server_clock.tick()
                        clock_text = ":".join(str(value) for value in server_clock.clock)
                        log_server_event(f"SEND response {result}")

                    response = f"COMPLETE,{result},{clock_text}\n"

                except (ValueError, UnicodeDecodeError) as exc:
                    with clock_lock:
                        server_clock.tick()
                        clock_text = ":".join(str(value) for value in server_clock.clock)
                        log_server_event(f"SEND error {exc}")
                    response = f"ERR,{str(exc).replace(',',';')},{clock_text}\n"
                client.sendall(response.encode("utf-8"))
    finally:
        client.close()
        with client_ids_lock:
            client_slots[client_id - 1] = False # free the slot            




# Our four functions
def ADD(a, b):
    return a + b

def SUBTRACT(a, b):
    return a - b

def MULTIPLY(a, b):
    return a * b

def MAX(a, b):
    return max(a, b)



# Function dictionary

procedures = {
    'ADD': ADD, 
    'SUBTRACT': SUBTRACT,
    'MULTIPLY': MULTIPLY,
    'MAX': MAX,
    'LOCAL_EVENT': None,
    'SHOW_CLOCK': None,
    'EXPORT_CLOCK': None,
    'IMPORT_CLOCK': None,
    'COMPARE_CLOCK': None
}

# Parameter Marshaling / Unmarshaling


# Unmarshal an incoming request from a client.
def unmarshal(msg):
    parts = msg.strip().split(",", 3)
    if len(parts) != 4:
        raise ValueError("Message does not contain all parameters")

    procedure, a_text, b_text, clock_text = parts
    # Check clock is valid, also a, b
    try:
        clock = [int(value) for value in clock_text.split(":")]
    except ValueError:
        raise ValueError("Invalid clock")

    if len(clock) != 4 or any(value < 0 for value in clock):
        raise ValueError("Clock needs components >= 0")

    return procedure, a_text, b_text, clock

# Continuous While Loop for continuous listening.
while True:

    # Accept client connection.
    client, addr = server_socket.accept()

    # Finding an ID for our new client.
    client_id = None
    with client_ids_lock:
        for index in range(3):
            if not client_slots[index]:
                client_slots[index] = True
                client_id = index + 1
                break
    # Full client list, then close
    if client_id is None:
        client.sendall(b"BUSY\n")
        client.close()
        continue

    client.sendall(f"{client_id}\n".encode("utf-8"))
    t = threading.Thread(target=rpc_to_client, args=(client, addr, client_id))
    t.start()
    


