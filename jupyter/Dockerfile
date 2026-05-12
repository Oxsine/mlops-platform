FROM python:3.11-slim

WORKDIR /workspace

# Jupyter + SDK deps
RUN pip install --no-cache-dir jupyterlab ipykernel httpx

# SDK will be mounted or copied at build time from parent
# Expect build context: project root (docker-compose build -f jupyter/Dockerfile .)
COPY sdk /tmp/sdk
RUN pip install --no-cache-dir -e /tmp/sdk

EXPOSE 8888
CMD ["jupyter", "lab", "--ip=0.0.0.0", "--port=8888", "--no-browser", "--allow-root"]
