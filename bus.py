import requests
from bs4 import BeautifulSoup
import json
import time
import re

# TUS URLS
URLS = {
    "agenda_laliga.json": "https://www.futbolenlatv.es/competicion/la-liga",
    "agenda_segunda.json": "https://www.futbolenlatv.es/competicion/segunda-division-espana",
    "agenda_premier.json": "https://www.futbolenlatv.es/competicion/premier-league",
    "agenda_champions.json": "https://www.futbolenlatv.es/competicion/liga-campeones",
    "agenda_copa.json": "https://www.futbolenlatv.es/competicion/copa-del-rey"
}

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Referer': 'https://www.google.com/'
}

def limpiar_texto(texto):
    if not texto: return ""
    return " ".join(texto.split())

def procesar_url(nombre_archivo, url):
    print(f"📡 Scrapeando: {nombre_archivo}...")
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        agenda_completa = []
        fecha_actual = "Próximos Partidos"

        filas = soup.find_all('tr')
        
        for fila in filas:
            # --- 1. DETECCIÓN DE FECHA (CABECERA) ---
            if not fila.find('td', class_='hora'):
                texto = limpiar_texto(fila.get_text())
                dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo", "Hoy", "Mañana"]
                
                # Verificamos si es una fecha y la limpiamos
                if any(dia in texto for dia in dias) and len(texto) < 60:
                    # EXTRAER SOLO LA FECHA (DD/MM/AAAA)
                    # Buscamos un patrón de 2 digitos / 2 digitos / 4 digitos
                    match_fecha = re.search(r'\d{2}/\d{2}/\d{4}', texto)
                    if match_fecha:
                        fecha_actual = match_fecha.group(0) # Se queda solo con "23/01/2026"
                    else:
                        fecha_actual = texto # Si falla, deja el texto original por seguridad
                continue

            # --- 2. EXTRACCIÓN DEL PARTIDO ---
            try:
                # HORA
                celda_hora = fila.find('td', class_='hora')
                if not celda_hora: continue
                hora = limpiar_texto(celda_hora.get_text())

                # EQUIPO LOCAL
                celda_local = fila.find('td', class_='local')
                nombre_local = "Local"
                escudo_local = ""
                if celda_local:
                    nombre_local = limpiar_texto(celda_local.get_text())
                    img_local = celda_local.find('img')
                    if img_local: escudo_local = img_local.get('src')

                # EQUIPO VISITANTE
                celda_visitante = fila.find('td', class_='visitante')
                nombre_visitante = "Visitante"
                escudo_visitante = ""
                if celda_visitante:
                    nombre_visitante = limpiar_texto(celda_visitante.get_text())
                    img_visitante = celda_visitante.find('img')
                    if img_visitante: escudo_visitante = img_visitante.get('src')

                # LIGA
                celda_detalles = fila.find('td', class_='detalles')
                liga = "Fútbol"
                if celda_detalles:
                    img_liga = celda_detalles.find('img')
                    if img_liga and img_liga.get('title'):
                        liga = img_liga.get('title')

                # CANALES
                celda_canales = fila.find('td', class_='canales')
                canal_texto = "Sin emitir"
                if celda_canales:
                    lista_items = celda_canales.find_all('li')
                    canales_limpios = []
                    for li in lista_items:
                        texto_canal = limpiar_texto(li.get_text())
                        
                        # FILTROS ANTI-BASURA (Más agresivos)
                        # Si contiene cualquiera de estas palabras, NO se añade
                        basura = ["Entrada", "Ticket", "Gratis", "Ver en directo", "Hellotickets", "GolStadium"]
                        if any(b in texto_canal for b in basura):
                            continue
                            
                        canales_limpios.append(texto_canal)
                    
                    if canales_limpios:
                        canal_texto = " / ".join(canales_limpios)

                # Verificar URLs de imágenes
                if escudo_local and escudo_local.startswith('/'): escudo_local = "https://www.futbolenlatv.es" + escudo_local
                if escudo_visitante and escudo_visitante.startswith('/'): escudo_visitante = "https://www.futbolenlatv.es" + escudo_visitante

                agenda_completa.append({
                    "isHeader": False,
                    "fecha": fecha_actual,
                    "hora": hora,
                    "local": nombre_local,
                    "visitante": nombre_visitante,
                    "escudo1": escudo_local,
                    "escudo2": escudo_visitante,
                    "liga": liga,
                    "canal": canal_texto
                })

            except Exception:
                continue

        # --- GUARDAR JSON FORMATO ANDROID ---
        lista_android = []
        ultima_fecha = ""
        
        if agenda_completa:
            for ev in agenda_completa:
                # AQUÍ SE CREAN LOS ITEMS "INCOMPLETOS" (CABECERAS)
                # Son necesarios para que Android pinte la fecha roja
                if ev['fecha'] != ultima_fecha:
                    lista_android.append({"isHeader": True, "titulo": ev['fecha']})
                    ultima_fecha = ev['fecha']
                lista_android.append(ev)
            
            guardar_json(nombre_archivo, lista_android)
        else:
            print(f"⚠️ {nombre_archivo}: 0 partidos.")
            guardar_json(nombre_archivo, [])

    except Exception as e:
        print(f"❌ Error fatal: {e}")
        guardar_json(nombre_archivo, [])

def guardar_json(nombre, data):
    structure = {"items": data}
    with open(nombre, 'w', encoding='utf-8') as f:
        json.dump(structure, f, ensure_ascii=False, indent=4)
    print(f"✅ Guardado {nombre} con {len(data)} elementos.")

if __name__ == "__main__":
    for archivo, url in URLS.items():
        procesar_url(archivo, url)
        time.sleep(1)