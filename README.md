# Capstone Knowledge Assistant

## Run the full stack with Docker

1. If you do not already have a `.env`, copy `.env.example` to `.env`. Set
   `GROQ_API_KEY`, a private `SECRET_KEY`, and `MONGODB_URI` to your MongoDB
   Atlas connection string. Set `QDRANT_URL` and `QDRANT_API_KEY` to your
   Qdrant Cloud cluster values. URL-encode special characters in the MongoDB
   database user's password.
2. From the project root, run:

   ```powershell
   docker compose up --build
   ```

3. Open <http://localhost:8501>. The APIs are available on ports 8000 and 8001.

MongoDB Atlas and Qdrant Cloud are external services configured through `.env`;
Compose only runs the application. The downloaded Hugging Face embedding model
is cached in a named volume. To stop the services, run `docker compose down`;
this keeps the model cache.

## Run the apps directly on your machine

Configure `MONGODB_URI`, `QDRANT_URL`, and `QDRANT_API_KEY` in `.env` for Atlas
and Qdrant Cloud. No local database containers are needed:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# Edit .env and set the service credentials and URLs.
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

In separate terminals, with the virtual environment activated, run:

```powershell
python -m uvicorn main:app --host 0.0.0.0 --port 8000
python -m uvicorn auth:app --host 0.0.0.0 --port 8001
streamlit run app.py
```

The local UI defaults to the API ports above. Set `CHAT_API_URL` and
`AUTH_API_URL` to override those addresses. Do not commit `.env`; it contains
local secrets and is excluded from Docker build context. The production image
installs only `requirements-docker.txt`; the larger `requirements.txt` remains
available for local development and tests.

## Deploy to AWS EC2 with GitHub Actions

The workflow in `.github/workflows/deploy-ec2.yml` builds the image and runs
the auth tests for pull requests to `main`. A push to `main` (or a manual run
on `main`) also transfers the image over SSH and updates the Compose services.
It uses no AWS access keys or container registry credentials.

### Prepare the EC2 instance

- Use an x86_64 Linux instance with Docker Engine and the Docker Compose plugin
  installed. The SSH user must be able to run Docker and write to
  `/opt/capstone`.
- Create `/opt/capstone/.env` on the instance with the app's secrets, including
  `GROQ_API_KEY`, a private `SECRET_KEY`, the Atlas `MONGODB_URI`, and the
  Qdrant Cloud URL and API key. Do not put `.env` in the repository.
- Allow inbound port 8501 in the EC2 security group for the UI. Allow SSH (port
  22) only from a trusted runner/network; do not expose MongoDB or Qdrant.

For example, after Docker is installed, prepare the deployment directory as
the SSH user:

```bash
sudo mkdir -p /opt/capstone
sudo chown "$USER:$USER" /opt/capstone
sudo usermod -aG docker "$USER"
```

Log out and back in after adding the user to the `docker` group. Put the
environment file at `/opt/capstone/.env`. Allow the EC2 instance's outbound IP
in Atlas Network Access, and use an Atlas database user with only the required
database permissions. Set the Qdrant Cloud cluster URL and API key in the same
environment file; if the cluster uses IP restrictions, allow the EC2 instance's
outbound IP there as well.

Get the EC2 SSH host-key fingerprint from an authenticated EC2 shell or console:

```bash
sudo ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub -E sha256
```

Save the `SHA256:...` fingerprint for the GitHub repository variable below.
This is the server's public identity, not a secret.

### Configure GitHub secrets

In the repository's **Settings → Secrets and variables → Actions**, add:

- `EC2_HOST`: the instance's public DNS name or IP.
- `EC2_USER`: the SSH user configured above.
- `EC2_SSH_KEY`: the matching private SSH key.

Under **Variables**, add `EC2_HOST_KEY_SHA256` with the verified fingerprint
from the previous step. The workflow scans the host key during deployment and
checks it against this variable; no known-hosts secret is needed.

GitHub-hosted runner IP ranges change. For SSH access, use a self-hosted runner
with network access to the instance or restrict the security-group rule to an
appropriate trusted network.
