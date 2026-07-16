import json
import os
import time
from playwright.sync_api import sync_playwright

URL_WEB = "https://desaparecidosterremotovenezuela.com"
PAGINA_INICIAL = 1
PAGINA_FINAL = 3400
TOKEN_ACTUAL = None

def realizar_barrido_inteligente():
    global TOKEN_ACTUAL
    
    if not os.path.exists("datos_desaparecidos"):
        os.makedirs("datos_desaparecidos")

    with sync_playwright() as p:
        # Lanzamos el navegador emulando una experiencia humana estándar
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        # Función interna para escuchar la red e interceptar el token cuando la web opera sola
        def interceptar_peticiones(request):
            global TOKEN_ACTUAL
            if "api/personas" in request.url:
                headers = request.headers
                # Capturamos el token dinámico de la cabecera real
                token = headers.get("x-recaptcha-token")
                if token and token != TOKEN_ACTUAL:
                    TOKEN_ACTUAL = token
                    print(f"\n[SISTEMA] ¡Nuevo token reCAPTCHA capturado con éxito de la red!")

        # Activamos el escuchador de eventos de red
        page.on("request", interceptar_peticiones)

        print("Cargando la web para que autoresuelva el CAPTCHA...")
        page.goto(URL_WEB)
        
        # Esperamos a que la web haga su primera carga y genere el token inicial
        print("Esperando 10 segundos a que el reCAPTCHA invisible genere el primer token...")
        page.wait_for_timeout(10000)

        pagina_actual = PAGINA_INICIAL
        pagina_final = PAGINA_FINAL

        while pagina_actual <= PAGINA_FINAL and pagina_actual <= pagina_final:
            # Control por si se interrumpió el proceso antes y deseas continuar sin duplicar archivos
            archivo_destino = f"datos_desaparecidos/pagina_{pagina_actual}.json"
            if os.path.exists(archivo_destino):
                pagina_actual += 1
                continue

            if not TOKEN_ACTUAL:
                print("[ALERTA] No se ha detectado ningún token aún. Recargando la página...")
                page.reload()
                page.wait_for_timeout(8000)
                continue

            print(f"Buscando datos de la página {pagina_actual} usando el token actual...")
            
            # Ejecutamos la llamada HTTP nativa desde el navegador inyectando el token recién capturado
            api_url = f"https://desaparecidos-terremoto-api.theempire.tech/api/personas?page={pagina_actual}&pageSize=100"
            
            js_script = f"""
                fetch('{api_url}', {{
                    headers: {{
                        'x-recaptcha-token': '{TOKEN_ACTUAL}',
                        'accept': '*/*',
                        'content-type': 'application/json'
                    }}
                }})
                .then(res => {{
                    if (res.status === 403) return {{'status': 403}};
                    return res.json().then(data => ({{'status': res.status, 'data': data}}));
                }})
                .catch(err => ({{'status': 500, 'error': str(err)}}))
            """
            
            resultado = page.evaluate(js_script)

            if resultado and resultado.get("status") == 200:
                if len(resultado['data']['items']) <= 0:
                    pagina_final = pagina_actual
                # Guardamos los datos de la página procesada con éxito
                with open(archivo_destino, "w", encoding="utf-8") as f:
                    json.dump(resultado["data"], f, ensure_ascii=False, indent=4)
                
                print(f" -> ¡Éxito! Página {pagina_actual} guardada.")
                pagina_actual += 1
                # Pausa de cortesía de medio segundo para no saturar el servidor
                page.wait_for_timeout(500) 

            elif resultado and resultado.get("status") == 403:
                # El token expiró o fue rechazado por el servidor
                print(f"\n[BLOQUEO] Error 403 en página {pagina_actual}. El token ha caducado.")
                print("Procediendo a recargar la pestaña para forzar la autoresolución del reCAPTCHA...")
                
                TOKEN_ACTUAL = None # Reseteamos el token viejo
                page.reload()
                
                # Le damos 8 segundos a la página para que cargue y el script capture el nuevo token de red
                page.wait_for_timeout(8000)
            else:
                print(f" -> Error inesperado o de red ({resultado.get('status')}). Reintentando en 5 segundos...")
                page.wait_for_timeout(5000)

        browser.close()
        print("\n[PROCESO TERMINADO] Barrido masivo de las 3400 páginas completado.")

if __name__ == "__main__":
    realizar_barrido_inteligente()

