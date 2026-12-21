"""AIService : la brique IA encapsulée dans une classe réutilisable (livrable de la séance 3).

Elle charge les modèles une seule fois, puis analyse un contrat et renvoie un résultat validé par
Pydantic. Les analyses sont exécutées une par une (verrou) : le GPU ne traite qu'un modèle à la fois."""
import threading

from app import llm
from app.embeddings import get_model
from app.pipeline import ContractAnalyzer
from app.schemas import ContractAnalysis


class AIService:
    def __init__(self, warm_up: bool = True):
        self._analyzer = ContractAnalyzer()
        self._lock = threading.Lock()
        if warm_up:
            get_model().encode(["préchauffage"])  # modèle d'embeddings en mémoire GPU
            llm.warm_up()  # LLM chargé dans Ollama

    def analyze(self, text: str, mode: str = "client") -> ContractAnalysis:
        """Lève InvalidInputError (contrat inexploitable) ou LLMUnavailableError (LLM injoignable)."""
        with self._lock:
            return self._analyzer.analyze_text(text, mode=mode)
