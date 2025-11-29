import serial
import time
import sys
import threading
import os
import queue

class BootloaderComm:
    def __init__(self, port='COM7', baudrate=115200):
        self.port = port
        self.baudrate = baudrate
        self.ser = None
        self.receive_queue = queue.Queue()
        self.sending = False
        self.receiving = False
        self.connect()
        
    def connect(self):
        try:
            self.ser = serial.Serial(self.port, self.baudrate, timeout=1)
            print(f"Connected to {self.port} at {self.baudrate} baud")
            return True
        except Exception as e:
            print(f"Connection error: {e}")
            return False
    
    def hex_file_to_serial(self, hex_file_path):
        if not os.path.exists(hex_file_path):
            print(f"Error: File {hex_file_path} not found")
            return False
            
        try:
            with open(hex_file_path, 'r') as file:
                lines = file.readlines()
            
            self.sending = True
            print(f"Sending HEX file: {hex_file_path}")
            print(f"Total lines: {len(lines)}")
            print("-" * 50)
            
            successful_lines = 0
            total_data_lines = 0
            
            for line_num, line in enumerate(lines, 1):
                line = line.strip()
                if line.startswith(':') and len(line) > 10:
                    serial_data = self.hex_line_to_serial_format(line)
                    if serial_data:
                        total_data_lines += 1
                        self.ser.write(serial_data.encode())
                        successful_lines += 1
                        print(f"Line {line_num}: Sent {len(serial_data)} bytes")
                        
                        if total_data_lines % 10 == 0:
                            time.sleep(0.02)
                        else:
                            time.sleep(0.01)
            
            self.sending = False
            print("-" * 50)
            print(f"Upload completed: {successful_lines}/{total_data_lines} data lines sent")
            return True
            
        except Exception as e:
            self.sending = False
            print(f"Error: {e}")
            return False
    
    def hex_line_to_serial_format(self, hex_line):
        if hex_line.startswith(':'):
            hex_data = hex_line[1:]
        else:
            hex_data = hex_line
        
        data_length_hex = hex_data[0:2]
        data_length = int(data_length_hex, 16)
        
        if data_length == 0:
            return None
        
        record_type_hex = hex_data[6:8]
        record_type = int(record_type_hex, 16)
        
        if record_type != 0:
            return None
        
        data_hex = hex_data[8:8 + data_length * 2]
        
        serial_message = f"T01D90110{data_length_hex}{data_hex}"
        
        return serial_message
    
    def serial_receiver(self):
        self.receiving = True
        print("Receiver thread started - waiting for responses...")
        
        while self.receiving or self.sending:
            if self.ser and self.ser.in_waiting > 0:
                try:
                    received_data = self.ser.readline().decode('utf-8', errors='ignore').strip()
                    if received_data:
                        print(f"RECEIVED: {received_data}")
                        self.receive_queue.put(received_data)
                except Exception as e:
                    print(f"Receive error: {e}")
            time.sleep(0.01)
    
    def start_receiver(self):
        receiver_thread = threading.Thread(target=self.serial_receiver)
        receiver_thread.daemon = True
        receiver_thread.start()
        return receiver_thread
    
    def send_command(self, command):
        if self.ser:
            self.ser.write(command.encode())
            print(f"Command sent: {command}")
    
    def close(self):
        self.receiving = False
        self.sending = False
        time.sleep(0.2)
        if self.ser and self.ser.is_open:
            self.ser.close()
        print("Connection closed")

def main():
    if len(sys.argv) != 2:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        hex_files = [f for f in os.listdir(script_dir) if f.endswith('.hex')]
        
        if hex_files:
            print("Available HEX files in current directory:")
            for i, file in enumerate(hex_files, 1):
                print(f"{i}. {file}")
            
            choice = input("Select file number or enter filename: ").strip()
            if choice.isdigit() and 1 <= int(choice) <= len(hex_files):
                hex_file = hex_files[int(choice) - 1]
            else:
                hex_file = choice
        else:
            print("Usage: python bootloader.py <hex_file_path>")
            print("Or place HEX file in script directory")
            sys.exit(1)
    else:
        hex_file = sys.argv[1]
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    hex_file_path = hex_file if os.path.isabs(hex_file) else os.path.join(script_dir, hex_file)
    
    bootloader = BootloaderComm('COM7', 115200)
    
    if not bootloader.ser:
        print("Failed to connect to serial port")
        return
    
    try:
        print("Starting bootloader communication...")
        bootloader.start_receiver()
        
        time.sleep(2)
        
        print("Starting HEX file upload...")
        success = bootloader.hex_file_to_serial(hex_file_path)
        
        if success:
            print("Upload finished. Waiting for final responses...")
            time.sleep(3)
            
            print("\nBootloader status:")
            print("- Check device for program execution")
            print("- If LED blinks, program is running")
            
        input("Press Enter to exit...")
        
    except KeyboardInterrupt:
        print("\nInterrupted by user")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        bootloader.close()

if __name__ == "__main__":
    main()