import os, json, re, httpx, time
from jsonschema import validate, ValidationError
from .schemas import GEN_JSON_SCHEMA

OLLAMA_BASE = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
MODEL = os.environ.get("MODEL_NAME", "phi3:mini")

SYSTEM_INSTRUCTIONS = (
    "You are a QA engineer. Generate concise, actionable test suites and cases. "
    "Return ONLY valid minified JSON per the provided schema. No code fences."
)

def build_prompt(project: dict, artifacts: list[dict]) -> str:
    """Constructs the full prompt for the LLM."""
    reqs = "\n\n".join([f"[{a['type'].upper()}]\n{a['content']}" for a in artifacts])
    return f"""
{SYSTEM_INSTRUCTIONS}

Context:
- Project Name: {project['name']}
- Domain: {project.get('domain') or 'general'}
- Description: {project.get('description') or ''}

Artifacts:
{reqs}

Output JSON must follow this structure:
{{
  "testsuites": [
    {{
      "name": "string",
      "description": "string",
      "extra_metadata": {{}},
      "testcases": [
        {{
          "title": "string",
          "steps": ["string", "..."],
          "expected_result": "string",
          "priority": "P0" | "P1" | "P2" | "P3",
          "tags": ["string"],
          "requirement_ids": ["REQ-..."]
        }}
      ]
    }}
  ]
}}
"""

def _extract_json(text: str) -> str:
    """Extracts a JSON object from a given string."""
    text = text.strip()
    # Handle cases where the LLM wraps the JSON in code fences
    if text.startswith("```json"):
        text = text[len("```json"):]
        if text.endswith("```"):
            text = text[:-len("```")]
    
    # Try direct parsing first
    try:
        json_obj = json.loads(text)
        return json.dumps(json_obj) # Ensure it's minified and valid
    except json.JSONDecodeError:
        pass # Fall through to regex search
    
    # Locate the largest {...} block
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        return match.group(0)
        
    raise ValueError("No valid JSON found in LLM response.")

def generate_tests(project: dict, artifacts: list[dict], max_retries: int = 3) -> dict:
    """Generates test cases by calling the Ollama API with retries and robust parsing."""
    if not OLLAMA_BASE:
        return {"testsuites": [{"name": "Dummy Test Suite", "testcases": [{"title": "Dummy Test Case"}]}]}

    prompt = build_prompt(project, artifacts)
    print("############################ LLM prompt:", prompt)
    
    for attempt in range(max_retries):
        try:
            with httpx.Client(timeout=900) as client: # Increased timeout to 15 minutes
                r = client.post(f"{OLLAMA_BASE}/api/generate", json={
                    "model": MODEL,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.2}
                })
                r.raise_for_status()
                text = r.json().get("response", "")
                print(f"#################################LLM response (attempt {attempt+1}):", text[:500]) # Log first 500 chars
                # Try to extract and validate JSON
                data = json.loads(_extract_json(text))
                validate(instance=data, schema=GEN_JSON_SCHEMA)
                return data
        
        except httpx.ReadTimeout:
            last_err = f"ReadTimeout on attempt {attempt+1}"
            print(f"Attempt {attempt+1} failed: {last_err}. Retrying...")
            time.sleep(1)
        except (httpx.RequestError, httpx.HTTPStatusError) as e:
            last_err = f"RequestError: {e}"
            print(f"Attempt {attempt+1} failed: {last_err}. Retrying...")
            time.sleep(1)
        except (ValueError, json.JSONDecodeError, ValidationError) as e:
            last_err = str(e)
            print(f"Attempt {attempt+1} failed: Invalid JSON. Error: {last_err}. Retrying...")
            # For JSON errors, we provide feedback to the model in the next attempt
            prompt += f"\n\nNOTE: Previous response was not valid JSON. Reason: {last_err}. Provide ONLY a valid JSON object."
            time.sleep(0.7)
            
    raise RuntimeError(f"LLM failed after {max_retries} attempts. Last error: {last_err}")