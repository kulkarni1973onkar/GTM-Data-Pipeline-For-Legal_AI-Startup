"""
A/B experiment assignment deterministically.
"""
import hashlib
from typing import Dict, Any

class ExperimentAssigner:
    """Assigns leads to email campaign variants."""
    
    def __init__(self, config: Dict[str, Any]):
        self.experiments = config.get("experiments", {}).get("email_variants", {})
        self.variants = list(self.experiments.keys())
        
    def assign(self, firm: Dict[str, Any]) -> str:
        """
        Assign a campaign variant deterministically via hash of firm_id.
        """
        if not self.variants:
            return "default"
            
        firm_id = firm.get("firm_id", "")
        hash_val = int(hashlib.md5(firm_id.encode('utf-8')).hexdigest(), 16)
        index = hash_val % len(self.variants)
        return self.variants[index]
