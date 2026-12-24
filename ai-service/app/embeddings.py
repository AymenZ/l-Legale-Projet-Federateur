"""Modèle d'embeddings (BGE-M3, 1024 dimensions), chargé une seule fois par processus."""
from functools import lru_cache

from app.config import settings

# Pas de modèle E5 ici : BGE-M3 n'exige aucun préfixe "query: " / "passage: ".
EMBEDDING_MODEL_NAME = settings.embedding_model_name
MAX_SEQ_LENGTH = 512  # tokens ; les articles plus longs sont tronqués pour l'embedding


@lru_cache(maxsize=1)
def get_model():
    import torch
    from sentence_transformers import SentenceTransformer

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = SentenceTransformer(EMBEDDING_MODEL_NAME, device=device)
    model.max_seq_length = MAX_SEQ_LENGTH
    if device == "cuda":
        model.half()  # float16 : environ 2x plus rapide, qualité équivalente pour la recherche
    return model


def embed(texts: list[str], batch_size: int = 32) -> list[list[float]]:
    """Retourne des vecteurs normalisés (similarité cosinus = produit scalaire)."""
    vectors = get_model().encode(
        texts, batch_size=batch_size, normalize_embeddings=True, show_progress_bar=False
    )
    return vectors.tolist()
