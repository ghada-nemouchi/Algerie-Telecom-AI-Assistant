# app.py - VERSION AVEC GEMINI API POUR ALGÉRIE TÉLÉCOM
from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
from datetime import datetime
import os
from dotenv import load_dotenv
import requests
import json
from vector_store import VectorStore
from embeddings import embed_query
from ingest import index_pdf
import google.generativeai as genai

app = Flask(__name__, 
            static_folder='static',
            template_folder='templates')
CORS(app)

# Charger les variables d'environnement
load_dotenv() 

# Configuration
UPLOAD_FOLDER = "uploaded"
INDEX_FOLDER = "faiss_index"
DIM = 384

# Configuration Gemini
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Configure Gemini
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
    print("✅ Gemini 2.5 Flash configuré avec succès")
else:
    print("⚠️ GEMINI_API_KEY manquante dans .env")

# Créer les dossiers nécessaires
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs("static/css", exist_ok=True)
os.makedirs("static/js", exist_ok=True)
os.makedirs("templates", exist_ok=True)
os.makedirs(INDEX_FOLDER, exist_ok=True)

# Initialiser vector store
vs = VectorStore(dim=DIM, path=INDEX_FOLDER)
loaded = vs.load()
print(f"Vector store loaded: {loaded}")

# ⭐ AJOUTE CES LIGNES ⭐
from ingest import init_sample_data
if vs.index is None or vs.index.ntotal == 0:
    print("📚 Initialisation avec données d'exemple Algérie Télécom...")
    init_sample_data(vs)
    print(f"✅ {vs.index.ntotal} documents chargés dans le vector store")
else:
    print(f"📚 Vector store déjà chargé: {vs.index.ntotal} documents")
# ⭐ FIN DE L'AJOUT ⭐
# Données d'exemple pour Algérie Télécom
SAMPLE_OFFERS = [
    {
        "id": "offer_001",
        "name": "Offre Santé Premium",
        "sector": "Santé",
        "partner": "CNAS",
        "validity": "30/07/2024",
        "description": "Solution complète pour les établissements de santé avec connectivité fibre dédiée",
        "relevance": 95,
        "type": "Fibre"
    },
    {
        "id": "offer_002", 
        "name": "Package Télémédecine",
        "sector": "Santé",
        "partner": "Ministère de la Santé",
        "validity": "31/12/2024",
        "description": "Plateforme de téléconsultation avec bande passante garantie",
        "relevance": 88,
        "type": "Solution Cloud"
    },
    {
        "id": "offer_003",
        "name": "Solution Hôpital Connecté",
        "sector": "Santé", 
        "partner": "Etablissements Hospitaliers",
        "validity": "15/06/2025",
        "description": "Intégration IoT pour la surveillance médicale et gestion des données",
        "relevance": 82,
        "type": "IoT"
    },
    {
        "id": "offer_004",
        "name": "Campus Éducatif Fibre",
        "sector": "Éducation",
        "partner": "Ministère de l'Éducation",
        "validity": "30/09/2024",
        "description": "Connexion haut débit pour les campus universitaires avec réseau sécurisé",
        "relevance": 76,
        "type": "Fibre"
    }
]

# Fonctions utilitaires
def build_answer_from_hits(question, hits):
    """Construire une réponse à partir des résultats du vector store"""
    if hits:
        answer = f"🔍 **Réponse pour :** {question}\n\n"
        answer += "J'ai trouvé des informations pertinentes dans nos documents :\n\n"
        
        for i, hit in enumerate(hits, 1):
            source = hit.get('meta', {}).get('source', 'Document interne')
            score = hit.get('score', 0)
            
            answer += f"**{i}. 📄 {source}** (pertinence: {score:.1%})\n"
            answer += f"   {hit.get('text', '')[:200]}...\n\n"
        
        # Ajouter des offres recommandées basées sur la question
        answer += "**💡 Offres recommandées :**\n"
        
        # Détecter le secteur depuis la question
        if "santé" in question.lower() or "médical" in question.lower():
            relevant_offers = [o for o in SAMPLE_OFFERS if o['sector'] == 'Santé']
            for offer in relevant_offers[:2]:
                answer += f"• **{offer['name']}** - {offer['partner']} (Validité: {offer['validity']})\n"
        elif "éducation" in question.lower() or "école" in question.lower():
            relevant_offers = [o for o in SAMPLE_OFFERS if o['sector'] == 'Éducation']
            for offer in relevant_offers[:2]:
                answer += f"• **{offer['name']}** - {offer['partner']} (Validité: {offer['validity']})\n"
        else:
            # Offres par défaut
            for offer in SAMPLE_OFFERS[:3]:
                answer += f"• **{offer['name']}** ({offer['sector']}) - Validité: {offer['validity']}\n"
        
    else:
        answer = f"Je n'ai pas trouvé d'informations spécifiques pour '{question}' dans nos documents.\n\n"
        answer += "**💡 Suggestions :**\n"
        answer += "• Vérifiez l'orthographe des termes techniques\n"
        answer += "• Essayez avec des mots-clés plus généraux\n"
        answer += "• Consultez notre catalogue d'offres dans le menu\n"
    
    return answer

