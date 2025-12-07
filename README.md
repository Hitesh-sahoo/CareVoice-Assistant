# CareVoice-Assistant
AI-powered voice &amp; text medicine search app using Streamlit, RapidFuzz, and Gemini. Converts speech to drug names, finds closest matches, and generates simple medical explanations.

# 🩺 MediVoice Pro  
### An AI-powered voice & text medicine search assistant built with Streamlit, RapidFuzz, and Google Gemini.

MediVoice Pro is an intelligent medical assistant that helps users search medicines using **voice input or text**.  
It identifies medicines even with **spelling mistakes** using fuzzy search, and explains drugs in **simple patient-friendly language** with Gemini AI.

---

## 🚀 Features

### 🎤 Voice-to-Medicine Search
- Speak the medicine name
- Gemini AI cleans and transcribes audio
- Supports spelled-out inputs (example: “D-O-L-O → Dolo”)

### 🔎 Smart Fuzzy Search
- Finds closest brand & generic matches  
- Handles spelling mistakes  
- Uses **RapidFuzz** for accurate matching  

### 🤖 AI Explanation
- Patient-friendly summary including:
  - What it is  
  - Key uses  
  - How it works  
  - Safety warnings  

### 🎨 Modern UI
- Custom HTML + CSS  
- Dark/Light mode toggle  
- Glassmorphism design  
- Clean sidebar layout  

---

## 🛠️ Tech Stack

| Technology | Purpose |
|-----------|---------|
| **Python** | Main development |
| **Streamlit** | Web UI |
| **RapidFuzz** | Fuzzy search |
| **SpeechRecognition** | Audio → text |
| **Google Gemini API** | AI transcription & explanation |
| **Pandas** | CSV handling |

---

## 📁 Project Structure

Install dependencies
pip install -r requirements.txt

Add Gemini API Key
Create a .env file:
GEMINI_API_KEY=your_api_key_here

Run the app:streamlit run app.py
