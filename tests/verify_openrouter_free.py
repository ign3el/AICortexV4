import os
import asyncio
import json
import logging
from datetime import datetime
from openai import AsyncOpenAI
from dotenv import load_dotenv

# Setup Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("ModelVerify")

load_dotenv()

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")

MODELS_TO_TEST = [
    # --- Tier 1 (Heavy Reasoning / High Param) ---
    "tngtech/deepseek-r1t2-chimera:free",
    "arcee-ai/trinity-large-preview:free",
    "z-ai/glm-4.5-air:free",
    "tngtech/deepseek-r1t-chimera:free",
    "deepseek/deepseek-r1:free",
    "openai/gpt-oss-120b:free",
    "meta-llama/llama-3.1-405b-instruct:free",
    "nousresearch/hermes-3-llama-3.1-405b:free",
    "moonshotai/kimi-k2:free",
    "meta-llama/llama-3.3-70b-instruct:free",
    "qwen/qwen3-coder-480b-a35b:free",

    # --- Tier 2 (Mid-Range / Specialized) ---
    "nvidia/nemotron-3-nano-30b-a3b:free",
    "tngtech/r1t-chimera:free",
    "google/gemma-3-27b:free",
    "upstage/solar-pro-3:free",
    "arcee-ai/trinity-mini:free",
    "qwen/qwen3-next-80b-a3b-instruct:free",
    "mistralai/mistral-small-3.1-24b:free",
    "venice/venice-uncensored:free",

    # --- Tier 3 (Edge / Fast Reasoning) ---
    "openai/gpt-oss-20b:free",
    "nvidia/nemotron-nano-12b-2-vl:free",
    "allenai/molmo2-8b:free",
    "nvidia/nemotron-nano-9b-v2:free",
    "liquid/lfm2.5-1.2b-thinking:free",
    "liquid/lfm2.5-1.2b-instruct:free",
    "qwen/qwen3-4b:free",
    "meta-llama/llama-3.2-3b-instruct:free",
    "google/gemma-3-12b-it:free",
    "qwen/qwen2.5-vl-7b-instruct:free",
    "google/gemma-3n-2b:free",
    "google/gemma-3-4b:free",
    "google/gemma-3n-4b:free"
]

TEST_PROMPT = "Explain the concept of Sovereign AI in one sentence."

async def test_model(client, model_id, ignore_modelrun=True):
    logger.info(f"Testing {model_id} (Ignore ModelRun: {ignore_modelrun})...")
    
    extra_body = {
        "transforms": ["middle-out"],
        "provider": {
            "allow_fallbacks": True
        }
    }
    
    if ignore_modelrun:
        extra_body["provider"]["ignore"] = ["ModelRun"]
        
    start_t = datetime.now()
    try:
        response = await client.chat.completions.create(
            model=model_id,
            messages=[{"role": "user", "content": TEST_PROMPT}],
            timeout=45.0,
            temperature=0.0,
            extra_body=extra_body
        )
        latency = (datetime.now() - start_t).total_seconds()
        content = response.choices[0].message.content
        logger.info(f"✅ {model_id} SUCCESS ({latency:.2f}s)")
        return {
            "model": model_id,
            "status": "success",
            "latency": latency,
            "response": content[:100] + "...",
            "ignore_modelrun": ignore_modelrun
        }
    except Exception as e:
        latency = (datetime.now() - start_t).total_seconds()
        logger.error(f"❌ {model_id} FAILED ({latency:.2f}s): {e}")
        return {
            "model": model_id,
            "status": "error",
            "latency": latency,
            "error": str(e),
            "ignore_modelrun": ignore_modelrun
        }

async def main():
    if not API_KEY:
        logger.error("OPENROUTER_API_KEY not found in .env")
        return

    client = AsyncOpenAI(api_key=API_KEY, base_url=BASE_URL)
    results = []

    print("\n--- STARTING MODEL VERIFICATION ---\n")

    for model_id in MODELS_TO_TEST:
        # Test WITH ignore
        res_with = await test_model(client, model_id, ignore_modelrun=True)
        results.append(res_with)
        
        # Test WITHOUT ignore (to see if it unblocks)
        res_without = await test_model(client, model_id, ignore_modelrun=False)
        results.append(res_without)

    await client.close()

    # Save results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = f"logs/model_verification_{timestamp}.json"
    os.makedirs("logs", exist_ok=True)
    with open(report_file, 'w') as f:
        json.dump(results, f, indent=2)

    print(f"\n--- VERIFICATION COMPLETE ---\nResults saved to {report_file}")
    
    # Simple summary
    print("\nSummary:")
    for res in results:
        status_icon = "✅" if res["status"] == "success" else "❌"
        ignore_str = "[V] " if res["ignore_modelrun"] else "[ ] "
        print(f"{status_icon} {ignore_str}{res['model']}: {res['status']} ({res.get('latency', 0):.2f}s)")

if __name__ == "__main__":
    asyncio.run(main())
