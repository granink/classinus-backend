FROM python:3.12-slim-bookworm

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 \
    libcairo2 \
    libpango-1.0-0 \
    libpangoft2-1.0-0 \
    libgdk-pixbuf2.0-0 \
    libffi-dev \
    shared-mime-info \
    fonts-liberation \
    fonts-dejavu-core \
    fonts-crosextra-carlito \
    fonts-crosextra-caladea \
    ffmpeg \
    tesseract-ocr \
    tesseract-ocr-fra \
    nodejs \
    npm \
    libatomic1 \
    libreoffice-writer \
    libreoffice-calc \
    libreoffice-impress \
    libreoffice-math \
    djvulibre-bin \
    pandoc \
    texlive-latex-base \
    texlive-latex-recommended \
    texlive-latex-extra \
    texlive-fonts-recommended \
    texlive-science \
    texlive-lang-french \
    lmodern \
    && rm -rf /var/lib/apt/lists/*
# nodejs et npm : requis par les outils Remotion du montage vidéo (remotion_create_project,
# remotion_render). Sans eux la passerelle les déclare indisponibles. railpack.json les
# installe déjà côté Railway, ce fichier les ajoute pour les builds Docker (staging Render).
# libatomic1 (13/11/2026) : le pilote Node de Playwright (version 1.65, requirements.txt n'épingle
# pas la version) refuse de démarrer sans elle ("libatomic.so.1: cannot open shared object file",
# code 127), ce qui faisait échouer `playwright install` et donc tout le déploiement Coolify.
# Elle doit être installée AVANT `playwright install --with-deps`, qui lance ce pilote.
# texlive-* et lmodern (13/12/2026) : compilation des fichiers LaTeX avant livraison (core/compilation_latex.py).
# libreoffice-calc sert aussi à recalculer les classeurs Excel générés (core/generation_excel_riche.py).
# libreoffice-writer, -calc et -impress (05/12/2026) : conversion des anciens fichiers .doc, .xls et .ppt en
# fichiers modernes pour les lecteurs de Classinus (core/conversion_office.py). Sans eux, la route répond
# « indisponible » et le frontend garde l'ancien aperçu : rien ne casse.
# libreoffice-math (24/12/2026) : sans lui, les équations Word disparaissent du PDF (aperçu, export PDF,
# contrôle visuel). À garder tant que libreoffice-writer est installé.
# djvulibre-bin (17/12/2026) : aperçu des livres DjVu (core/conversion_medias.py).
# pandoc (02/01/2027) : lecture du markdown des documents Word (core/lecteur_pandoc.py). Sans lui, ancien lecteur.

COPY requirements.txt constraints.txt ./
RUN pip install --no-cache-dir -r requirements.txt -c constraints.txt

# Navigateur sans écran du rendu vidéo des animations (07/10/2026). En production
# Railway construit avec Railpack, pas avec ce fichier : voir docs/deployment/RAILWAY_DEPLOY.md.
RUN python -m playwright install --with-deps chromium

COPY . .

EXPOSE 8000

# 30/12/2026 : l'image n'a ni curl ni wget, le test passe donc par Python. Un déploiement dont le serveur ne
# répond pas sur /health ne remplace plus la version qui fonctionne. Le délai de démarrage laisse le temps
# au serveur de charger tous ses modules avant le premier contrôle.
HEALTHCHECK --interval=30s --timeout=5s --start-period=120s --retries=3 \
  CMD python -c "import os,urllib.request;urllib.request.urlopen('http://127.0.0.1:%s/health' % os.environ.get('PORT','8000'),timeout=4)"

CMD ["sh", "-c", "uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
