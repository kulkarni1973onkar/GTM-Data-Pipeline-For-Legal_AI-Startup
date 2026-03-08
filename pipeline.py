"""
Main pipeline orchestrator for GTM data processing.
"""
import yaml
import logging
from typing import Any, List, Dict

from api_client import RobustAPIClient

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

def load_config(config_path: str) -> Dict[str, Any]:
    with open(config_path, "r") as f:
        return yaml.safe_load(f)

def fetch_all_firms(client: RobustAPIClient) -> List[Dict[str, Any]]:
    logger.info("Starting ingestion of firms...")
    firms = []
    page = 1
    while True:
        logger.info(f"Fetching page {page} of firms...")
        response = client.get(f"/firms?page={page}&per_page=10")
        if not response:
            break
        data = response.json()
        items = data.get("items", [])
        if not items:
            break
        firms.extend(items)
        if page >= data.get("total_pages", 1):
            break
        page += 1
    logger.info(f"Ingested {len(firms)} total firm records.")
    return firms

def deduplicate_firms(firms: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    logger.info("Deduplicating firms...")
    seen_domains = set()
    unique_firms = []
    
    for firm in firms:
        domain = firm.get("domain", "").lower().strip()
        if not domain:
            # Fallback to name if domain is missing
            domain = firm.get("name", "").lower().strip()
            
        if domain not in seen_domains:
            seen_domains.add(domain)
            unique_firms.append(firm)
        else:
            logger.info(f"Duplicate removed: {firm.get('name')} ({firm.get('domain')})")
            
    logger.info(f"Retained {len(unique_firms)} unique firms after deduplication.")
    return unique_firms

def run_pipeline(config_path: str) -> Any:
    """
    Run the complete GTM data pipeline.
    """
    config = load_config(config_path)
    base_url = config.get("apis", {}).get("enrichment", {}).get("base_url", "http://localhost:8000")
    
    client = RobustAPIClient(base_url=base_url)
    
    try:
        # Phase 2: Ingestion & Deduplication
        raw_firms = fetch_all_firms(client)
        unique_firms = deduplicate_firms(raw_firms)
        
        # Phase 3: Enrichment
        logger.info("Starting enrichment phase...")
        from enricher import Enricher
        enricher = Enricher(client)
        enriched_firms = []
        
        for firm in unique_firms:
            firm_id = firm["id"]
            firm_data = enricher.fetch_firmographic(firm_id)
            contact_data = enricher.fetch_contact(firm_id)
            
            if not firm_data:
                logger.warning(f"Skipping firm {firm_id} due to missing firmographic data")
                continue
                
            firm_data["contact"] = contact_data or {}
            enriched_firms.append(firm_data)
        
        logger.info(f"Successfully enriched {len(enriched_firms)} firms.")
        
        # Phase 4: Scoring, Routing, & Experimentation
        logger.info("Starting scoring and routing phase...")
        from scorer import ICPScorer
        from router import Router
        from experiment import ExperimentAssigner
        import json
        
        scorer = ICPScorer(config)
        router = Router(config)
        experimenter = ExperimentAssigner(config)
        
        processed_leads = []
        for firm in enriched_firms:
            score = scorer.score(firm)
            route = router.route(firm, score)
            variant = experimenter.assign(firm)
            
            firm["icp_score"] = score
            firm["route"] = route
            firm["email_variant"] = variant
            
            # --- Quick Preview --- 
            if len(processed_leads) == 0:
                print("\n=== RAW LEAD PREVIEW ===")
                print(json.dumps(firm, indent=2))
                print("========================\n")
            
            processed_leads.append(firm)
            
        logger.info("Phase 4 complete. Leads scored and assigned.")

        # Phase 5: Webhook Delivery
        logger.info("Starting webhook delivery phase...")
        from webhook import WebhookClient
        webhook_client = WebhookClient(config)
        
        success_count = 0
        try:
            for lead in processed_leads:
                crm_success = webhook_client.fire_crm(lead)
                
                email_payload = {
                    "firm_id": lead.get("firm_id"),
                    "email_variant": lead.get("email_variant"),
                    "contact": lead.get("contact")
                }
                email_success = webhook_client.fire_email(email_payload)
                
                if crm_success and email_success:
                    success_count += 1
        finally:
            webhook_client.close()
            
        logger.info(f"Pipeline complete. Successfully delivered {success_count}/{len(processed_leads)} leads.")
        
        # --- ADDED: Print a sample of the output to the terminal ---
        import json
        logger.info("Sample of processed lead data:")
        if processed_leads:
            print(json.dumps(processed_leads[0], indent=2))
        else:
            print("No leads processed.")
        # ---------------------------------------------------------
            
        return processed_leads
        
    finally:
        client.close()
        
    return unique_firms

if __name__ == "__main__":
    run_pipeline("config.yaml")
