def Waite_M():
    while(input("Press Enter to continue to the next step...") == ""):
        break

records = []
with open('LED_BLANKer.hex', 'r') as file:
    for line_num, line in enumerate(file, 1):
        line = line.strip()
        if line.startswith(':'):
            records.append((line_num, line))

numberByte = []
DATA = []
DATA_address = []
CheckSum = []
ENDFILE_ADDRESS = 0
StartFILE_ADDRESS = 0
BASE_ADDRESS = 0

for i in records:

    CheckSum.append(i[1][-2:])
    ##end file record
    if i[1][7:9] == '01':
        ENDFILE_ADDRESS = i[1][3:7]
    ##DATA RECORD
    if i[1][7:9] == '00':
        numberByte.append(i[1][1:3])
        byte_count = int(i[1][1:3], 16)
        DATA_address.append(i[1][3:7])

        data_start = 9
        data_end = data_start + (byte_count * 2)
        full_data = i[1][data_start:data_end]    
    
        # DATA.append(full_data[0:32])

        DATA.append(full_data[0:16])
        DATA.append(full_data[16:32])
        
    ##START ADDRESS RECORD
    if i[1][7:9] == '04':
        StartFILE_ADDRESS = i[1][3:7]
        BASE_ADDRESS = i[1][9:13]


DATA_8bit = []  

with open('output.txt', 'w') as f:
    f.write("DATA : " + '\n')
    for i in DATA:
        f.write(str(i) + '\n')  


import serial
import time

# serial.port = 'COM8' 
# serial.baudrate = 115200
# serial.timeout = 0.1
# ser = serial.Serial(serial.port, serial.baudrate, timeout=serial.timeout)

time.sleep(2)  

def send_command(command):
    # pass
    # ser.write((command + '\r').encode())
    # time.sleep(1)  # Wait for the command to be processed
    # response = ser.readline().decode().strip()
    return response
def send_command_DATA(command,answer = "R0106c510080a79000000000000"):
    # pass
    ser.write((command + '\r').encode())
    # time.sleep(1)  # Wait for the command to be processed
    response = ser.readline().decode().strip()
    while response != answer:
        response = ser.readline().decode().strip()
    return response

ID_COMMAND  =   "01D90210"
ID_HEADER   =   "01D90220"
ID_APPINFO  =   "01D90240"
ID_DATA     =   "01D90230"
ID_RESPONSE =   "0106C510"

ACK  =  "0X79"
NACK =  "0X1F"
Eof  =  "0X1A"

HEADER_LEN =           "06"
COMMAND_Erase_LEN =    "03"
COMMAND_LEN =          "01"
DATA_len    =          "08"

# BASE_ADDRESS     = "080E"
# RECORDER_ADDRESS = "0000"
# RECORDER_Length  = "08"
# CHECKSUM         = "10"

COMMAND_Erase  = "00"
COMMAND_RUN  = "00"
COMMAND_ReadALL = "06"
START_ADDRESS =  "080E"

# DATA1 = "1234567812345678"
# DATA2 = "8765432187654321"
# DATA3 = "1234567812345678"
# DATA4 = "1111111111111111"

m = ["T01D90230081122334455667788"]

def createDATA(_DATA):
    ##DATA_1
    m = ["T01D90230081122334455667788"]
    m[0] = 'T'
    m[1:9]   = ID_DATA[0:8]             ## ID_DATA
    m[9:11]  = DATA_len[0:2]            ## DATA_len
    m[11:27] = _DATA                    ## DATA
    Send_COMMAND_DATA  = ""
    for j in m[0:27]:
        Send_COMMAND_DATA += j
    response = send_command(Send_COMMAND_DATA)
    print(f"Sent: {Send_COMMAND_DATA}, Received: {response}")
    # time.sleep(1)
    ##DATA_1 

