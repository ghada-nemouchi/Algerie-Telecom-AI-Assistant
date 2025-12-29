import json
import numpy as np
import faiss
import os
from typing import List, Dict, Any
import pickle

class VectorStore:
    """Gestionnaire de base de données vectorielle FAISS pour Algérie Télécom"""
    
    def __init__(self, dim: int = 384, path: str = "faiss_index"):
        """
        Initialiser le vector store
        
        Args:
            dim: Dimension des embeddings (384 pour all-MiniLM-L6-v2)
            path: Chemin pour sauvegarder l'index
        """
        self.dim = dim
        self.path = path
        self.index = None
        self.metadata = []
        
        # Créer le dossier s'il n'existe pas
        os.makedirs(path, exist_ok=True)
        
        # Chemins des fichiers
        self.index_path = os.path.join(path, "index.faiss")
        self.metadata_path = os.path.join(path, "index.json")
    
    def init_index(self):
        """Initialiser un nouvel index FAISS"""
        # Index plat avec distance cosinus
        self.index = faiss.IndexFlatIP(self.dim)
        self.metadata = []
        print(f"✅ Nouvel index FAISS initialisé (dimension: {self.dim})")
    
    def add(self, embeddings: np.ndarray, metadatas: List[Dict[str, Any]]):
        """
        Ajouter des embeddings avec métadonnées
        
        Args:
            embeddings: Array numpy des embeddings
            metadatas: Liste de dictionnaires de métadonnées
        """
        if self.index is None:
            self.init_index()
        
        # Normaliser les embeddings pour la similarité cosinus
        faiss.normalize_L2(embeddings)
        
        # Ajouter à l'index
        self.index.add(embeddings)
        
        # Ajouter les métadonnées
        self.metadata.extend(metadatas)
        print(f"✅ {len(embeddings)} documents ajoutés au vector store")
    
    def search(self, query_embedding: np.ndarray, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Rechercher les documents les plus similaires
        
        Args:
            query_embedding: Embedding de la requête
            top_k: Nombre de résultats à retourner
            
        Returns:
            Liste des hits avec scores et métadonnées
        """
        if self.index is None or self.index.ntotal == 0:
            return []
        
        # Normaliser l'embedding de la requête
        query_embedding = query_embedding.reshape(1, -1)
        faiss.normalize_L2(query_embedding)
        
        # Rechercher dans l'index
        scores, indices = self.index.search(query_embedding, top_k)
        
        # Construire les résultats
        hits = []
        for score, idx in zip(scores[0], indices[0]):
            if idx != -1 and idx < len(self.metadata):
                hit = {
                    'score': float(score),
                    'text': self.metadata[idx].get('text', ''),
                    'meta': self.metadata[idx]
                }
                hits.append(hit)
        
        return hits
    
    def save(self):
        """Sauvegarder l'index et les métadonnées"""
        if self.index is not None:
            # Sauvegarder l'index FAISS
            faiss.write_index(self.index, self.index_path)
            
            # Sauvegarder les métadonnées
            with open(self.metadata_path, 'w', encoding='utf-8') as f:
                json.dump(self.metadata, f, ensure_ascii=False, indent=2)
            
            print(f"✅ Vector store sauvegardé: {self.index.ntotal} documents")
    
    def load(self) -> bool:
        """
        Charger l'index et les métadonnées existants
        
        Returns:
            True si chargement réussi, False sinon
        """
        if os.path.exists(self.index_path) and os.path.exists(self.metadata_path):
            try:
                # Charger l'index FAISS
                self.index = faiss.read_index(self.index_path)
                
                # Charger les métadonnées
                with open(self.metadata_path, 'r', encoding='utf-8') as f:
                    self.metadata = json.load(f)
                
                print(f"✅ Vector store chargé: {self.index.ntotal} documents")
                return True
            except Exception as e:
                print(f"❌ Erreur lors du chargement: {e}")
                self.init_index()
                return False
        else:
            print("ℹ️ Aucun index existant, initialisation d'un nouveau")
            self.init_index()
            return True
    
    def get_stats(self) -> Dict[str, Any]:
        """Obtenir les statistiques du vector store"""
        if self.index is None:
            return {"total_documents": 0, "dimension": self.dim}
        
        return {
            "total_documents": self.index.ntotal,
            "dimension": self.dim,
            "metadata_count": len(self.metadata),
            "index_type": "FAISS FlatIP",
            "path": self.path
        }

    def clear(self):
        """Effacer tout le contenu du vector store"""
        self.init_index()
        print("✅ Vector store effacé")