def call_gemini_api(question, context=None, language='fr'):
    """Appeler l'API Gemini - VERSION FINALE FONCTIONNELLE"""
    if not GEMINI_API_KEY:
        return "⚠️ API Gemini non configurée"

    try:
        # ✅ USE THE WORKING MODEL
        model = genai.GenerativeModel('gemini-2.5-flash')

        # Professional prompt for Algeria Telecom
        prompt = f"""Tu es un assistant commercial expert pour Algérie Télécom.
        
Règles:
1. Réponds TOUJOURS en {language}
2. Sois concis, professionnel et utile
3. Si la question concerne une offre commerciale (fibre, mobile, entreprise, etc.), propose des solutions pertinentes basées sur notre catalogue
4. Mentionne des avantages concrets pour le client
5. Si tu ne sais pas, propose de consulter notre site web ou de contacter un commercial au 3000

Question du client: {question}

Réponds maintenant en tant qu'expert Algérie Télécom:"""

        response = model.generate_content(prompt)
        return response.text

    except Exception as e:
        error_msg = str(e)
        if "quota" in error_msg.lower():
            return "⚠️ Limite de requêtes gratuites atteinte. L'assistant sera de retour dans 60 secondes."
        else:
            return f"❌ Erreur technique: {error_msg[:100]}"

# Dans app.py, après call_gemini_api()

def call_gemini_with_rag(question: str, language: str = 'fr') -> str:
    """
    Utiliser Gemini avec RAG (Retrieval-Augmented Generation)
    Combine les infos du vector store avec l'IA Gemini
    """
    try:
        # 1. Rechercher dans le vector store d'abord
        emb = embed_query(question)
        hits = vs.search(emb, top_k=3)
        
        # 2. Construire le contexte à partir des résultats
        context_text = ""
        if hits:
            context_text = "Informations pertinentes trouvées dans nos documents:\n\n"
            for i, hit in enumerate(hits, 1):
                context_text += f"[Document {i}] {hit.get('text', '')[:300]}...\n"
                context_text += f"Source: {hit.get('meta', {}).get('source', 'Document')}\n\n"
        else:
            context_text = "Aucune information spécifique trouvée dans nos documents.\n"
        
        # 3. Appeler Gemini avec le contexte
        model = genai.GenerativeModel('gemini-2.5-flash')
        
        prompt = f"""Tu es un assistant commercial expert pour Algérie Télécom.

CONTEXTE DES DOCUMENTS INTERNES:
{context_text}

RÈGLES:
1. Réponds TOUJOURS en {language}
2. Utilise les informations du contexte si elles sont pertinentes
3. Si les documents ne contiennent pas la réponse, utilise ta connaissance générale d'Algérie Télécom
4. Sois précis, professionnel et orienté solution
5. Propose toujours des offres concrètes quand c'est pertinent

QUESTION DU CLIENT: {question}

Réponds maintenant en tant qu'expert Algérie Télécom, en intégrant les informations du contexte si applicable:"""

        response = model.generate_content(prompt)
        return response.text
        
    except Exception as e:
        error_msg = str(e)
        print(f"❌ Erreur RAG: {error_msg}")
        # Fallback sur Gemini simple
        return call_gemini_api(question, language=language)
# Routes principales
@app.route('/search')
def search():
    """Page de recherche"""
    return render_template('search.html')
@app.route('/dashboard')
def dashboard():
    """Redirige vers la page principale"""
    return render_template('index.html')
