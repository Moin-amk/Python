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
    
        DATA.append(full_data[0:32])

        # DATA.append(full_data[0:16])
        # DATA.append(full_data[16:32])
        
    ##START ADDRESS RECORD
    if i[1][7:9] == '04':
        StartFILE_ADDRESS = i[1][3:7]
        BASE_ADDRESS = i[1][9:13]


DATA_8bit = []  

with open('output.txt', 'w') as f:
    # f.write("ADD BYTE : \n")
    # for addr in DATA_address:
    #     for i in range(0, len(addr), 2):
    #         byte = addr[i:i+2]
    #         DATA_8bit.append(byte)
    #         f.write(f" {byte}")
    #     f.write("\n")
    f.write("DATA : \n")
    for data in DATA:
        for i in range(0, len(data), 2):
            byte = data[i:i+2]
            DATA_8bit.append(byte)
            f.write(f" {byte}")
        f.write("\n")
