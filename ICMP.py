from socket import *
import os
import sys
import struct
import time
import select
import binascii

ICMP_ECHO_REQUEST = 8

def checksum(source_bytes):
    csum = 0
    countTo = (len(source_bytes) // 2) * 2
    count = 0
    while count < countTo:
        thisVal = source_bytes[count+1] * 256 + source_bytes[count]
        csum = csum + thisVal
        csum = csum & 0xffffffff
        count = count + 2
    if countTo < len(source_bytes):
        csum = csum + source_bytes[len(source_bytes) - 1]
        csum = csum & 0xffffffff
    csum = (csum >> 16) + (csum & 0xffff)
    csum = csum + (csum >> 16)
    answer = ~csum
    answer = answer & 0xffff
    answer = answer >> 8 | (answer << 8 & 0xff00)
    return answer

# dict for easier error parsing
{
    "status": "ok",
    "rtt": 23.4,
    "sequence": 1,
    "icmp_type": 0,
    "icmp_code": 0,
    "message": None
}

UNREACHABLE_CODES = {
    0: "Destination Network Unreachable",
    1: "Destination Host Unreachable",
    2: "Destination Protocol Unreachable",
    3: "Destination Port Unreachable",
    4: "Fragmentation Needed",
    5: "Source Route Failed",
}

TIME_EXCEEDED_CODES = {
    0: "TTL Expired in Transit",
    1: "Fragment Reassembly Time Exceeded",
}

    
def receiveOnePing(mySocket, ID, timeout, destAddr):
    timeLeft = timeout
    result = {"status": None, "rtt": None, "sequence": None, "icmp_type": None, "icmp_code": None, "message": None}
    while 1:
        startedSelect = time.time()
        whatReady = select.select([mySocket], [], [], timeLeft)
        howLongInSelect = (time.time() - startedSelect)
        if whatReady[0] == []: # Timeout
            result["status"] = "timeout"
            result["message"] = "Request timed out."
            return result
        timeReceived = time.time()
        recPacket, addr = mySocket.recvfrom(1024)
        #Fill in start

        #Fetch the ICMP header from the IP packet
        icmpHeader = recPacket[20:28]
        icmpType, code, recvchecksum, packetID, sequence = struct.unpack("bbHHh", icmpHeader)
        timeSent = struct.unpack("d", recPacket[28:36])[0]
        rtt = (timeReceived - timeSent) * 1000 
        
        #Fill in end
        if icmpType == 0 and packetID == ID:
            result["status"] = "ok"
            result["rtt"] = rtt
            result["sequence"] = sequence
            result["icmp_type"] = icmpType
            result["icmp_code"] = code
            return result
        elif icmpType == 3:
            result["status"] = "error"
            result["icmp_type"] = icmpType
            result["icmp_code"] = code
            result["message"] = UNREACHABLE_CODES.get(code, f"Destination Unreachable (code {code})")
            return result
        elif icmpType == 11:
            result["status"] = "error"
            result["icmp_type"] = icmpType
            result["icmp_code"] = code
            result["message"] = TIME_EXCEEDED_CODES.get(code, f"Time Exceeded (code {code})")
            return result

        timeLeft = timeLeft - howLongInSelect
        if timeLeft <= 0:
            result["status"] = "timeout"
            result["message"] = "Request timed out."
            return result

def sendOnePing(mySocket, destAddr, ID):
    # Header is type (8), code (8), checksum (16), id (16), sequence (16)
    myChecksum = 0
    # Make a dummy header with a 0 checksum
    
    # struct -- Interpret strings as packed binary data
    header = struct.pack("bbHHh", ICMP_ECHO_REQUEST, 0, myChecksum, ID, 1)
    data = struct.pack("d", time.time())
    # Calculate the checksum on the data and the dummy header.
    myChecksum = checksum(header + data)


    # Get the right checksum, and put in the header
    if sys.platform == 'darwin':
        # Convert 16-bit integers from host to network byte order
        myChecksum = htons(myChecksum) & 0xffff
    else:
        myChecksum = htons(myChecksum)
    
    header = struct.pack("bbHHh", ICMP_ECHO_REQUEST, 0, myChecksum, ID, 1)
    packet = header + data
    mySocket.sendto(packet, (destAddr, 1)) # AF_INET address must be tuple, not str
    # Both LISTS and TUPLES consist of a number of objects
    # which can be referenced by their position number within the object.


def doOnePing(destAddr, timeout):
    icmp = getprotobyname("icmp")
    # SOCK_RAW is a powerful socket type. For more details: http://sockraw.org/papers/sock_raw
    
    #Fill in start
    
    #create socket
    mySocket = socket(AF_INET, SOCK_RAW, icmp)
    
    #Fill in end
   
    myID = os.getpid() & 0xFFFF # Return the current process i
   
    #fill in start
    
    #send a single ping using the socket, dst addr and id
    sendOnePing(mySocket, destAddr, myID)
    #add delay using timeout
    delay = receiveOnePing(mySocket, myID, timeout, destAddr)
    #close socket
    mySocket.close()
   
   #fill in end
    

    return delay

    
def ping(host, timeout=1):
    # timeout=1 means: if one second goes by without a reply from the server,
    # the client assumes that either the client's ping or the server's pong is lost
    
    dest = gethostbyname(host)
    print("pinging " + dest + " using python:")
    print("")
    
    rtts = []
    sent = 0
    lost = 0

    # send ping requests to a server separated by approximately one second
    try:
        while 1 :
            result = doOnePing(dest,timeout)
            sent += 1
            if result["status"] == "ok":
                rtts.append(result["rtt"])
                print(f"Seq={result['sequence']} RTT={result['rtt']:.2f} ms")
            else: 
                lost += 1 
                print(f"{result['message']}")
            time.sleep(1)
    except KeyboardInterrupt:
        pass

    # BONUS 1 - summary stats
    print("")
    print(f"--- {host} ping statistics ---")
    print(f"{sent} packets sent, {sent - lost} received, {(lost/sent)*100:.1f}% packet loss")
    if rtts:
        print(f"rtt min/avg/max = {min(rtts):.2f}/{sum(rtts)/len(rtts):.2f}/{max(rtts):.2f} ms")

if __name__ == "__main__":
    import sys  
    host = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
    ping(host)
