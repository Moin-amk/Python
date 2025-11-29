import struct

hex_file_path = "LED_BLANKer.hex"

class IntelHexParser:
    def __init__(self):
        self.data_records = []
        self.extended_linear_address = 0
        self.extended_segment_address = 0
        self.start_linear_address = None
        self.start_segment_address = None
        
    def parse_hex_file(self, filename):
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
        checksum = byte_count + (address >> 8) + (address & 0xFF) + record_type
        checksum += sum(data)
        checksum = (~checksum + 1) & 0xFF
        return checksum
        
    def _process_record(self, record):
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
        full_address = self._get_full_address(record['address'])
        self.data_records.append({
            'address': full_address,
            'data': record['data'],
            'line_number': record['line_number']
        })
        
    def _process_extended_linear_address(self, record):
        if len(record['data']) != 2:
            raise ValueError("Extended Linear Address record must have 2 data bytes")
        self.extended_linear_address = (record['data'][0] << 8 | record['data'][1]) << 16
        self.extended_segment_address = 0
        
    def _process_extended_segment_address(self, record):
        if len(record['data']) != 2:
            raise ValueError("Extended Segment Address record must have 2 data bytes")
        self.extended_segment_address = (record['data'][0] << 8 | record['data'][1]) << 4
        self.extended_linear_address = 0
        
    def _process_start_linear_address(self, record):
        if len(record['data']) != 4:
            raise ValueError("Start Linear Address record must have 4 data bytes")
        self.start_linear_address = struct.unpack('>I', record['data'])[0]
        
    def _process_start_segment_address(self, record):
        if len(record['data']) != 4:
            raise ValueError("Start Segment Address record must have 4 data bytes")
        self.start_segment_address = struct.unpack('>I', record['data'])[0]
        
    def _get_full_address(self, offset):
        if self.extended_linear_address:
            return self.extended_linear_address + offset
        elif self.extended_segment_address:
            return self.extended_segment_address + offset
        else:
            return offset
            
    def get_memory_map(self):
        memory_map = {}
        for record in self.data_records:
            address = record['address']
            for i, byte in enumerate(record['data']):
                memory_map[address + i] = byte
        return memory_map
        
    def get_data_records(self):
        return self.data_records
        
    def get_start_addresses(self):
        return {
            'start_linear_address': self.start_linear_address,
            'start_segment_address': self.start_segment_address
        }

def convert_hex_format(data_records):
    grouped_data = []
    all_chunks = []
    
    for record in data_records:
        address = record['address']
        data = record['data']
        line_number = record['line_number']
        
        chunks = [data[i:i+8] for i in range(0, len(data), 8)]
        
        for chunk in chunks:
            if len(chunk) == 8:
                all_chunks.append({
                    'chunk': chunk,
                    'line_number': line_number
                })
            elif len(chunk) > 0:
                padded_chunk = chunk + b'\x00' * (8 - len(chunk))
                all_chunks.append({
                    'chunk': padded_chunk,
                    'line_number': line_number
                })
    
    for i in range(0, len(all_chunks), 4):
        group_chunks = all_chunks[i:i + 4]
        
        if len(group_chunks) > 0:
            base_address = 0x08000000 + (i * 8)
            line_numbers = list(set([chunk['line_number'] for chunk in group_chunks]))
            
            while len(group_chunks) < 4:
                group_chunks.append({
                    'chunk': b'\x00\x00\x00\x00\x00\x00\x00\x00',
                    'line_number': line_numbers[0] if line_numbers else 0
                })
            
            group = {
                'base_address': base_address,
                'data_chunks': [chunk['chunk'] for chunk in group_chunks],
                'line_numbers': line_numbers
            }
            grouped_data.append(group)
    
    return grouped_data

def main():
    hex_parser = IntelHexParser()
    
    try:
        hex_parser.parse_hex_file(hex_file_path)
        
        data_records = hex_parser.get_data_records()
        memory_map = hex_parser.get_memory_map()
        start_addresses = hex_parser.get_start_addresses()

        with open('output.txt', 'w') as f:
            for record in data_records:
                f.write(f"Address: 0x{record['address']:08X}\n")
                f.write(f"Data: {record['data'].hex().upper()}\n")
                f.write(f"Line: {record['line_number']}\n")        
    except FileNotFoundError:
        print(f"Hex file not found: {hex_file_path}")
        return
    except Exception as e:
        print(f"Error processing hex file: {e}")
        return
    
    converted_data = convert_hex_format(data_records)
    print(f"Converted {len(converted_data)} groups of data.")
    
    with open('converted_output.txt', 'w') as f:
        for group in converted_data:
            f.write(f"Address: 0x{group['base_address']:08X}\n")
            
            for j, data_chunk in enumerate(group['data_chunks']):
                f.write(f"Data_{j+1}: {data_chunk.hex().upper()}\n")
            
            for k, line_num in enumerate(group['line_numbers']):
                f.write(f"Line_{k+1}: {line_num}\n")
            
            f.write("\n")

    data_1 = []
    for i in converted_data:
        for j, data_chunk in enumerate(i['data_chunks']):
            data_1.append(data_chunk.hex().upper())

    with open('DATA_1.txt', 'w') as f:
        for data_chunk in data_1:
            f.write(f"{data_chunk}\n")





if __name__ == "__main__":
    main()