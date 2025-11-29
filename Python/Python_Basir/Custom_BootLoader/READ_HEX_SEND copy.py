import struct
import serial
import time

# Configuration
hex_file_path = "LED_BLANKer.hex"
START_ADDRESS_AND_SECTOR = 0x08020000
DATA_CONVERT = []

serial.port = 'COM9' 
serial.baudrate = 115200
serial.timeout = 0.1
ser = serial.Serial(serial.port, serial.baudrate, timeout=serial.timeout)
time.sleep(2)


class IntelHexParser:
    def __init__(self):
        self.data_records = []
        self.extended_linear_address = 0
        self.extended_segment_address = 0
        self.start_linear_address = None
        self.start_segment_address = None
        
    def parse_hex_file(self, filename):
        """Parse Intel HEX file and extract all records"""
        with open(filename, 'r') as file:
            lines = file.readlines()
            
        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            
            if not line.startswith(':'):
                continue
                
            try:
                record = self._parse_record(line, line_num)
                if record:
                    self._process_record(record)
            except Exception as e:
                print(f"Error parsing line {line_num}: {e}")
                continue
                
    def _parse_record(self, line, line_num):
        """Parse a single HEX record line"""
        if len(line) < 11:
            raise ValueError("Line too short")
            
        start_code = line[0]
        if start_code != ':':
            raise ValueError("Invalid start code")
            
        byte_count = int(line[1:3], 16)
        address = int(line[3:7], 16)
        record_type = int(line[7:9], 16)
        
        if len(line) != 11 + byte_count * 2:
            raise ValueError("Invalid line length")
            
        data = bytes.fromhex(line[9:9 + byte_count * 2])
        
        checksum = int(line[9 + byte_count * 2:], 16)
        calculated_checksum = self._calculate_checksum(byte_count, address, record_type, data)
        
        if checksum != calculated_checksum:
            raise ValueError(f"Checksum mismatch: expected {checksum:02X}, got {calculated_checksum:02X}")
            
        return {
            'line_number': line_num,
            'byte_count': byte_count,
            'address': address,
            'record_type': record_type,
            'data': data,
            'checksum': checksum
        }
        
    def _calculate_checksum(self, byte_count, address, record_type, data):
        """Calculate checksum for HEX record"""
        checksum = byte_count + (address >> 8) + (address & 0xFF) + record_type
        checksum += sum(data)
        checksum = (~checksum + 1) & 0xFF
        return checksum
        
    def _process_record(self, record):
        """Process different types of HEX records"""
        record_type = record['record_type']
        
        if record_type == 0x00:
            self._process_data_record(record)
        elif record_type == 0x01:
            print("End Of File record found")
        elif record_type == 0x02:
            self._process_extended_segment_address(record)
        elif record_type == 0x03:
            self._process_start_segment_address(record)
        elif record_type == 0x04:
            self._process_extended_linear_address(record)
        elif record_type == 0x05:
            self._process_start_linear_address(record)
        else:
            print(f"Unknown record type: {record_type:02X}")
            
    def _process_data_record(self, record):
        """Process data record and store it"""
        full_address = self._get_full_address(record['address'])
        self.data_records.append({
            'address': full_address,
            'data': record['data'],
            'line_number': record['line_number']
        })
        
    def _process_extended_linear_address(self, record):
        """Process extended linear address record"""
        if len(record['data']) != 2:
            raise ValueError("Extended Linear Address record must have 2 data bytes")
        self.extended_linear_address = (record['data'][0] << 8 | record['data'][1]) << 16
        self.extended_segment_address = 0
        
    def _process_extended_segment_address(self, record):
        """Process extended segment address record"""
        if len(record['data']) != 2:
            raise ValueError("Extended Segment Address record must have 2 data bytes")
        self.extended_segment_address = (record['data'][0] << 8 | record['data'][1]) << 4
        self.extended_linear_address = 0
        
    def _process_start_linear_address(self, record):
        """Process start linear address record"""
        if len(record['data']) != 4:
            raise ValueError("Start Linear Address record must have 4 data bytes")
        self.start_linear_address = struct.unpack('>I', record['data'])[0]
        
    def _process_start_segment_address(self, record):
        """Process start segment address record"""
        if len(record['data']) != 4:
            raise ValueError("Start Segment Address record must have 4 data bytes")
        self.start_segment_address = struct.unpack('>I', record['data'])[0]
        
    def _get_full_address(self, offset):
        """Calculate full address based on extended addresses"""
        if self.extended_linear_address:
            return self.extended_linear_address + offset
        elif self.extended_segment_address:
            return self.extended_segment_address + offset
        else:
            return offset
            
    def get_memory_map(self):
        """Create memory map from all data records"""
        memory_map = {}
        for record in self.data_records:
            address = record['address']
            for i, byte in enumerate(record['data']):
                memory_map[address + i] = byte
        return memory_map
        
    def get_data_records(self):
        """Get all data records"""
        return self.data_records
        
    def get_start_addresses(self):
        """Get start addresses"""
        return {
            'start_linear_address': self.start_linear_address,
            'start_segment_address': self.start_segment_address
        }