@app.route('/')
def index():
    """Page d'accueil avec le chatbot"""
    index_path = os.path.join('templates', 'index.html')
    if not os.path.exists(index_path):
        return '''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Algérie Télécom - Assistant Commercial</title>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <style>
                body {
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    margin: 0;
                    padding: 20px;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    min-height: 100vh;
                    color: white;
                }
                .container {
                    max-width: 1200px;
                    margin: 0 auto;
                }
                header {
                    text-align: center;
                    margin-bottom: 40px;
                }
                h1 {
                    font-size: 2.5em;
                    margin-bottom: 10px;
                }
                .subtitle {
                    font-size: 1.2em;
                    opacity: 0.9;
                }
                .grid {
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
                    gap: 20px;
                    margin-top: 40px;
                }
                .card {
                    background: rgba(255, 255, 255, 0.1);
                    backdrop-filter: blur(10px);
                    border-radius: 15px;
                    padding: 30px;
                    text-decoration: none;
                    color: white;
                    transition: transform 0.3s, background 0.3s;
                    border: 1px solid rgba(255, 255, 255, 0.2);
                }
                .card:hover {
                    transform: translateY(-5px);
                    background: rgba(255, 255, 255, 0.2);
                }
                .card h2 {
                    margin-top: 0;
                    display: flex;
                    align-items: center;
                    gap: 10px;
                }
                .card p {
                    opacity: 0.9;
                    line-height: 1.6;
                }
                .icon {
                    font-size: 1.5em;
                }
                .stats {
                    display: flex;
                    justify-content: space-around;
                    flex-wrap: wrap;
                    gap: 20px;
                    margin-top: 40px;
                }
                .stat-item {
                    text-align: center;
                    background: rgba(255, 255, 255, 0.1);
                    padding: 20px;
                    border-radius: 10px;
                    min-width: 150px;
                }
                .stat-value {
                    font-size: 2em;
                    font-weight: bold;
                    display: block;
                }
                .stat-label {
                    font-size: 0.9em;
                    opacity: 0.8;
                }
            </style>
        </head>
        <body>
            <div class="container">
                <header>
                    <h1>🤖 Assistant Commercial Algérie Télécom (Gemini)</h1>
                    <p class="subtitle">Plateforme intelligente pour la gestion des offres commerciales</p>
                </header>
                
                <div class="grid">
                    <a href="/assistant" class="card">
                        <h2><span class="icon">🤖</span> Assistant IA Gemini</h2>
                        <p>Chattez avec notre assistant IA pour découvrir nos offres et obtenir des recommandations personnalisées.</p>
                    </a>
                    
                    <a href="/dashboard" class="card">
                        <h2><span class="icon">📊</span> Dashboard</h2>
                        <p>Visualisez les statistiques et performances de vos offres commerciales en temps réel.</p>
                    </a>
                    
                    <a href="/search" class="card">
                        <h2><span class="icon">🔍</span> Recherche</h2>
                        <p>Recherchez des offres par secteur, partenaire ou mots-clés avec notre moteur de recherche avancé.</p>
                    </a>
                    
                    <a href="/history" class="card">
                        <h2><span class="icon">📜</span> Historique</h2>
                        <p>Consultez l'historique de vos conversations et recherches précédentes.</p>
                    </a>
                </div>
                
                <div class="stats">
                    <div class="stat-item">
                        <span class="stat-value">''' + str(len(SAMPLE_OFFERS)) + '''</span>
                        <span class="stat-label">Offres actives</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-value">42</span>
                        <span class="stat-label">Conventions</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-value">28</span>
                        <span class="stat-label">Partenaires</span>
                    </div>
                    <div class="stat-item">
                        <span class="stat-value">94%</span>
                        <span class="stat-label">Taux de succès</span>
                    </div>
                </div>
                
                <footer style="margin-top: 40px; text-align: center; opacity: 0.7;">
                    <p>© 2024 Algérie Télécom - Assistant Commercial avec Gemini API</p>
                </footer>
            </div>
        </body>
        </html>
        '''
    return render_template('index.html')

