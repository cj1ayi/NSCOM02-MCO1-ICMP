from socket import *
import os
import sys
import struct
import time
import select
import binascii
import requests # for bonus!!

## every instance of geo_lookup in this code is for the bonus :3

ICMP_ECHO_REQUEST = 8
MAX_HOPS = 30
TIMEOUT = 2.0
TRIES = 2
# The packet that we shall send to each router along the path is the ICMP echo
# request packet, which is exactly what we had used in the ICMP ping exercise.
# We shall use the same packet that we built in the Ping exercise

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


def build_packet():
    # In the sendOnePing() method of the ICMP Ping exercise, firstly the header of our
    # packet to be sent was made, secondly the checksum was appended to the header and
    # then finally the complete packet was sent to the destination.

    # Make the header in a similar way to the ping exercise.
    myChecksum = 0
    myID = os.getpid() & 0xFFFF
    mySeqNumber = 1

    header = struct.pack("bbHHh", ICMP_ECHO_REQUEST, 0, myChecksum, myID, mySeqNumber)
    data = struct.pack("d", time.time())

    # Append checksum to the header.
    myChecksum = checksum(header + data)

    if sys.platform == 'darwin':
        myChecksum = htons(myChecksum) & 0xffff
    else:
        myChecksum = htons(myChecksum)

    header = struct.pack("bbHHh", ICMP_ECHO_REQUEST, 0, myChecksum, myID, mySeqNumber)

    # Don't send the packet yet, just return the final packet in this function.
    # So the function ending should look like this
    packet = header + data
    return packet


def get_route(hostname):
    for ttl in range(1, MAX_HOPS):
        for tries in range(TRIES):
            timeLeft = TIMEOUT  # reset per attempt, not once for the whole run
            destAddr = gethostbyname(hostname)
            #Fill in start
            # Make a raw socket named mySocket
            icmp = getprotobyname("icmp")
            mySocket = socket(AF_INET, SOCK_RAW, icmp)
            #Fill in end
            mySocket.setsockopt(IPPROTO_IP, IP_TTL, struct.pack('I', ttl))
            mySocket.settimeout(TIMEOUT)
            try:
                d = build_packet()
                mySocket.sendto(d, (hostname, 0))
                t = time.time()
                startedSelect = time.time()
                whatReady = select.select([mySocket], [], [], timeLeft)
                howLongInSelect = (time.time() - startedSelect)

                if whatReady[0] == []:  # Timeout
                    print(" * * * Request timed out.")
                    continue
                recvPacket, addr = mySocket.recvfrom(1024)
                timeReceived = time.time()
                timeLeft = timeLeft - howLongInSelect

                if timeLeft <= 0:
                    print(" * * * Request timed out.")

            except timeout:
                continue

            else:
                #Fill in start
                #Fetch the icmp type from the IP packet
                icmpHeader = recvPacket[20:28]
                types, code, chksum, packetID, sequence = struct.unpack("bbHHh", icmpHeader)
                #Fill in end
                if types == 11:
                    bytes = struct.calcsize("d")
                    timeSent = struct.unpack("d", recvPacket[28:28 + bytes])[0]
                    geo = get_geo(addr[0])
                    time.sleep(1.5)  # stay under ip-api.com's 45 req/min free-tier limit
                    print(" %d rtt=%.0f ms %s %s" % (ttl, (timeReceived - t) * 1000, addr[0], geo))

                elif types == 3:
                    bytes = struct.calcsize("d")
                    timeSent = struct.unpack("d", recvPacket[28:28 + bytes])[0]
                    geo = get_geo(addr[0])
                    time.sleep(1.5)
                    print(" %d rtt=%.0f ms %s %s" % (ttl, (timeReceived - t) * 1000, addr[0], geo))

                elif types == 0:
                    bytes = struct.calcsize("d")
                    timeSent = struct.unpack("d", recvPacket[28:28 + bytes])[0]
                    geo = get_geo(addr[0])
                    time.sleep(1.5)
                    print(" %d rtt=%.0f ms %s %s" % (ttl, (timeReceived - timeSent) * 1000, addr[0], geo))

                    return

                else:
                    print("error")

                break

            finally:
                mySocket.close()

def get_geo(ip):
    # BONUS: IP geolocation lookup via ip-api.com
    try:
        url = f"http://ip-api.com/json/{ip}?fields=status,city,regionName,country,isp"
        response = requests.get(url, timeout=2)
        data = response.json()
        if data.get("status") == "success":
            city = data.get("city") or "N/A"
            region = data.get("regionName") or "N/A"
            country = data.get("country") or "N/A"
            isp = data.get("isp") or "N/A"
            return f"[{city}, {region}, {country} | {isp}]"
        else:
            return "[private/unroutable IP]"
    except Exception:
        return "[geo lookup failed]"

get_route("google.com")