def calculate_checksum_for_group(data_chunks):
    """Calculate checksum for a group of 4 data chunks"""
    if len(data_chunks) != 4:
        raise ValueError("Must have exactly 4 data chunks for checksum calculation")
    
    combined_data = b''
    for chunk in data_chunks:
        if len(chunk) != 8:
            raise ValueError("Each data chunk must be 8 bytes")
        combined_data += chunk

    checksum = 0
    for byte in combined_data:
        checksum ^= byte
    
    return checksum.to_bytes(1, byteorder='little')

def convert_hex_format(data_records):
    """Convert HEX data records to grouped format"""
    grouped_data = []
    all_chunks = []
    
    # Sort records by address
    data_records.sort(key=lambda x: x['address'])
    
    for record in data_records:
        address = record['address']
        data = record['data']
        line_number = record['line_number']
        
        # Split data into 8-byte chunks
        chunks = [data[i:i+8] for i in range(0, len(data), 8)]
        
        for chunk in chunks:
            if len(chunk) == 8:
                all_chunks.append({
                    'chunk': chunk,
                    'line_number': line_number,
                    'original_address': address
                })
            elif len(chunk) > 0:
                # Pad incomplete chunks with zeros
                padded_chunk = chunk + b'\x00' * (8 - len(chunk))
                all_chunks.append({
                    'chunk': padded_chunk,
                    'line_number': line_number,
                    'original_address': address
                })
    
    # Group chunks into sets of 4 (32 bytes per group)
    for i in range(0, len(all_chunks), 4):
        group_chunks = all_chunks[i:i + 4]
        
        if len(group_chunks) > 0:
            # Calculate base address for this group
            base_address = START_ADDRESS_AND_SECTOR + (i * 8)
            line_numbers = list(set([chunk['line_number'] for chunk in group_chunks]))
            
            # Pad group with empty chunks if needed
            while len(group_chunks) < 4:
                group_chunks.append({
                    'chunk': b'\x00\x00\x00\x00\x00\x00\x00\x00',
                    'line_number': line_numbers[0] if line_numbers else 0
                })
            
            # Extract data chunks and calculate checksum
            data_chunks_list = [chunk['chunk'] for chunk in group_chunks]
            checksum_data = calculate_checksum_for_group(data_chunks_list)
            
            group = {
                'base_address': base_address,
                'data_chunks': data_chunks_list,
                'line_numbers': line_numbers,
                'checksum_data': checksum_data
            }
            grouped_data.append(group)
    
    return grouped_data

