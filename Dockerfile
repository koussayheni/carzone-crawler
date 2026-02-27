FROM python:3.11-slim

# Installer Chrome et ChromeDriver (méthode mise à jour)
RUN apt-get update && apt-get install -y \
    wget \
    gnupg \
    unzip \
    curl \
    && wget -q -O - https://dl-ssl.google.com/linux/linux_signing_key.pub | gpg --dearmor > /etc/apt/trusted.gpg.d/google.gpg \
    && echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" >> /etc/apt/sources.list.d/google.list \
    && apt-get update && apt-get install -y google-chrome-stable \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Installer ChromeDriver
RUN CHROME_VERSION=$(google-chrome --version | grep -oP '[0-9.]+' | head -1) \
    && wget -O /tmp/chromedriver.zip https://storage.googleapis.com/chrome-for-testing-public/${CHROME_VERSION}/linux64/chromedriver-linux64.zip \
    && unzip /tmp/chromedriver.zip -d /tmp/ \
    && mv /tmp/chromedriver-linux64/chromedriver /usr/bin/chromedriver \
    && chmod +x /usr/bin/chromedriver \
    && rm -rf /tmp/chromedriver*

# Variables d'environnement
ENV PYTHONUNBUFFERED=1
ENV START_URL=https://www.carzone.ie/used-cars
ENV MAX_PAGES=200
ENV HTTP_PROXY=""
ENV OUTPUT_DIR=/data

# Créer utilisateur non-root
RUN adduser --disabled-password --gecos '' crawler

WORKDIR /app

# Installer les dépendances Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copier les scripts
COPY crawler.py .
COPY docker-entrypoint.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/docker-entrypoint.sh && chmod +x crawler.py

# Créer répertoire de données
RUN mkdir -p /data && chown -R crawler:crawler /app /data

USER crawler

ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]
CMD ["python", "crawler.py"]