import modal

# Modal app for RAG Internal Docs
# Deploy: modal deploy modal_app.py

image = modal.Image.debian_slim(python_version="3.11").pip_install_from_requirements("requirements.txt")

app = modal.App("rag-internal-docs", image=image)

# Secrets (set via: modal secret create rag-secrets LANGFUSE_PUBLIC_KEY=... LANGFUSE_SECRET_KEY=... VLLM_ENDPOINT=...)
secrets = [modal.Secret.from_name("rag-secrets")]

# Persistent volume for Qdrant data
volume = modal.Volume.from_name("rag-qdrant-data", create_if_missing=True)

# GPU for vLLM (if self-hosting)
# gpu = modal.gpu.A10G(count=1)  # or H100 for larger models

@app.function(
    secrets=secrets,
    volumes={"/data": volume},
    # gpu=gpu,
    timeout=3600,
    scaledown_window=300,
)
@modal.asgi_app()
def fastapi_app():
    from api.main import app as fastapi_app
    return fastapi_app

@app.function(
    secrets=secrets,
    volumes={"/data": volume},
    timeout=3600,
)
@modal.web_server(8501)
def streamlit_app():
    import subprocess
    import os
    os.chdir("/app")
    subprocess.Popen(["streamlit", "run", "streamlit/app.py", "--server.port=8501", "--server.address=0.0.0.0"])

# Scheduled nightly eval
@app.function(
    secrets=secrets,
    schedule=modal.Cron("0 2 * * *"),  # 2 AM UTC
    timeout=3600,
)
def nightly_eval():
    import subprocess
    result = subprocess.run(
        ["python", "eval/run_eval.py", "--collection", "internal_docs"],
        capture_output=True, text=True, cwd="/app"
    )
    # Post to Slack/Teams via webhook
    if result.returncode != 0:
        print(f"Eval failed: {result.stderr}")
    else:
        print("Nightly eval passed")