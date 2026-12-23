# Jaadu - Local AI Chatbot 🤖

A Python-based local AI chatbot powered by **Ollama** and **DeepSeek-R1:7b**. Jaadu provides a simple GUI and CLI to interact with an AI model running locally on your computer.

## ✨ Features

- Local AI inference using Ollama.
- DeepSeek-R1:7b model integration.
- Tkinter-based graphical interface.
- Command-line chatbot.
- Persistent conversation history using text files.
- Custom AI personality through `Instruction.txt`.
- Scrollable chat history.
- Background processing for AI responses.

## 🛠️ Tech Stack

- Python
- Tkinter
- Ollama
- DeepSeek-R1:7b
- Requests
- JSON
- Threading

## 📂 Project Structure

```text
LocalAi/
├── charBot.py
├── ChatBotUi.py
├── CodeWriterDeepSeek-r1.py
├── Instruction.txt
├── History.txt
├── README.md
└── .gitignore
```

## 🚀 Setup & Installation

**1. Clone Repository**

```bash
git clone YOUR_REPOSITORY_URL
cd Local-AI-Chatbot
```

**2. Install Dependencies**

```bash
pip install requests
```

**3. Install Ollama**

Download from https://ollama.com/download

**4. Download Model**

```bash
ollama pull deepseek-r1:7b
```

**5. Run GUI**

```bash
python ChatBotUi.py
```

**CLI Version**

```bash
python charBot.py
```

## ⚙️ How It Works

1. Reads custom instructions from `Instruction.txt`.
2. Loads previous conversations from `History.txt`.
3. Combines history and user prompt.
4. Sends the request to Ollama REST API.
5. DeepSeek generates the response locally.
6. Displays and saves the conversation.

