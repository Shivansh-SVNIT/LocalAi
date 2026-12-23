import requests
import json
import time 

def write_to_file(content, filename) -> None:
    try:
        with open(filename, '+a', encoding='utf-8') as f:
            f.writelines(content)
        print(f"-->Content has been written to {filename}.")
    except Exception as e:
        print(f"An error occurred while writing to {filename}: {str(e)}")
        
def read_from_file(filename)->None:
    
    try:
        with open(filename,'r',encoding="utf-8") as f:
            content= f.read()
            print(f"-->Content has been read from {filename}.")
            return content
    except Exception as e:
        print(f"An error occurred while reading from {filename}: {str(e)}")
        
# def History_compress(user,chatbot)->None:
#     data=read_from_file("History.txt")+"\n"+user+"\n"+chatbot
#     prompt="Compress this into 10 lines \n\n"+data
#     write_to_file(chat_with_local_ai(prompt),"History.txt")
    
    

            



def chat_with_local_ai(prompt):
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
        log_message(f"-->API Error: {response.status_code}")
        return f"Error: {response.status_code}"



while True:
    
    print("-->Enter your prompt:")
    prompt = input().strip()
    response = chat_with_local_ai("Instructions :"+read_from_file("Instruction.txt")+"\n History :"+read_from_file("History.txt")+"\n prompt :"+prompt)
    print("-->AI Response:", response)
    # History_compress(prompt,response)
    write_to_file("You :"+prompt+"\n","History.txt")
    write_to_file("Me :"+response+"\n\n\n","History.txt")
    
    
    
    
    
    
