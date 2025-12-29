# 🤖 Assistant IA Commercial – Algérie Télécom

## 🏆 Hackathon Intelligence Artificielle & Automatisation – 2025

## 📌 Description
This project is an **AI-powered commercial assistant** designed to help Algérie Télécom agents quickly retrieve relevant offers and information from internal PDF documents.

The assistant is based on a **RAG (Retrieval-Augmented Generation) architecture**, combining semantic search with a Large Language Model to provide accurate and contextual answers.

---

## 🎯 Objectives
- Reduce time spent searching commercial documents
- Improve response accuracy for customer-related queries
- Demonstrate applied AI concepts in a real business case

---

## ✨ Key Features
- 💬 Conversational AI assistant
- 🔍 Semantic search over PDF documents
- 📄 Automatic PDF ingestion & chunking
- 🧠 Transformer-based embeddings
- 🌐 Multilingual support (French / Arabic)
- ⚡ Fast responses using FAISS vector search

---

## 🧠 AI Architecture
- **Embedding Model**: Sentence Transformers
- **Vector Database**: FAISS
- **LLM**: Google Gemini API
- **Pipeline**: RAG (Retrieve → Generate)

---

## 🛠️ Tech Stack
**Backend**
- Python
- Flask
- FAISS
- Sentence-Transformers

**AI**
- Transformers
- Google Gemini API

**Frontend**
- HTML
- CSS
- JavaScript

---

## 🚀 Installation & Run

```bash
# Clone repository
git clone https://github.com/YOUR_USERNAME/Algerie-Telecom-AI-Assistant.git
cd Algerie-Telecom-AI-Assistant

# Install dependencies
pip install -r requirements.txt

# Add API key
echo "GEMINI_API_KEY=your_key_here" > .env

# Run application
python app.py
