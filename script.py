import requests
import time
import cv2  # Import OpenCV
import serial  # Import serial library
import threading  # Import threading library
from serial.tools import list_ports  # Import list_ports tool

# Telegram Bot configuration
bot_token = "8171547454:AAFeszXiznuzdsPE8mxZeJqFSXichOdUMLY"

# Automatically get chat_id
def get_chat_id():
    url = f"https://api.telegram.org/bot{bot_token}/getUpdates"
    response = requests.get(url)
    data = response.json()
    
    if data["ok"] and len(data["result"]) > 0:
        chat_id = data["result"][-1]["message"]["chat"]["id"]  # Get chat_id of the last message
        print(f"Retrieved chat_id: {chat_id}")
        return chat_id
    else:
        print("No valid chat_id found. Please send a message to the bot first for initialization.")
        return None

# Send video file
def send_video(chat_id, file_path):
    url = f"https://api.telegram.org/bot{bot_token}/sendVideo"
    with open(file_path, 'rb') as video:
        payload = {'chat_id': chat_id}
        files = {'video': video}
        requests.post(url, data=payload, files=files)

# Send text message to Telegram
def send_message(chat_id, text):
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {'chat_id': chat_id, 'text': text}
    requests.post(url, data=payload)

# Record 3 seconds of video from camera
def record_video(filename, duration=3):
    cap = cv2.VideoCapture(0)  # Open the default camera
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = 20.0  # Frame rate

    # Use H.264 encoding
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')  # 'mp4v' is the suitable encoder for MP4
    out = cv2.VideoWriter(filename, fourcc, fps, (width, height))
    
    start_time = time.time()
    while int(time.time() - start_time) < duration:
        ret, frame = cap.read()
        if ret:
            out.write(frame)
        else:
            break

    cap.release()
    out.release()
    cv2.destroyAllWindows()
    print(f"Recording finished and saved to {filename}")

# Automatically get COM port based on device name
def get_com_port(device_name="Arduino Mega 2560"):
    ports = list_ports.comports()
    for port in ports:
        if device_name in port.description:
            print(f"Device found: {port.description}, COM port: {port.device}")
            return port.device
    print("Device not found. Please make sure the device is connected.")
    return None

# Serial port listening thread
def monitor_serial(chat_id, ser):
    video_file = "recorded_video.mp4"
    while True:
        if ser.in_waiting > 0:
            command = ser.readline().decode().strip()
            print(f"Received command from serial: {command}")
            
            # Check if it's humidity and temperature data
            if "Humidity" in command and "Temperature" in command:
                send_message(chat_id, f"Received humidity and temperature data: {command}")
            
            elif command == "recording":
                record_video(video_file, duration=3)
                send_video(chat_id, video_file)
                print("Video upload completed.")
            elif command.startswith("temp"):
                send_message(chat_id, f"Temperature and humidity data: {command}")

# Telegram message listening thread
def monitor_telegram(chat_id, ser):
    last_update_id = None

    while True:
        url = f"https://api.telegram.org/bot{bot_token}/getUpdates"
        if last_update_id:
            url += f"?offset={last_update_id + 1}"  # Get only new messages

        response = requests.get(url)
        data = response.json()

        if data["ok"] and len(data["result"]) > 0:
            for result in data["result"]:
                update_id = result["update_id"]
                
                # Check if message and text fields exist
                if "message" in result and "text" in result["message"]:
                    message_text = result["message"]["text"]
                    print(f"Received Telegram message: {message_text}")

                    # Send command to Arduino
                    if message_text in ["open", "close", "temp"]:
                        ser.write((message_text + "\n").encode())
                        send_message(chat_id, f"Command sent: {message_text}")
                    # else:
                    #     send_message(chat_id, "Invalid command, please send 'open', 'close' or 'temp'.")
                
                last_update_id = update_id  # Update the last processed message ID
        
        time.sleep(2)  # Interval to check for messages

# Main function: Start serial port and Telegram message listeners
def main():
    chat_id = get_chat_id()
    if chat_id:
        com_port = get_com_port()
        if com_port:
            ser = serial.Serial(com_port, 9600)
            time.sleep(2)  # Wait for serial port initialization

            # Start serial port listener thread
            serial_thread = threading.Thread(target=monitor_serial, args=(chat_id, ser))
            serial_thread.start()
            
            # Start Telegram message listener thread
            telegram_thread = threading.Thread(target=monitor_telegram, args=(chat_id, ser))
            telegram_thread.start()
        else:
            print("Serial device not found, exiting program.")
    else:
        print("Unable to start listener, chat_id was not successfully retrieved.")

# Run the main function
if __name__ == "__main__":
    main()
