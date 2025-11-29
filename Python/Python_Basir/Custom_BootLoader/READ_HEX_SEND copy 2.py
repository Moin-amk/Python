import struct
import serial
import time
from typing import List, Dict, Any

class HexProcessor:
    def __init__(self, hex_file_path: str, start_address: int = 0x08020000):
        self.hex_file_path = hex_file_path
        self.start_address = start_address
        self.converted_data = []
        
    def parse_hex_file(self) -> List[Dict[str, Any]]:
        """Parse Intel HEX file and return data records"""
        data_records = []
        extended_linear_address = 0
        
        try:
            with open(self.hex_file_path, 'r') as file:
                lines = file.readlines()
                
            for line_num, line in enumerate(lines, 1):
                line = line.strip()
                
                if not line.startswith(':'):
                    continue
                    
                # Parse record
                byte_count = int(line[1:3], 16)
                address = int(line[3:7], 16)
                record_type = int(line[7:9], 16)
                data = bytes.fromhex(line[9:9 + byte_count * 2])
                
                # Process record type
                if record_type == 0x00:  # Data record
                    full_address = extended_linear_address + address
                    data_records.append({
                        'address': full_address,
                        'data': data,
                        'line_number': line_num
                    })
                elif record_type == 0x04:  # Extended linear address
                    extended_linear_address = (data[0] << 24 | data[1] << 16)
                elif record_type == 0x01:  # End of file
                    break
                    
        except Exception as e:
            print(f"Error parsing HEX file: {e}")
            
        return data_records
    
    def calculate_checksum(self, data: bytes) -> int:
        """Calculate checksum for data"""
        checksum = 0
        for byte in data:
            checksum ^= byte
        return checksum
    
    def convert_to_target_format(self) -> List[Dict[str, Any]]:
        """Convert HEX data to target format"""
        data_records = self.parse_hex_file()
        
        if not data_records:
            print("No data records found!")
            return []
        
        # Sort by address and combine continuous data
        data_records.sort(key=lambda x: x['address'])
        
        # Create continuous memory block
        min_address = min(record['address'] for record in data_records)
        max_address = max(record['address'] + len(record['data']) for record in data_records)
        
        # Initialize memory with zeros
        memory_size = max_address - min_address
        memory = bytearray(memory_size)
        
        # Fill memory with actual data
        for record in data_records:
            offset = record['address'] - min_address
            memory[offset:offset + len(record['data'])] = record['data']
        
        # Group into 32-byte blocks (4 chunks of 8 bytes)
        grouped_data = []
        base_address = self.start_address
        
        for i in range(0, len(memory), 32):
            block_data = memory[i:i + 32]
            
            # Pad last block if needed
            if len(block_data) < 32:
                block_data.extend([0] * (32 - len(block_data)))
            
            # Split into 4 chunks of 8 bytes
            data_chunks = [
                bytes(block_data[j:j + 8]) for j in range(0, 32, 8)
            ]
            
            # Calculate checksum for the entire 32-byte block
            checksum = self.calculate_checksum(block_data)
            
            group = {
                'base_address': base_address + i,
                'data_chunks': data_chunks,
                'checksum_data': checksum,
                'line_numbers': [i//16 + 1, i//16 + 2]
            }
            grouped_data.append(group)
        
        self.converted_data = grouped_data
        return grouped_data
    
    def save_converted_data(self, output_file: str = "converted_output.txt"):
        """Save converted data to file"""
        if not self.converted_data:
            print("No data to save!")
            return
            
        with open(output_file, 'w') as f:
            for group in self.converted_data:
                f.write(f"Address: 0x{group['base_address']:08X}\n")
                
                for j, data_chunk in enumerate(group['data_chunks']):
                    f.write(f"Data_{j+1}: {data_chunk.hex().upper()}\n")
                
                f.write(f"CheckSumData: {group['checksum_data']:02X}\n")
                f.write(f"Line_1: {group['line_numbers'][0]}\n")
                f.write(f"Line_2: {group['line_numbers'][1]}\n")
                f.write("\n")
        
        print(f"Converted data saved to {output_file}")

class SerialCommunicator:
    def __init__(self, port: str = 'COM9', baudrate: int = 115200, timeout: float = 0.1):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.ser = None
        
        # Command definitions
        self.ID_COMMAND = "01D90210"
        self.ID_HEADER = "01D90220"
        self.ID_DATA = "01D90230"
        self.ID_RESPONSE = "0106C510"
        
        self.HEADER_LEN = "06"
        self.DATA_LEN = "08"
        self.COMMAND_ERASE_LEN = "03"
        self.COMMAND_LEN = "01"
        
        self.ACK = "R0106C510020A79"
        self.NACK = "R0106C510021F79"
    
    def connect(self):
        """Connect to serial port"""
        try:
            self.ser = serial.Serial(self.port, self.baudrate, timeout=self.timeout)
            time.sleep(2)
            print(f"✅ Connected to {self.port}")
            return True
        except Exception as e:
            print(f"❌ Serial connection error: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from serial port"""
        if self.ser and self.ser.is_open:
            self.ser.close()
            print("🔌 Serial port closed")
    
    def send_command(self, command: str, timeout: float = 10.0) -> str:
        """Send single command and wait for response"""
        if not self.ser:
            print("❌ Serial port not connected!")
            return "ERROR"
        
        try:
            # Clear buffer
            self.ser.reset_input_buffer()
            
            # Send command
            self.ser.write((command + '\r').encode())
            print(f"📤 Sent → {command}")
            
            # Wait for response
            response = ""
            start_time = time.time()
            
            while response == "":
                if self.ser.in_waiting > 0:
                    response = self.ser.readline().decode().strip()
                    print(f"📥 Received ← {response}")
                    return response
                if time.time() - start_time > timeout:
                    print("⏰ Timeout - No response")
                    return "ERROR"
                time.sleep(0.1)
                
        except Exception as e:
            print(f"💥 Error: {e}")
            return "ERROR"
    
    def send_four_data_and_check_ack(self, data_chunks: list, max_retries: int = 3) -> bool:
        """Send 4 data chunks and then check for ACK/NACK"""
        if len(data_chunks) != 4:
            print("❌ Must have exactly 4 data chunks")
            return False
        
        for attempt in range(max_retries):
            try:
                print(f"\n🔄 Attempt {attempt + 1}/{max_retries}: Sending 4 data chunks")
                
                # Clear buffer before sending
                self.ser.reset_input_buffer()
                
                # Send all 4 data commands first
                for i, data_chunk in enumerate(data_chunks):
                    data_hex = data_chunk.hex().upper()
                    data_cmd = self.create_data_command(data_hex)
                    self.ser.write((data_cmd + '\r').encode())
                    print(f"  📦 Data_{i+1} sent → {data_cmd}")
                    time.sleep(0.05)  # Small delay between data sends
                
                # Now wait for ACK/NACK response
                print("⏳ Waiting for ACK/NACK response...")
                response = ""
                start_time = time.time()
                
                while response == "":
                    if self.ser.in_waiting > 0:
                        response = self.ser.readline().decode().strip()
                        break
                    if time.time() - start_time > 5:  # 5 second timeout for response
                        print("⏰ Timeout waiting for ACK/NACK")
                        break
                    time.sleep(0.1)
                
                if response == "":
                    print("❌ No response received")
                    continue
                    
                print(f"📨 Response ← {response}")
                
                # Check response
                if response.upper() == self.ACK.upper():
                    print("✅ ACK received - All 4 data chunks accepted!")
                    return True
                elif response.upper() == self.NACK.upper():
                    print("❌ NACK received - Data chunks rejected")
                    # Continue to retry
                else:
                    print(f"⚠️  Unexpected response: {response}")
                
                # Wait before retry
                if attempt < max_retries - 1:
                    print("🔄 Retrying in 1 second...")
                    time.sleep(1)
                    
            except Exception as e:
                print(f"💥 Error: {e}")
                if attempt < max_retries - 1:
                    print("🔄 Retrying after error...")
                    time.sleep(1)
        
        print(f"🚨 Failed to send data chunks after {max_retries} attempts")
        return False
    
    def create_header_command(self, base_address: str, recorder_address: str, 
                            recorder_length: str, checksum: str) -> str:
        """Create HEADER command"""
        command = f"T{self.ID_HEADER}{self.HEADER_LEN}"
        command += base_address[:4]  # BASE_ADDRESS
        command += recorder_address[4:8]  # RECORDER_ADDRESS  
        command += recorder_length[:2]  # RECORDER_Length
        command += checksum[:2]  # CHECKSUM
        return command
    
    def create_data_command(self, data: str) -> str:
        """Create DATA command"""
        command = f"T{self.ID_DATA}{self.DATA_LEN}{data}"
        return command
    
    def create_erase_command(self, start_address: str) -> str:
        """Create Erase command with address"""
        command = f"T{self.ID_COMMAND}{self.COMMAND_ERASE_LEN}00{start_address[:4]}"
        return command
    
    def create_readall_command(self) -> str:
        """Create ReadALL command"""
        command = f"T{self.ID_COMMAND}{self.COMMAND_LEN}06"
        return command
    
    def wait_for_input(self):
        """Wait for user input to continue"""
        input("Press Enter to continue to the next step...")
    
    def send_data_groups(self, data_groups: List[Dict[str, Any]]):
        """Send all data groups via serial - 4 data chunks then ACK check"""
        if not data_groups:
            print("No data groups to send!")
            return
        
        start_address = data_groups[0]['base_address']
        start_address_hex = start_address.to_bytes(4, 'big').hex().upper()
        
        print("=" * 60)
        print(f"🚀 Starting communication with address: 0x{start_address:08X}")
        print(f"📊 Total groups to send: {len(data_groups)}")
        print("=" * 60)
        
        # Send initial commands (single commands with individual responses)
        first_checksum = f"{data_groups[0]['checksum_data']:02X}"
        
        # Send HEADER command
        print("\n1. Sending HEADER command...")
        header_cmd = self.create_header_command(
            start_address_hex, start_address_hex, "08", first_checksum
        )
        response = self.send_command(header_cmd)
        if response == "ERROR" or response.upper() != self.ACK.upper():
            print("❌ Failed to send HEADER command!")
            return
        
        self.wait_for_input()
        
        # Send Erase command
        print("\n2. Sending ERASE command...")
        erase_cmd = self.create_erase_command(start_address_hex)
        response = self.send_command(erase_cmd)
        if response == "ERROR" or response.upper() != self.ACK.upper():
            print("❌ Failed to send ERASE command!")
            return
        
        self.wait_for_input()
        
        # Send ReadALL command
        print("\n3. Sending READALL command...")
        readall_cmd = self.create_readall_command()
        response = self.send_command(readall_cmd)
        if response == "ERROR" or response.upper() != self.ACK.upper():
            print("❌ Failed to send READALL command!")
            return
        
        self.wait_for_input()
        
        # Send all data groups (4 data chunks + ACK check for each group)
        print("\n4. Starting data transmission...")
        successful_groups = 0
        
        for i, group in enumerate(data_groups):
            print(f"\n{'='*50}")
            print(f"📦 Data Group {i+1}/{len(data_groups)}")
            print(f"📍 Address: 0x{group['base_address']:08X}")
            print(f"🔢 Checksum: {group['checksum_data']:02X}")
            print(f"{'='*50}")
            
            # Send HEADER for this group (single command)
            base_addr_hex = group['base_address'].to_bytes(4, 'big').hex().upper()
            checksum_hex = f"{group['checksum_data']:02X}"
            
            header_cmd = self.create_header_command(
                base_addr_hex, base_addr_hex, "08", checksum_hex
            )
            response = self.send_command(header_cmd)
            if response == "ERROR" or response.upper() != self.ACK.upper():
                print(f"❌ Failed to send HEADER for group {i+1}")
                continue
            
            # Send 4 data chunks and check ACK (special function for 4 data chunks)
            if self.send_four_data_and_check_ack(group['data_chunks']):
                successful_groups += 1
                print(f"✅ Group {i+1} completed successfully")
            else:
                print(f"❌ Group {i+1} failed")
            
            # Small delay between groups
            time.sleep(0.2)
        
        # Summary
        print("\n" + "=" * 60)
        print(f"📊 TRANSMISSION SUMMARY")
        print(f"✅ Successful groups: {successful_groups}/{len(data_groups)}")
        print(f"📈 Success rate: {(successful_groups/len(data_groups))*100:.1f}%")
        print("=" * 60)

def main():
    """Main application"""
    # Configuration
    HEX_FILE = "D:\\Project\\STM32\\LED_BLANKer\\Debug\\LED_BLANKer.hex"
    START_ADDRESS = 0x08020000
    SERIAL_PORT = 'COM9'
    SERIAL_BAUDRATE = 115200
    
    # Process HEX file
    print("🔄 Processing HEX file...")
    hex_processor = HexProcessor(HEX_FILE, START_ADDRESS)
    converted_data = hex_processor.convert_to_target_format()
    
    if not converted_data:
        print("❌ Failed to process HEX file!")
        return
    
    print(f"✅ Successfully converted {len(converted_data)} data groups")
    hex_processor.save_converted_data()
    
    # Display sample of converted data
    if converted_data:
        sample = converted_data[0]
        print("\n📋 Sample of converted data:")
        print(f"Address: 0x{sample['base_address']:08X}")
        for i, chunk in enumerate(sample['data_chunks']):
            print(f"Data_{i+1}: {chunk.hex().upper()}")
        print(f"CheckSumData: {sample['checksum_data']:02X}")
        print(f"Line_1: {sample['line_numbers'][0]}")
        print(f"Line_2: {sample['line_numbers'][1]}")
    
    # Serial communication
    print("\n🔌 Starting serial communication...")
    communicator = SerialCommunicator(SERIAL_PORT, SERIAL_BAUDRATE)
    
    if communicator.connect():
        try:
            communicator.send_data_groups(converted_data)
        finally:
            communicator.disconnect()
    else:
        print("❌ Failed to establish serial connection!")

if __name__ == "__main__":
    main()