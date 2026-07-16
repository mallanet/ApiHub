import json
import os
import time
import logging
from playwright.sync_api import sync_playwright

logger = logging.getLogger(__name__)

URL_WEB = "https://desaparecidosterremotovenezuela.com"
PAGINA_INICIAL = 1
PAGINA_FINAL = 3400

def realizar_barrido_inteligente():
    token_actual = None
    
    # Use the centralized raw data directory from the project structure
    # In Docker, this is typically /code/datos_crudos
    raw_data_dir = "datos_crudos"
    if not os.path.exists(raw_data_dir):
        os.makedirs(raw_data_dir)

    with sync_playwright() as p:
        # Headless=True for server environments
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        def interceptar_peticiones(request):
            nonlocal token_actual
            if "api/personas" in request.url:
                headers = request.headers
                token = headers.get("x-recaptcha-token")
                if token and token != token_actual:
                    token_actual = token
                    logger.info(f"New reCAPTCHA token captured: {token_actual}")

        page.on("request", interceptar_peticiones)

        logger.info("Loading web to resolve CAPTCHA...")
        page.goto(URL_WEB)
        
        logger.info("Waiting 10s for initial token generation...")
        page.wait_for_timeout(10000)

        pagina_actual = PAGINA_INICIAL

        while pagina_actual <= PAGINA_FINAL:
            # Save as page_{n}.json in the project's raw_data_dir
            archivo_destino = os.path.join(raw_data_dir, f"desaparecidos_terremoto_page_{pagina_actual}.json")
            if os.path.exists(archivo_destino):
                pagina_actual += 1
                continue

            if not token_actual:
                logger.warning("No token detected yet. Reloading page...")
                page.reload()
                page.wait_for_timeout(8000)
                continue

            logger.info(f"Fetching page {pagina_actual}...")
            
            api_url = f"https://desaparecidos-terremoto-api.theempire.tech/api/personas?page={pagina_actual}&pageSize=100"
            
            js_script = f"""
                fetch('{api_url}', {{
                    headers: {{
                        'x-recaptcha-token': '{token_actual}',
                        'accept': '*/*',
                        'content-type': 'application/json'
                    }}
                }})
                .then(res => {{
                    if (res.status === 403) return {{'status': 403}};
                    return res.json().then(data => ({{'status': res.status, 'data': data}}));
                }})
                .catch(err => ({{'status': 500, 'error': err.toString()}}))
            """
            
            resultado = page.evaluate(js_script)

            if resultado and resultado.get("status") == 200:
                if not resultado['data'] or len(resultado['data'].get('items', [])) <= 0:
                    logger.info("No more items found. Ending scan.")
                    break
                
                with open(archivo_destino, "w", encoding="utf-8") as f:
                    json.dump(resultado["data"], f, ensure_ascii=False, indent=4)
                
                logger.info(f"Page {pagina_actual} saved.")
                pagina_actual += 1
                page.wait_for_timeout(500) 

            elif resultado and resultado.get("status") == 403:
                logger.warning(f"Token expired on page {pagina_actual}. Reloading...")
                token_actual = None
                page.reload()
                page.wait_for_timeout(8000)
            else:
                logger.error(f"Unexpected error ({resultado.get('status')}). Retrying in 5s...")
                page.wait_for_timeout(5000)

        browser.close()
        logger.info("Massive scan of missing persons completed.")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    realizar_barrido_inteligente()
