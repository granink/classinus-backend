# Backend deployment

[English version] · [Français](DEPLOIEMENT.fr.md)

## Important: repository configuration is not live deployment status

This repository contains more than one deployment path. The files in Git show how a service can be built and started; they do not prove which provider, host, environment variables, or commit currently serves production.

The repository's root README describes a Vultr/Coolify deployment. The repository also retains a Railpack-compatible configuration and a Railway deployment checklist. No live Railway or Vultr dashboard was inspected for this document. Do not state that Railway or Vultr is the current production host without checking the actual service dashboard and deployed commit.

## Deployment paths present in the repository

### FastAPI service with Railpack

- `Procfile` defines the Uvicorn startup command.
- `railpack.json` defines system packages for a Railpack build.
- `requirements.txt` contains the main Python dependencies.
- `api/main.py` is the FastAPI entry point.
- `docs/deployment/RAILWAY_DEPLOY.md` preserves a Railway configuration snapshot from an earlier audit. Treat its variables and service details as historical until checked in the current Railway dashboard.

These files allow a Railpack-compatible deployment. Their presence alone does not prove that production currently runs on Railway.

### Docker and Vultr sandbox service

The repository also contains a Docker deployment path. The optional sandbox service is in `boites_service/` and has Coolify/Vultr deployment instructions.

The backend selects the execution-code provider through `EXECUTION_CODE_FOURNISSEUR`:
- `e2b` is the default when the variable is absent or invalid.
- `docker` selects the Docker boxes and requires `BOITES_URL` and `BOITES_TOKEN`.

The browser tool is available only when Docker mode is configured and the box service is reachable. The presence of `boites_service/` does not prove that the service is currently deployed or connected.

The box service reaches Docker through a filtering proxy (`socket-proxy` in `boites_service/docker-compose.yml`), and its port listens on `127.0.0.1` unless `BOITES_ECOUTE` says otherwise. If the backend reaches the service by the server's public address and port instead of the HTTPS reverse proxy, set `BOITES_ECOUTE=0.0.0.0` and protect the port with a firewall. See `DONNEES_ET_SECURITE.md`.

### Encryption key for stored tokens

Set `JETONS_CLE_CHIFFREMENT` on the backend (Railway, production and staging) to turn on the encryption of stored OAuth tokens. Generate the key with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` and keep a copy in a password manager: without it, encrypted tokens cannot be read and people must reconnect their accounts. Then run `python -m scripts.chiffrer_jetons_existants simuler` and `appliquer` once to encrypt the rows already stored. Use a different key for staging and production.

### Separate video montage service

The repository contains `api/main_montage.py` and `Dockerfile.montage` for a separate montage service. The main backend can delegate montage work when `MONTAGE_VIDEO_URL` is configured. Verify the target service and environment variable before treating this path as active.

## Pre-deployment checklist

1. Check the actual target service, provider, branch, and commit in its dashboard.
2. Check the environment variables for that exact service. Never copy secret values into Git or documentation.
3. Apply required Supabase migrations before enabling the related code.
4. Verify external services and OAuth callback URLs against the public URL actually used by the service.
5. Check build logs, startup logs, and `/health`.
6. Test sensitive features in the destination environment.
7. Confirm that background workers and optional services are running where required.

Rolling back code does not automatically restore the database. Check migration compatibility separately.

## Official skills synchronization

The official skills in `skills_plateforme/` are synchronized to the database and storage by the server in the background at startup (`core/synchro_skills_demarrage.py`). Set `SKILLS_PLATEFORME_SYNCHRO=non` to disable this synchronization. Verify the deployed process and its logs before claiming that the synchronization currently runs in production.
