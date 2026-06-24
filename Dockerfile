# Azure Functions custom container — Python 3.11 + Playwright/Chromium.
# Built and pushed to ACR, consumed by a Function App on a Premium (EP1+) plan
# (Consumption plan does not support custom containers / Chromium).
FROM mcr.microsoft.com/azure-functions/python:4-python3.11

ENV AzureWebJobsScriptRoot=/home/site/wwwroot \
    AzureFunctionsJobHost__Logging__Console__IsEnabled=true \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

WORKDIR /home/site/wwwroot

# Install Python deps first so source edits don't bust the dep layer.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Install Chromium + all required system libs in one layer.
# `--with-deps` pulls libnss3, libatk*, libcups2, libdrm2, libxkbcommon0,
# libxcomposite1, libxdamage1, libxrandr2, libgbm1, libpango-1.0-0,
# libcairo2, libasound2, libxshmfence1, fonts, etc.
RUN python -m playwright install --with-deps chromium \
    && rm -rf /var/lib/apt/lists/*

# Application code last for maximum layer-cache reuse.
COPY . /home/site/wwwroot
