import PyPDF2
from typing import List, Dict, Any
import os
from embeddings import embed_documents, get_embedding_model
import re

def extract_text_from_pdf(pdf_path: str, chunk_size: int = 1000) -> List[Dict[str, Any]]:
    """
    Extraire et chunker le texte d'un PDF
    
    Args:
        pdf_path: Chemin du fichier PDF
        chunk_size: Taille des chunks en caractères
        
    Returns:
        Liste de chunks avec métadonnées
    """
    chunks = []
    
    try:
        # Ouvrir le PDF
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            
            # Extraire tout le texte
            full_text = ""
            for page_num, page in enumerate(pdf_reader.pages):
                page_text = page.extract_text()
                if page_text:
                    full_text += f"\n--- Page {page_num + 1} ---\n{page_text}"
            
            # Nettoyer le texte
            full_text = re.sub(r'\s+', ' ', full_text).strip()
            
            # Découper en chunks
            for i in range(0, len(full_text), chunk_size):
                chunk_text = full_text[i:i + chunk_size]
                
                # S'assurer qu'on ne coupe pas un mot
                if i + chunk_size < len(full_text):
                    last_space = chunk_text.rfind(' ')
                    if last_space != -1:
                        chunk_text = chunk_text[:last_space]
                
                if chunk_text.strip():
                    chunk = {
                        'text': chunk_text,
                        'source': os.path.basename(pdf_path),
                        'page': (i // chunk_size) + 1,
                        'chunk_id': f"{os.path.basename(pdf_path)}_chunk_{len(chunks)+1}"
                    }
                    chunks.append(chunk)
            
            print(f"✅ PDF extrait: {len(chunks)} chunks créés")
            return chunks
            
    except Exception as e:
        print(f"❌ Erreur lors de l'extraction du PDF: {e}")
        return []

def index_pdf(pdf_path: str, vector_store, source_name: str = None):
    """
    Indexer un PDF dans le vector store
    
    Args:
        pdf_path: Chemin du fichier PDF
        vector_store: Instance de VectorStore
        source_name: Nom personnalisé pour la source
    """
    # Vérifier que le fichier existe
    if not os.path.exists(pdf_path):
        print(f"❌ Fichier non trouvé: {pdf_path}")
        return False
    
    # Vérifier que le modèle d'embeddings est chargé
    model = get_embedding_model()
    if not model.is_loaded():
        print("❌ Modèle d'embeddings non chargé")
        return False
    
    print(f"📄 Indexation du PDF: {pdf_path}")
    
    # Extraire le texte
    chunks = extract_text_from_pdf(pdf_path)
    
    if not chunks:
        print("❌ Aucun texte extrait du PDF")
        return False
    
    # Préparer les textes et métadonnées
    texts = [chunk['text'] for chunk in chunks]
    metadatas = chunks
    
    # Utiliser le nom personnalisé si fourni
    if source_name:
        for metadata in metadatas:
            metadata['source'] = source_name
    
    try:
        # Générer les embeddings
        print(f"🧠 Génération des embeddings pour {len(texts)} chunks...")
        embeddings = embed_documents(texts)
        
        # Ajouter au vector store
        vector_store.add(embeddings, metadatas)
        
        # Sauvegarder
        vector_store.save()
        
        print(f"✅ PDF indexé avec succès: {len(chunks)} chunks ajoutés")
        return True
        
    except Exception as e:
        print(f"❌ Erreur lors de l'indexation: {e}")
        return False

def index_text_documents(texts: List[str], metadatas: List[Dict[str, Any]], vector_store):
    """
    Indexer des documents texte directement
    
    Args:
        texts: Liste des textes
        metadatas: Liste des métadonnées correspondantes
        vector_store: Instance de VectorStore
    """
    if len(texts) != len(metadatas):
        print("❌ Nombre de textes et métadonnées incompatible")
        return False
    
    try:
        # Générer les embeddings
        print(f"🧠 Génération des embeddings pour {len(texts)} documents...")
        embeddings = embed_documents(texts)
        
        # Ajouter au vector store
        vector_store.add(embeddings, metadatas)
        
        # Sauvegarder
        vector_store.save()
        
        print(f"✅ {len(texts)} documents indexés avec succès")
        return True
        
    except Exception as e:
        print(f"❌ Erreur lors de l'indexation: {e}")
        return False

# Données d'exemple pour Algérie Télécom (à indexer au démarrage)
SAMPLE_DOCUMENTS = [
    {
        "text": "Algérie Télécom offre des solutions fibre optique jusqu'à 1 Gbps pour les particuliers et entreprises. Les forfaits incluent la télévision IP et la téléphonie fixe.",
        "source": "Catalogue_Offres_2024",
        "type": "Fibre"
    },
    {
        "text": "Pour les entreprises, Algérie Télécom propose des solutions SD-WAN avec qualité de service garantie et sécurité renforcée. Support technique 24/7 inclus.",
        "source": "Guide_Entreprises",
        "type": "Solution Cloud"
    },
    {
        "text": "Le système NGBSS (New Generation Business Support System) permet aux agents de gérer les abonnements, facturation et support client de manière unifiée.",
        "source": "Guide_Agent_NGBSS",
        "type": "Documentation Technique"
    },
    {
        "text": "Offres mobiles: Forfaits data jusqu'à 100 Go, appels illimités vers Algérie Télécom, et roaming international dans 50 pays.",
        "source": "Catalogue_Mobile_2024",
        "type": "Mobile"
    }
]

def init_sample_data(vector_store):
    """Initialiser le vector store avec des données d'exemple"""
    if vector_store.index is None or vector_store.index.ntotal == 0:
        print("📚 Ajout des documents d'exemple Algérie Télécom...")
        
        texts = [doc["text"] for doc in SAMPLE_DOCUMENTS]
        metadatas = SAMPLE_DOCUMENTS
        
        return index_text_documents(texts, metadatas, vector_store)
    
    return True