
from __future__ import annotations
import os
from dotenv import load_dotenv

# Load .env early if present
load_dotenv()


from data_science.agent import root_agent  # noqa: E402

# google-adk changed server module path across versions; try several fallbacks.
create_app = None
_import_errors = []
for path in [
  "google.adk.server",
  "google.adk.web",
  "google.adk.app.server",
  # Alternate distribution styles (underscored package name)
  "google_adk.server",
  "google_adk.web",
  "google_adk.app.server",
  # Root-level create_app exposure possibilities
  "google.adk",
  "google_adk",
]:
  if create_app:
    break
  try:  # pragma: no cover - defensive import logic
    mod = __import__(path, fromlist=["create_app"])
    if hasattr(mod, "create_app"):
      create_app = getattr(mod, "create_app")
  except Exception as e:  # noqa: BLE001
    _import_errors.append(f"{path}: {e}")

if create_app:
  app = create_app(
    agents=[("data_science", root_agent)],
    serve_web_interface=True,
  )
else:
  # Fallback: minimal FastAPI wrapper exposing a single inference endpoint
  from fastapi import FastAPI, Body
  from pydantic import BaseModel, Field
  from typing import Optional, Any, Dict

  class Query(BaseModel):
    # Accept either "message" or legacy "query" key
    message: str = Field(..., description="User natural language input")
    @classmethod
    def model_validate_flexible(cls, data: Dict[str, Any]):  # type: ignore[override]
      if "message" not in data and "query" in data:
        data = {**data, "message": data["query"]}
      return cls.model_validate(data)

  app = FastAPI(title="data-science-agent", description="Fallback app (no ADK UI)")

  @app.post("/query")
  async def query(payload: Optional[Dict[str, Any]] = Body(default=None)):  # type: ignore
    if not payload:
      return {"error": "Empty JSON body", "expected_schema": {"message": "<string>"}}
    try:
      q = Query.model_validate_flexible(payload)
    except Exception as e:  # noqa: BLE001
      return {"error": "Invalid body", "detail": str(e), "payload": payload}
    response = await root_agent.generate_content_async(q.message)
    text = getattr(response, "text", None) or str(response)
    return {"response": text, "import_fallback": True, "import_errors": _import_errors}

  # Capture some diagnostic symbol info from potential namespaces
  _symbol_info = {}
  try:  # probe namespace package style
    import google  # type: ignore
    if hasattr(google, "adk"):
      _symbol_info["google.adk"] = sorted([s for s in dir(google.adk) if not s.startswith("_")])[:50]
  except Exception as e:  # noqa: BLE001
    _symbol_info["google.adk_error"] = str(e)
  try:
    import google_adk  # type: ignore
    _symbol_info["google_adk"] = sorted([s for s in dir(google_adk) if not s.startswith("_")])[:50]
    if not create_app and hasattr(google_adk, "create_app"):
      create_app = getattr(google_adk, "create_app")  # Late discovery
  except Exception as e:  # noqa: BLE001
    _symbol_info["google_adk_error"] = str(e)

  @app.get("/status")
  async def status():  # type: ignore
    return {
      "import_fallback": True,
      "import_errors": _import_errors,
      "endpoints": ["/query", "/status"],
      "symbol_info": _symbol_info,
    }

if __name__ == "__main__":  # pragma: no cover
    import uvicorn
    port = int(os.environ.get("PORT", "8080"))
    uvicorn.run("main:app", host="0.0.0.0", port=port, log_level="info")
