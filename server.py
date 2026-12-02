import socket
import threading

# Create the Socket.
server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)



# Bind the socket to a Host and Port.
HOST = '127.0.0.1'
PORT = 8888
server_socket.bind((HOST, PORT))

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
def rpc_to_client(client, addr, id):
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
                    procedure, a, b, received_clock = unmarshal(raw.decode("utf-8"))
                    with clock_lock:
                        server_clock.receive(received_clock)

        
                    result = procedures[procedure](a, b)

                    with clock_lock:
                        server_clock.tick()
                        clock_text = ":".join(str(value) for value in server_clock.clock)
                    response = f"COMPLETE,{result},{clock_text}\n"

                except (ValueError, UnicodeDecodeError) as exc:
                    with clock_lock:
                        server_clock.tick()
                        clock_text = ":".join(str(value) for value in server_clock.clock)
                    response = f"ERR,{str(exc).replace(',',';')},{clock_text}\n"
                client.sendall(response.encode("utf-8"))
    finally:
        client.close()
        with client_ids_lock:
            client_slots[id - 1] = False # free the slot            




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
def marshal(procedure, a, b):
    return f"{procedure},{a},{b},{clock}\n"

# Unmarshal an incoming request from a client.
def unmarshal(msg):
    parts = msg.strip().split(",", 3)
    if len(parts) != 4:
        raise ValueError("Message does not contain all parameters")

    procedure, a_text, b_text, clock_text = parts
    # Check clock is valid, also a, b
    try:
        a = int(a_text)
        b = int(b_text)
        clock = [int(value) for value in clock_text.split(":")]
    except ValueError:
        raise ValueError("Invalid args or clock")

    if len(clock) != 4:
        raise ValueError("Clock needs 4 components")
    if procedure not in procedures or procedures[procedure] is None:
        raise ValueError("Procedure not supported")

    return procedure, a, b, clock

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
    



# Project 3 - Vector Clock Logic

"""
Assume one server (process 0) and up to three simultaneously connected clients (processes 1–3). Use a 
four-element vector clock [v0,v1,v2,v3]. Each client maintains its own vector clock; the server maintains 
one vector clock shared by all of its client-handling threads. Initially, all components are zero. The vector 
clock is updated as follows:  

• For a local event at process i, increment its own component: VC[i] = VC[i] + 1. 

• Before sending a message, increment the sender’s component and attach the resulting vector 
clock to the message. 

• When receiving a message containing vector clock M, first set VC[k] = max(VC[k], M[k]) for every 
k. Then increment the receiver’s own component. 

"""

class VectorClock():
    def __init__(self, process_id):
        self.process_id = process_id
        self.clock = [0, 0, 0, 0]