def main():
    """Main function to process HEX file and convert format"""
    hex_parser = IntelHexParser()
    
    try:
        # Parse HEX file
        hex_parser.parse_hex_file(hex_file_path)
        
        data_records = hex_parser.get_data_records()
        memory_map = hex_parser.get_memory_map()
        start_addresses = hex_parser.get_start_addresses()

        # Debug output
        print(f"Total data records: {len(data_records)}")
        print(f"Memory map size: {len(memory_map)} bytes")
        print(f"Start addresses: {start_addresses}")
        
        # Save raw data for debugging
        with open('output.txt', 'w') as f:
            for record in data_records:
                f.write(f"Address: 0x{record['address']:08X}\n")
                f.write(f"Data: {record['data'].hex().upper()}\n")
                f.write(f"Line: {record['line_number']}\n")
                f.write("\n")
                
    except FileNotFoundError:
        print(f"Hex file not found: {hex_file_path}")
        return
    except Exception as e:
        print(f"Error processing hex file: {e}")
        return
    
    # Convert to grouped format
    converted_data = convert_hex_format(data_records)
    print(f"Converted {len(converted_data)} groups of data.")
    
    # Save converted output
    with open('converted_output.txt', 'w') as f:
        for group in converted_data:
            f.write(f"Address: 0x{group['base_address']:08X}\n")
            
            for j, data_chunk in enumerate(group['data_chunks']):
                f.write(f"Data_{j+1}: {data_chunk.hex().upper()}\n")
            
            f.write(f"CheckSumData: {group['checksum_data'].hex().upper()}\n")

            for k, line_num in enumerate(group['line_numbers']):
                f.write(f"Line_{k+1}: {line_num}\n")
            
            f.write("\n")
    
    DATA_CONVERT.append(converted_data)
    print("Conversion completed successfully!")

def Waite_INPUT():
    """Wait for user input to continue"""
    while(input("Press Enter to continue to the next step...") == ""):
        break

# Serial communication functions
def send_command(command):
    """Send command via serial port"""
    # Uncomment for actual serial communication
    ser.write((command + '\r').encode())
    time.sleep(0.01)
    response = ser.readline().decode().strip()
    
    # For simulation
    print(f"Sending command: {command}")
    response = "OK"
    return response

def createDATA(_DATA):
    """Create and send DATA command"""
    time.sleep(0.01)
    
    m = ["T01D90230081122334455667788"]
    m[0] = 'T'
    m[1:9]   = ID_DATA[0:8]             # ID_DATA
    m[9:11]  = DATA_len[0:2]            # DATA_len
    m[11:27] = _DATA                    # DATA
    
    Send_COMMAND_DATA  = ""
    for j in m[0:27]:
        Send_COMMAND_DATA += j
        
    response = send_command(Send_COMMAND_DATA)
    print(f"Sent: {Send_COMMAND_DATA}, Received: {response}")

def createHEADER(BASE_ADDRESS, RECORDER_ADDRESS, RECORDER_Length, CHECKSUM):
    """Create and send HEADER command"""
    m = ["T01D9022006080E00000810"]
    m[0] = 'T'
    m[1:9]   = ID_HEADER[0:8]              # ID_COMMAND
    m[9:11]  = HEADER_LEN[0:2]             # COMMAND_len
    m[11:15] = BASE_ADDRESS[0:4]           # BASE_ADDRESS
    m[15:19] = RECORDER_ADDRESS[4:8]       # RECORDER_ADDRESS
    m[19:21] = RECORDER_Length[0:2]        # RECORDER_Length
    m[21:23] = CHECKSUM[0:2]               # CHECKSUM
    
    Send_HEADER  = ""
    for j in m[0:23]:
        Send_HEADER += j
        
    response = send_command(Send_HEADER)
    print(f"Sent: {Send_HEADER}, Received: {response}")

def createEraseCOMMAND_ADDRESS(START_ADDRESS):
    """Create and send Erase command with address"""
    m = ["T01D902100100080E"]
    m[0] = 'T'
    m[1:9]   = ID_COMMAND[0:8]          # ID_COMMAND
    m[9:11]  = COMMAND_Erase_LEN[0:2]   # COMMAND_len
    m[11:13] = COMMAND_Erase            # COMMAND
    m[13:17] = START_ADDRESS[0:4]       # RECORDER_ADDRESS
    
    Send_COMMAND_Erase  = ""
    for j in m[0:17]:
        Send_COMMAND_Erase += j
        
    response = send_command(Send_COMMAND_Erase)
    print(f"Sent: {Send_COMMAND_Erase}, Received: {response}")

