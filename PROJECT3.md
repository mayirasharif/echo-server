# Distributed RPC System

## How do I run the project?

1. Make sure you have Python3 installed. 
2. Ensure that the ports used are accessible on your machine.
3. Run `python3 server.py` to begin the server listening process.
4. For each client, open a terminal window and run `python3 client.py`
5. Congrats! You have a TCP server serving multiple clients.

6. For RPC - You are able to open multiple clients talking to one server in order to run basic commands like ADD, SUBTRACT, MULTIPLY, and MAX!

## Where is the source code?
The source code is within the `server.py` and `client.py` files.

## How do vector clocks and RPC messages work?
Vector clocks work by keeping track of time for a client or server. Clocks have four components - each representing either a client or the server, and in this case, we have 3 clients and one server. Whenever a client takes an action on its behalf, such as receiving a message, sending a message, or starting a LOCAL_EVENT, its respective component is incremented by 1. RPC messages work by having clients request for the results of procedures hosted on servers - like in this case, mathematical operations. The solutions of these operations are then handed back to the client in response format.

## How is the server clock synchronized?
**Answer:**  
It is synchronized by starting at 0 but also through the threading.Lock functionality which stops updates from the server clock. Concurrent client threads are prevented from being able to update server at same time. Server clock ticks when getting requests and receiving responses.

## What do the outputs show about causality and concurrency?
**Answer:**  
Looking at test 3.3, we see both Clients 1 and 2 are concurrent since neither clock is greater than or equal to the other in all apsects, so we cannot predict causality. This is not the same in 3.4, where when running COMPARE_CLOCK we see Client 1's 0:2:0:0 be lower in every value compared to Client 2's 0:2:2:0, thus resulting in Client 1 (or A) occuring before B (Client 2).