@app.route('/api/chat', methods=['POST'])
def chat_api():
    """API pour le chatbot avec support RAG et format hackathon"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "error": "JSON manquant"}), 400

        # --- Format simple assistant.html ou RAG ---
        if 'message' in data:
            question = data['message']
            language = data.get('language', 'fr')
            use_rag = data.get('use_rag', True)

            if use_rag:
                answer = call_gemini_with_rag(question, language=language)
                method = "gemini_rag"
            else:
                answer = call_gemini_api(question, language=language)
                method = "gemini_pure"

            return jsonify({
                "success": True,
                "reply": answer,
                "question": question,
                "method": method
            })

        # --- Format hackathon ---
        elif 'question' in data:
            equipe = data.get('equipe', 'default_team')
            questions_data = data['question']
            responses = {}

            for categorie_id, questions in questions_data.items():
                responses[categorie_id] = {}
                for q_id, question in questions.items():
                    answer = call_gemini_api(question, language='fr')
                    responses[categorie_id][q_id] = answer

            return jsonify({
                "equipe": equipe,
                "reponses": responses
            })

        # --- JSON invalide ---
        else:
            return jsonify({"success": False, "error": "Format JSON invalide"}), 400

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
@app.route('/assistant')
def assistant():
    """Page dédiée à l'assistant IA en plein écran"""
    assistant_path = os.path.join('templates', 'assistant.html')
    if not os.path.exists(assistant_path):
        return '''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Assistant IA - Algérie Télécom</title>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <style>
                body {
                    margin: 0;
                    padding: 0;
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
                    height: 100vh;
                    overflow: hidden;
                }
                .container {
                    display: flex;
                    height: 100vh;
                }
                .sidebar {
                    width: 300px;
                    background: white;
                    padding: 20px;
                    box-shadow: 2px 0 10px rgba(0,0,0,0.1);
                    overflow-y: auto;
                }
                .chat-container {
                    flex: 1;
                    display: flex;
                    flex-direction: column;
                    padding: 20px;
                }
                .chat-header {
                    text-align: center;
                    margin-bottom: 20px;
                    padding-bottom: 20px;
                    border-bottom: 1px solid #e0e0e0;
                }
                .chat-header h1 {
                    margin: 0;
                    color: #333;
                }
                .chat-header p {
                    color: #666;
                    margin: 5px 0 0 0;
                }
                .chat-messages {
                    flex: 1;
                    overflow-y: auto;
                    padding: 20px;
                    background: white;
                    border-radius: 10px;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                    margin-bottom: 20px;
                }
                .message {
                    margin-bottom: 15px;
                    padding: 10px 15px;
                    border-radius: 15px;
                    max-width: 80%;
                    word-wrap: break-word;
                }
                .user-message {
                    background: #4285f4;
                    color: white;
                    margin-left: auto;
                }
                .bot-message {
                    background: #f0f0f0;
                    color: #333;
                    margin-right: auto;
                }
                .input-container {
                    display: flex;
                    gap: 10px;
                }
                #message-input {
                    flex: 1;
                    padding: 15px;
                    border: 2px solid #4285f4;
                    border-radius: 25px;
                    font-size: 16px;
                    outline: none;
                }
                #send-button {
                    padding: 15px 30px;
                    background: #4285f4;
                    color: white;
                    border: none;
                    border-radius: 25px;
                    cursor: pointer;
                    font-size: 16px;
                    transition: background 0.3s;
                }
                #send-button:hover {
                    background: #3367d6;
                }
                .offers-list {
                    margin-top: 20px;
                }
                .offer-item {
                    background: #f8f9fa;
                    padding: 15px;
                    margin-bottom: 10px;
                    border-radius: 8px;
                    border-left: 4px solid #4285f4;
                }
                .offer-title {
                    font-weight: bold;
                    color: #333;
                }
                .offer-desc {
                    color: #666;
                    font-size: 0.9em;
                    margin: 5px 0;
                }
                .offer-meta {
                    font-size: 0.8em;
                    color: #888;
                    display: flex;
                    justify-content: space-between;
                }
                .gemini-badge {
                    background: #4285f4;
                    color: white;
                    padding: 5px 10px;
                    border-radius: 20px;
                    font-size: 0.8em;
                    display: inline-block;
                    margin-top: 10px;
                }
            </style>
        </head>
        <body>
            <div class="container">
                <div class="sidebar">
                    <h2>📋 Offres Populaires</h2>
                    <div class="offers-list" id="offers-list">
                        <!-- Les offres seront chargées ici -->
                    </div>
                    <div class="gemini-badge">Powered by Google Gemini</div>
                </div>
                <div class="chat-container">
                    <div class="chat-header">
                        <h1>🤖 Assistant Commercial Algérie Télécom</h1>
                        <p>Posez-moi vos questions sur nos offres commerciales (Gemini AI)</p>
                    </div>
                    <div class="chat-messages" id="chat-messages">
                        <div class="message bot-message">
                            Bonjour ! Je suis votre assistant commercial Algérie Télécom, alimenté par Google Gemini. Comment puis-je vous aider aujourd'hui ?
                        </div>
                    </div>
                    <div class="input-container">
                        <input type="text" id="message-input" placeholder="Posez votre question ici..." autocomplete="off">
                        <button id="send-button">Envoyer</button>
                    </div>
                </div>
            </div>
            <script>
                document.getElementById('send-button').addEventListener('click', sendMessage);
                document.getElementById('message-input').addEventListener('keypress', function(e) {
                    if (e.key === 'Enter') sendMessage();
                });
                
                // Charger les offres au démarrage
                loadOffers();
                
                async function loadOffers() {
                    try {
                        const response = await fetch('/api/offers');
                        const data = await response.json();
                        const offersList = document.getElementById('offers-list');
                        
                        data.offers.forEach(offer => {
                            const offerElement = document.createElement('div');
                            offerElement.className = 'offer-item';
                            offerElement.innerHTML = `
                                <div class="offer-title">${offer.name}</div>
                                <div class="offer-desc">${offer.description}</div>
                                <div class="offer-meta">
                                    <span>${offer.sector}</span>
                                    <span>${offer.type}</span>
                                </div>
                            `;
                            offersList.appendChild(offerElement);
                        });
                    } catch (error) {
                        console.error('Erreur lors du chargement des offres:', error);
                    }
                }
                
                async function sendMessage() {
                    const input = document.getElementById('message-input');
                    const message = input.value.trim();
                    
                    if (!message) return;
                    
                    // Ajouter le message de l'utilisateur
                    addMessage(message, 'user');
                    input.value = '';
                    
                    try {
                        const response = await fetch('/api/chat', {
                            method: 'POST',
                            headers: {
                                'Content-Type': 'application/json'
                            },
                            body: JSON.stringify({
                                message: message,
                                language: 'fr'
                            })
                        });
                        
                        const data = await response.json();
                        
                        if (data.success) {
                            addMessage(data.reply, 'bot');
                        } else {
                            addMessage('Désolé, une erreur est survenue. Veuillez réessayer.', 'bot');
                        }
                    } catch (error) {
                        console.error('Erreur:', error);
                        addMessage('Erreur de connexion. Veuillez vérifier votre connexion internet.', 'bot');
                    }
                }
                
                function addMessage(text, sender) {
                    const messagesDiv = document.getElementById('chat-messages');
                    const messageDiv = document.createElement('div');
                    messageDiv.className = `message ${sender}-message`;
                    messageDiv.textContent = text;
                    messagesDiv.appendChild(messageDiv);
                    messagesDiv.scrollTop = messagesDiv.scrollHeight;
                }
            </script>
        </body>
        </html>
        '''
    return render_template('assistant.html')