def createReadALLCOMMAND():
    """Create and send ReadALL command"""
    m = ["T01D902100160"]
    m[0] = 'T'
    m[1:9]   = ID_COMMAND[0:8]          # ID_COMMAND
    m[9:11]  = COMMAND_LEN[0:2]         # COMMAND_len
    m[11:13] = COMMAND_ReadALL          # COMMAND
    
    Send_COMMAND_Erase  = ""
    for j in m[0:13]:
        Send_COMMAND_Erase += j
        
    response = send_command(Send_COMMAND_Erase)
    print(f"Sent: {Send_COMMAND_Erase}, Received: {response}")

def createEraseCOMMAND(COMMAND):
    """Create and send generic Erase command"""
    m = ["T01D902100100080E"]
    m[0] = 'T'
    m[1:9]   = ID_COMMAND[0:8]          # ID_COMMAND
    m[9:11]  = COMMAND_Erase_LEN[0:2]   # COMMAND_len
    m[11:13] = COMMAND                  # COMMAND
    m[13:17] = START_ADDRESS[0:4]       # RECORDER_ADDRESS
    
    Send_COMMAND_Erase  = ""
    for j in m[0:17]:
        Send_COMMAND_Erase += j
        
    response = send_command(Send_COMMAND_Erase)
    print(f"Sent: {Send_COMMAND_Erase}, Received: {response}")

# Command definitions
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

COMMAND_Erase  = "00"
COMMAND_RUN  = "00"
COMMAND_ReadALL = "06"
START_ADDRESS =  "080E"

def serial_communication_main():
    # Initialize serial port (commented out for safety)

    
    # Get start address from converted data
    if DATA_CONVERT:
        START_ADDRESS = DATA_CONVERT[0][0]['base_address'].to_bytes(4, 'big').hex().upper()
        
        print("_______________________")
        print(f"Start Address: {START_ADDRESS_AND_SECTOR.to_bytes(4, 'big').hex().upper()}")
        print("_______________________")

        # Send commands
        createHEADER(START_ADDRESS, START_ADDRESS, "08", DATA_CONVERT[0][0]['checksum_data'].hex().upper())
        Waite_INPUT()
        
        print(f"Start Address: {START_ADDRESS}")
        createEraseCOMMAND_ADDRESS(START_ADDRESS)
        Waite_INPUT()
        
        createReadALLCOMMAND()
        Waite_INPUT()

        # Send all data groups
        for i in DATA_CONVERT:
            for m in range(0, len(DATA_CONVERT[0])):
                print(f"---- DATA GROUP {m+1} ----")
                print(f"Base Address: {i[m]['base_address'].to_bytes(4, 'big').hex().upper()}")
                print(f"Checksum: {i[m]['checksum_data'].hex().upper()}")
                print('\n')

                print(f"Data 1: {i[m]['data_chunks'][0].hex().upper()}")
                print(f"Data 2: {i[m]['data_chunks'][1].hex().upper()}")
                print(f"Data 3: {i[m]['data_chunks'][2].hex().upper()}")
                print(f"Data 4: {i[m]['data_chunks'][3].hex().upper()}")

                createHEADER(i[m]['base_address'].to_bytes(4, 'big').hex().upper(),
                           i[m]['base_address'].to_bytes(4, 'big').hex().upper(),
                           "08",
                           i[m]['checksum_data'].hex().upper())
                           
                createDATA(i[m]['data_chunks'][0].hex().upper())
                createDATA(i[m]['data_chunks'][1].hex().upper())
                createDATA(i[m]['data_chunks'][2].hex().upper())
                createDATA(i[m]['data_chunks'][3].hex().upper())
                
                time.sleep(0.5)

    # Close serial port
    ser.close()

if __name__ == "__main__":
    # Run HEX file conversion
    main()
    
    # Run serial communication (commented out for safety)
    serial_communication_main()