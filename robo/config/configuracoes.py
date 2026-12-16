import os

modo_producao = os.getenv("MODO_PRODUCAO", "false").strip().lower() == "true"

limite_auditoria = float(os.getenv("LIMITE_AUDITORIA", "10000.00"))
limite_marketing = float(os.getenv("LIMITE_MARKETING", "5000.00"))
url_api = os.getenv("URL_API", "http://localhost:8000")