# ... [KEEP ALL OTHER ROUTES THE SAME AS BEFORE: dashboard, search, history, test] ...

# API Routes
@app.route('/api/search', methods=['POST'])
def semantic_search():
    """Recherche sémantique dans les documents"""
    try:
        data = request.get_json()
        query = data.get('query', '')
        
        if not query:
            return jsonify({"error": "Aucune requête fournie"}), 400
        
        # Recherche dans le vector store
        emb = embed_query(query)
        hits = vs.search(emb, top_k=10)
        
        # Formater les résultats
        results = []
        for hit in hits:
            result = {
                'text': hit.get('text', ''),
                'source': hit.get('meta', {}).get('source', 'Document'),
                'type': hit.get('meta', {}).get('type', 'Général'),
                'score': float(hit.get('score', 0)),
                'date': '2024'
            }
            results.append(result)
        
        return jsonify({
            "status": "success",
            "query": query,
            "count": len(results),
            "results": results
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/analyze', methods=['POST'])
def analyze_search():
    """Analyser les résultats de recherche avec Gemini"""
    try:
        data = request.get_json()
        query = data.get('query', '')
        results = data.get('results', [])
        
        if not GEMINI_API_KEY:
            return jsonify({"analysis": "L'analyse IA nécessite une clé Gemini."})
        
        # Préparer le contexte pour Gemini
        context = f"Requête de recherche: {query}\n\n"
        context += "Résultats trouvés:\n"
        
        for i, result in enumerate(results[:3], 1):
            context += f"{i}. {result.get('source', 'Document')}: {result.get('text', '')[:200]}...\n"
        
        # Demander une analyse à Gemini
        analysis = call_gemini_api(
            f"Analyse ces résultats de recherche pour la requête '{query}'. "
            f"Donne un insight bref sur ce que l'utilisateur cherche réellement. "
            f"Suggestions de recherches connexes. Maximum 3 phrases.",
            context
        )
        
        return jsonify({
            "status": "success",
            "analysis": analysis[:300]  # Limiter la longueur
        })
        
    except Exception as e:
        return jsonify({"analysis": f"Analyse non disponible: {str(e)[:100]}"})
@app.route('/api/index', methods=['POST'])
def index_pdf_api():
    """API pour indexer un PDF"""
    if 'file' not in request.files:
        return jsonify({"error": "No file provided"}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400
    
    if not file.filename.lower().endswith('.pdf'):
        return jsonify({"error": "File must be a PDF"}), 400
    
    # Sauvegarder le fichier
    filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}"
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    file.save(filepath)
    
    try:
        # Indexer le PDF
        index_pdf(filepath, vs, source_name=filename)
        vs.save()
        
        return jsonify({
            "status": "success",
            "message": "PDF indexé avec succès",
            "file": filename,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/ask', methods=['POST'])
def ask_question():
    """API pour poser une question au chatbot"""
    try:
        data = request.get_json()
        if not data or 'question' not in data:
            return jsonify({"error": "No question provided"}), 400
        
        question = data['question']
        
        # Déterminer quelle méthode utiliser
        use_ai = data.get('use_ai', True)  # Par défaut utiliser l'IA
        
        if not use_ai:
            # Option 1: Utiliser le vector store existant
            emb = embed_query(question)
            hits = vs.search(emb, top_k=3)
            answer = build_answer_from_hits(question, hits)
            method = "vector_store"
        else:
            # Option 2: Utiliser Gemini IA
            context = data.get('context', {})
            answer = call_gemini_api(question, context)
            method = "gemini_ai"
        
        return jsonify({
            "status": "success",
            "question": question,
            "answer": answer,
            "method": method,
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/gemini', methods=['POST'])
def gemini_proxy():
    """Proxy pour l'API Gemini (pour le frontend)"""
    try:
        data = request.get_json()
        
        if not GEMINI_API_KEY:
            return jsonify({"error": "API key not configured"}), 500
        
        question = data.get('question', '')
        if not question:
            return jsonify({"error": "No question provided"}), 400
        
        # Utiliser notre fonction Gemini
        answer = call_gemini_api(question)
        
        return jsonify({
            "status": "success",
            "answer": answer
        })
        
    except Exception as e:
        return jsonify({"error": f"Internal error: {str(e)}"}), 500

@app.route('/api/offers')
def get_offers_api():
    """API pour récupérer les offres"""
    sector = request.args.get('sector', '')
    
    if sector:
        filtered = [o for o in SAMPLE_OFFERS if o['sector'] == sector]
    else:
        filtered = SAMPLE_OFFERS
    
    return jsonify({
        "status": "success",
        "count": len(filtered),
        "offers": filtered
    })

@app.route('/api/stats')
def get_stats():
    """API pour les statistiques du dashboard"""
    return jsonify({
        "total_offers": len(SAMPLE_OFFERS),
        "indexed_documents": 42,
        "avg_response_time": "1.8 seconds",
        "success_rate": "92%",
        "active_users": 156,
        "queries_today": 42,
        "ai_provider": "Google Gemini"
    })

# Route pour servir les fichiers statiques
@app.route('/static/<path:filename>')
def serve_static(filename):
    return send_from_directory('static', filename)

if __name__ == '__main__':
    print("=" * 60)
    print("🤖 ASSISTANT COMMERCIAL ALGÉRIE TÉLÉCOM (GEMINI)")
    print("=" * 60)
    print("🌐 Interface principale: http://127.0.0.1:5000")
    print("🤖 Assistant IA Gemini: http://127.0.0.1:5000/assistant")
    print("📊 Dashboard: http://127.0.0.1:5000/dashboard")
    print("🔍 Recherche: http://127.0.0.1:5000/search")
    print("📜 Historique: http://127.0.0.1:5000/history")
    print("🧪 Test API: http://127.0.0.1:5000/test")
    print("=" * 60)
    
    # Vérifier la clé Gemini
    if not GEMINI_API_KEY:
        print("⚠️  GEMINI_API_KEY non configurée dans le .env")
        print("   L'IA Gemini ne fonctionnera pas sans cette clé")
        print("   Obtenez une clé gratuite sur: https://makersuite.google.com/app/apikey")
    else:
        print("✅ Clé Gemini détectée")
    
    print("=" * 60)
    
    app.run(debug=True, host='0.0.0.0', port=5000)