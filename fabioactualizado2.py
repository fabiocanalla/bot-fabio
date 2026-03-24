import telebot
import requests
import schedule
import time
import threading
import pandas as pd
import os
import feedparser
import urllib.parse
from datetime import datetime

# --- CONFIGURACIÓN ---
TOKEN = "8322354564:AAF8jwcHTeLAlOuU-BAHICKItiEeP4rhopI"
CHAT_ID = "-1003244745587"
ARCHIVO_EVENTOS = "mis_eventos.csv"

bot = telebot.TeleBot(TOKEN)

def cargar_o_crear_archivo():
    if not os.path.exists(ARCHIVO_EVENTOS):
        df = pd.DataFrame(columns=["fecha", "evento"])
        df.to_csv(ARCHIVO_EVENTOS, index=False)
    return pd.read_csv(ARCHIVO_EVENTOS)

def obtener_clima():
    try:
        # Agregado weather_code para el pronóstico extendido del día
        url = "https://api.open-meteo.com/v1/forecast?latitude=-32.9468&longitude=-60.6393&current=temperature_2m,weather_code&daily=temperature_2m_max,temperature_2m_min&timezone=America%2FArgentina%2FBuenos_Aires&forecast_days=1"
        r = requests.get(url, timeout=10).json()
        
        # Diccionario de estados para el pronóstico del día
        codigos_clima = {
            0: "Despejado", 1: "Principalmente despejado", 2: "Parcialmente nublado", 3: "Nublado",
            45: "Niebla", 48: "Niebla con escarcha", 51: "Llovizna ligera", 53: "Llovizna moderada",
            55: "Llovizna densa", 61: "Lluvia débil", 63: "Lluvia moderada", 65: "Lluvia fuerte",
            80: "Lluvias breves", 95: "Tormenta eléctrica"
        }
        pronostico_dia = codigos_clima.get(r['current']['weather_code'], "Cielo variable")
        
        return (f"--- CLIMA ROSARIO ---\n"
                f"Estado hoy: {pronostico_dia}\n"
                f"Actual: {r['current']['temperature_2m']}C\n"
                f"Min: {r['daily']['temperature_2m_min'][0]}C / Max: {r['daily']['temperature_2m_max'][0]}C\n\n")
    except:
        return "--- CLIMA ROSARIO ---\nNo disponible.\n\n"

def obtener_feriado_hoy():
    """Arreglo quirúrgico: Informa si es feriado o confirma que no lo es"""
    try:
        anio = datetime.now().year
        hoy = datetime.now()
        url = f"https://nolaborables.com.ar/api/v2/feriados/{anio}"
        r = requests.get(url, timeout=10).json()
        
        for f in r:
            if int(f['dia']) == hoy.day and int(f['mes']) == hoy.month:
                tipo_f = "Feriado Puente" if f['tipo'] == "turistico" else "Feriado Nacional"
                return f"--- 🇦🇷 FERIADOS ---\nHoy es {tipo_f}: {f['motivo']}\n\n"
        
        return "--- 🇦🇷 FERIADOS ---\nHoy no hay feriado nacional.\n\n"
    except:
        return "--- 🇦🇷 FERIADOS ---\nInformación de feriados no disponible.\n\n"

def obtener_noticias_google(busqueda, nombre_seccion):
    """Usa Google News para saltar bloqueos de diarios locales"""
    try:
        query = urllib.parse.quote(busqueda)
        url = f"https://news.google.com/rss/search?q={query}&hl=es-419&gl=AR&ceid=AR:es-419"
        feed = feedparser.parse(url)
        if feed.entries:
            resumen = f"--- {nombre_seccion} ---\n"
            for i, entry in enumerate(feed.entries[:5], 1):
                titulo = entry.title.split(" - ")[0]
                resumen += f"{i}. {titulo}\n"
            return resumen + "\n"
    except:
        pass
    return f"--- {nombre_seccion} ---\nNo se pudo obtener informacion ahora.\n\n"

def enviar_reporte_completo():
    hoy = datetime.now().strftime("%d-%m-%Y")
    bot.send_message(CHAT_ID, f"📢 REPORTE PARA FABIO - {hoy}")
    
    # 1. Clima
    bot.send_message(CHAT_ID, obtener_clima())
    
    # 2. Feriados (Con aviso de 'no feriado')
    bot.send_message(CHAT_ID, obtener_feriado_hoy())
    
    # 3. Informes de Diarios (ORDEN SOLICITADO)
    bot.send_message(CHAT_ID, obtener_noticias_google("site:rosario3.com", "DIARIO ROSARIO3"))
    bot.send_message(CHAT_ID, obtener_noticias_google("site:lacapital.com.ar", "DIARIO LA CAPITAL"))
    bot.send_message(CHAT_ID, obtener_noticias_google("site:infobae.com", "INFOBAE"))
    bot.send_message(CHAT_ID, obtener_noticias_google("site:clarin.com", "CLARIN"))
    bot.send_message(CHAT_ID, obtener_noticias_google("site:lanacion.com.ar", "LA NACION"))
    bot.send_message(CHAT_ID, obtener_noticias_google("site:ambito.com", "AMBITO FINANCIERO"))
    
    # 4. Mundo
    bot.send_message(CHAT_ID, obtener_noticias_google("BBC Mundo", "MUNDO (BBC)"))
    
    # 5. Eventos
    df = cargar_o_crear_archivo()
    eventos_hoy = df[df['fecha'] == hoy]
    txt_ev = "--- MIS EVENTOS ---\n"
    if not eventos_hoy.empty:
        for ev in eventos_hoy['evento']: txt_ev += f"- {ev}\n"
    else:
        txt_ev += "Sin compromisos para hoy."
    bot.send_message(CHAT_ID, txt_ev)

@bot.message_handler(commands=['noticias'])
def comando_noticias(message):
    print("Ejecutando reporte completo...")
    enviar_reporte_completo()

if __name__ == "__main__":
    print("--- ASISTENTE FABIO (ORDENADO 05:20 AM) INICIADO ---")
    # Cambiado a las 05:20 AM
    threading.Thread(target=lambda: (schedule.every().day.at("05:20").do(enviar_reporte_completo), 
                                     [time.sleep(10) or schedule.run_pending() for _ in iter(int, 1)]), daemon=True).start()
    bot.polling(none_stop=True)