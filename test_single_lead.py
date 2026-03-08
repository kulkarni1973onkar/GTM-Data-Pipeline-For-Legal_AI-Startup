import json
import yaml
from api_client import RobustAPIClient  # type: ignore
from enricher import Enricher  # type: ignore
from scorer import ICPScorer  # type: ignore
from router import Router  # type: ignore
from experiment import ExperimentAssigner  # type: ignore

def test_single_pipeline_run():
    with open("config.yaml", "r") as f:
         config = yaml.safe_load(f)
         
    client = RobustAPIClient(base_url="http://localhost:8000")
    enricher = Enricher(client)
    scorer = ICPScorer(config)
    router = Router(config)
    experimenter = ExperimentAssigner(config)

    # 1. Fetch exactly 1 firm
    try:
        response = client.get("/firms?page=1&per_page=1")
        firm = response.json()["items"][0]
        firm_id = firm["id"]
        
        # 2. Enrich it
        firm_data = enricher.fetch_firmographic(firm_id)
        if not firm_data:
            print("Failed to enrich firmographic data.")
            return
            
        contact_data = enricher.fetch_contact(firm_id)
        firm_data["contact"] = contact_data or {}
        
        # 3. Score & Route it
        score = scorer.score(firm_data)
        route = router.route(firm_data, score)
        variant = experimenter.assign(firm_data)
        
        firm_data["icp_score"] = score
        firm_data["route"] = route
        firm_data["email_variant"] = variant
        
        print("\n=== FULLY PROCESSED SINGLE LEAD ===")
        print(json.dumps(firm_data, indent=2))
        print("===================================\n")
        
    finally:
        client.close()

if __name__ == "__main__":
    test_single_pipeline_run()