def createHEADER(BASE_ADDRESS, RECORDER_ADDRESS, RECORDER_Length, CHECKSUM):
    ##HEADER
    m = ["T01D9022006080E00000810"]
    m[0] = 'T'
    m[1:9]   = ID_HEADER[0:8]              ## ID_COMMAND
    m[9:11]  = HEADER_LEN[0:2]       ## COMMAND_len
    m[11:15] = BASE_ADDRESS[0:4]     ## BASE_ADDRESS
    m[15:19] = RECORDER_ADDRESS[0:4] ## RECORDER_ADDRESS
    m[19:21] = RECORDER_Length[0:2]  ## RECORDER_Length
    m[21:23] = CHECKSUM[0:2]         ## CHECKSUM
    Send_HEADER  = ""
    for j in m[0:23]:
        Send_HEADER += j
    response = send_command(Send_HEADER)
    print(f"Sent: {Send_HEADER}, Received: {response}")
    # time.sleep(1) 
    ##HEADER 

def createEraseCOMMAND_ADDRESS(START_ADDRESS):
    ##Erase COMMAND
    m = ["T01D902100100080E"]
    m[0] = 'T'
    m[1:9]   = ID_COMMAND[0:8]          ## ID_COMMAND
    m[9:11]  = COMMAND_Erase_LEN[0:2]   ## COMMAND_len
    m[11:13] = COMMAND_Erase            ## COMMAND
    m[13:17] = START_ADDRESS[0:4]       ## RECORDER_ADDRESS
    Send_COMMAND_Erase  = ""
    for j in m[0:17]:
        Send_COMMAND_Erase += j
    response = send_command(Send_COMMAND_Erase)
    print(f"Sent: {Send_COMMAND_Erase}, Received: {response}")
    # time.sleep(2)
    ##Erase COMMAND

def createReadALLCOMMAND():
    ##ReadALL COMMAND
    m = ["T01D902100160"]
    m[0] = 'T'
    m[1:9]   = ID_COMMAND[0:8]          ## ID_COMMAND
    m[9:11]  = COMMAND_LEN[0:2]         ## COMMAND_len
    m[11:13] = COMMAND_ReadALL          ## COMMAND
    Send_COMMAND_Erase  = ""
    for j in m[0:13]:
        Send_COMMAND_Erase += j
    response = send_command(Send_COMMAND_Erase)
    print(f"Sent: {Send_COMMAND_Erase}, Received: {response}")
    # time.sleep(2)
    ##ReadALL COMMAND

def createEraseCOMMAND(COMMAND):
    ##Erase COMMAND
    m = ["T01D902100100080E"]
    m[0] = 'T'
    m[1:9]   = ID_COMMAND[0:8]          ## ID_COMMAND
    m[9:11]  = COMMAND_Erase_LEN[0:2]   ## COMMAND_len
    m[11:13] = COMMAND                  ## COMMAND
    m[13:17] = START_ADDRESS[0:4]       ## RECORDER_ADDRESS
    Send_COMMAND_Erase  = ""
    for j in m[0:17]:
        Send_COMMAND_Erase += j
    response = send_command(Send_COMMAND_Erase)
    print(f"Sent: {Send_COMMAND_Erase}, Received: {response}")
    # time.sleep(2)
    ##Erase COMMAND


if __name__ == "__main__":
    #                    #Header                         #COMMAND Erase                     #ReadALL                      #WriteData                     #WriteData                    #ReadALL
    # commands = ["T01D90220080E08000008000000","T01D90210080000000000000000","T01D90210080600000000000000","T01D90230081122334455667788","T01D90230081122334455667788","T01D90210080600000000000000"]
    m = ["T01D90230081122334455667788"]

    BASE_ADDRESS     = "0801"
    print("Starting transmission sequence...")
    print("1. Sending HEADER")
    createHEADER(BASE_ADDRESS, "0000", "08", "10")
    Waite_M()
    createEraseCOMMAND_ADDRESS(START_ADDRESS)
    Waite_M()
    createReadALLCOMMAND()
    Waite_M()

    print("4. Sending DATA packets : ")
    print(len(DATA_address))
    for i in range(len(DATA_address)):
        print(i)
        createHEADER(BASE_ADDRESS,DATA_address[i],numberByte[i],CheckSum[i])
        createDATA(DATA[i])
        i=i+1
        createDATA(DATA[i])

    Waite_M()
    createReadALLCOMMAND()
    # ser.close()