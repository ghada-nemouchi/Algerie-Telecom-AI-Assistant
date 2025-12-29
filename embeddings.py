from sentence_transformers import SentenceTransformer
import numpy as np
from typing import List, Union
import torch

class EmbeddingModel:
    """Modèle d'embeddings pour Algérie Télécom"""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialiser le modèle d'embeddings
        
        Args:
            model_name: Nom du modèle SentenceTransformer
        """
        self.model_name = model_name
        self.model = None
        self.dim = 384  # Dimension pour all-MiniLM-L6-v2
        
        try:
            # Charger le modèle avec gestion d'erreur
            self.model = SentenceTransformer(model_name)
            print(f"✅ Modèle d'embeddings chargé: {model_name}")
            print(f"   Dimension: {self.dim}")
            print(f"   Device: {self.model.device}")
        except Exception as e:
            print(f"❌ Erreur lors du chargement du modèle: {e}")
            print("⚠️ Tentative de chargement avec une taille réduite...")
            try:
                self.model = SentenceTransformer('paraphrase-MiniLM-L3-v2')
                self.dim = 384
                print(f"✅ Modèle de secours chargé")
            except:
                print("❌ Impossible de charger aucun modèle d'embeddings")
    
    def embed_text(self, text: Union[str, List[str]]) -> np.ndarray:
        """
        Convertir du texte en embeddings
        
        Args:
            text: Texte ou liste de textes
            
        Returns:
            Array numpy des embeddings
        """
        if self.model is None:
            raise ValueError("Modèle d'embeddings non chargé")
        
        # Si c'est une chaîne unique, la mettre dans une liste
        if isinstance(text, str):
            text = [text]
        
        # Générer les embeddings
        with torch.no_grad():
            embeddings = self.model.encode(
                text,
                convert_to_numpy=True,
                normalize_embeddings=True,  # Important pour FAISS
                show_progress_bar=False
            )
        
        return embeddings
    
    def get_dimension(self) -> int:
        """Retourner la dimension des embeddings"""
        return self.dim
    
    def is_loaded(self) -> bool:
        """Vérifier si le modèle est chargé"""
        return self.model is not None

# Instance globale pour réutilisation
_embedding_model = None

def get_embedding_model():
    """Obtenir l'instance globale du modèle d'embeddings"""
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = EmbeddingModel()
    return _embedding_model

def embed_query(query: str) -> np.ndarray:
    """
    Fonction utilitaire pour embedder une requête
    
    Args:
        query: Texte de la requête
        
    Returns:
        Embedding de la requête
    """
    model = get_embedding_model()
    if not model.is_loaded():
        # Fallback simple si pas de modèle
        print("⚠️ Modèle d'embeddings non disponible, utilisation d'un fallback")
        return np.random.randn(1, 384).astype('float32')
    
    return model.embed_text(query)

def embed_documents(documents: List[str]) -> np.ndarray:
    """
    Fonction utilitaire pour embedder plusieurs documents
    
    Args:
        documents: Liste de textes
        
    Returns:
        Embeddings des documents
    """
    model = get_embedding_model()
    if not model.is_loaded():
        raise ValueError("Modèle d'embeddings non disponible")
    
    return model.embed_text(documents)