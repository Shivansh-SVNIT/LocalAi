import requests
import json
import time

def write_to_file(content: str, filename: str, color_code) -> None:
    try:
        if color_code == 0:  # default (white text)
            pass
        elif color_code == 1:  # red
            print(f"\033[31m{content}\033[0m")
        elif color_code == 2:  # green
            print(f"\033[32m{content}\033[0m")
        elif color_code == 3:  # blue
            print(f"\033[34m{content}\033[0m")

        with open(filename, 'a', encoding='utf-8') as f:
            f.write(content)
        print(f"-->Content has been written to {filename}.")
    except Exception as e:
        print(f"An error occurred while writing to {filename}: {str(e)}")

def read_from_file(filename: str) -> str:
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            content = f.read()
            return content
    except Exception as e:
        print(f"An error occurred while reading from {filename}: {str(e)}")
        return ""

# Uncomment the following function and integrate it into the loop
def History_compress(user: str, chatbot: str) -> None:
    data = read_from_file("History.txt") + "\n" + user + "\n" + chatbot
    prompt = "Compress this into 10 lines \n\n" + data

    write_to_file(prompt, "History.txt", 1)  # Red for user prompt

    ai_response = chat_with_local_ai(prompt)

    print("\033[32mSystem instruction:\033[0m")
    print(f"\033[34mAI Response: {ai_response}\033[0m")  # Blue for bot reply

    History_compress(user, chatbot)  # Green for other history messages

def chat_with_local_ai(prompt: str):
    url = "http://localhost:11434/api/generate"

    payload = {
        "model": "deepseek-r1:7b",
        "prompt": prompt,
        "stream": False
    }

    response = requests.post(url, json=payload)

    if response.status_code == 200:
        data = response.json()
        return data["response"]
    else:
        log_message(f"API Error: {response.status_code}")
        return f"Error: {response.status_code}"

def log_message(message: str):
    """Log messages with error coloring."""
    print(f"\033[31m{message}\033[0m")  # Red for errors

# Usage example:
while True:

    prompt = input().strip()

    response = chat_with_local_ai("Instructions :"+read_from_file("Instruction.txt")+"\n History :"+read_from_file("History.txt")+"\n"+"prompt :"+prompt)
    
    
    write_to_file("You :"+prompt+"\n","History.txt",1)  
    write_to_file("Me :"+response+"\n\n","History.txt",2)