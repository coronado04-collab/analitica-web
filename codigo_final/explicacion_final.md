
# Web Scraping


### 🧱 Bloque 1: Configuración y Estrategia de Carga

**[Markdown Cell]**

> ### 1\. Configuración del Entorno y Estrategia de Scrapping
>
> Se opta por **Selenium** sobre librerías estáticas (como `requests`) debido a la naturaleza dinámica de *pisos.com* (renderizado de datos vía JavaScript).
>
>   * **Controlador:** Se maximiza la ventana para simular un usuario real y asegurar que todos los elementos del DOM sean interactuables.
>   * **Gestión de Tiempos:** Se implementa `WebDriverWait` (espera explícita) en lugar de `time.sleep` fijos siempre que es posible, para optimizar el tiempo de ejecución y sincronizar con la carga asíncrona de la web.

**[Code Cell]**

```python
import time
import random
import re  # Regex: Fundamental para la limpieza de cadenas (precios, m2)
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# --- PARÁMETROS DE EJECUCIÓN ---
TARGET_LISTINGS = 5000  # Muestra estadística significativa
MAX_RETRIES = 3         # Tolerancia a fallos de red

# Instanciamos el driver. Chrome es elegido por su estabilidad con Selenium.
driver = webdriver.Chrome()
driver.maximize_window() # Evita que elementos responsivos se oculten

base_url = "https://www.pisos.com/venta/pisos-madrid_capital_zona_urbana/" 
driver.get(base_url)

# Configuración de espera explícita (10s máximo).
# Vital para evitar 'ElementNotVisibleException' en conexiones lentas.
wait = WebDriverWait(driver, 10)

# GESTIÓN DE COOKIES (CMP)
# Es crítico cerrar el modal de consentimiento al inicio, ya que suele interceptar 
# clics destinados a la paginación o a los anuncios (click interception).
try:
    wait.until(EC.element_to_be_clickable((By.ID, "didomi-notice-agree-button"))).click()
    print("Cookies aceptadas y modal cerrado.")
except: 
    pass # Si no aparece, el flujo continúa sin interrumpirse.
```

-----

### 🧱 Bloque 2: Lógica de Extracción y Limpieza de Datos

**[Markdown Cell]**

> ### 2\. Extracción Robusta (`get_listing_details`)
>
> Esta función encapsula la lógica de parseo de una ficha individual.
>
>   * **Manejo de Datos Ocultos:** Utilizamos la propiedad `.get_attribute("textContent")` en lugar de `.text`. Esto es crucial porque Selenium a veces devuelve cadenas vacías si el texto está oculto por CSS (ej: "Ver más descripción"), mientras que `textContent` recupera todo el nodo HTML crudo.
>   * **Limpieza con Regex:** Los datos web son "sucios" (incluyen textos como "€", "m²", espacios). Usamos Expresiones Regulares para extraer únicamente los valores numéricos limpios para el futuro análisis estadístico.

**[Code Cell]**

```python
def get_listing_details(driver):
    """
    Extrae y normaliza los datos de un inmueble.
    Maneja excepciones campo a campo para garantizar la continuidad del scraping
    incluso si faltan atributos opcionales.
    """
    # Inicialización defensiva: Previene errores de 'KeyError' al exportar a DataFrame
    data = {
        "description": "NO DESCRIPTION",
        "location_text": None, "latitude": None, "longitude": None,
        "rooms": None, "baths": None, "size_m2": None, "floor": None,
        "price_m2": None, "features_list": []
    }
    
    # 1. EXTRACCIÓN DE DESCRIPCIÓN
    # Usamos 'textContent' para evadir limitaciones de visibilidad del DOM
    try:
        desc_elem = driver.find_element(By.CSS_SELECTOR, "div.description__content")
        raw_text = desc_elem.get_attribute("textContent")
        data["description"] = " ".join(raw_text.split()) # Normalización de espacios (strip)
    except: 
        pass 

    # 2. UBICACIÓN EXACTA
    # Uso de XPATH relativo: Buscamos el párrafo (<p>) que es hermano inmediato del título (<h1>).
    # Esta estrategia es más robusta ante cambios de diseño que un selector CSS absoluto.
    try:
        data["location_text"] = driver.find_element(
            By.XPATH, 
            "//div[contains(@class,'details__block')]/h1/following-sibling::p"
        ).text
    except: 
        pass

    # 3. GEOLOCALIZACIÓN (Datos Estructurados)
    # Las coordenadas no suelen ser visibles, pero están en el atributo 'data-params' del HTML.
    # Parseamos este string tipo query-param con Regex para obtener latitud/longitud precisas.
    try:
        loc_div = driver.find_element(By.CSS_SELECTOR, "div.location")
        params = loc_div.get_attribute("data-params")
        
        lat_match = re.search(r"latitude=([\d\.\-]+)", params)
        lon_match = re.search(r"longitude=([\d\.\-]+)", params)
        
        if lat_match: data["latitude"] = lat_match.group(1)
        if lon_match: data["longitude"] = lon_match.group(1)
    except: 
        pass

    # 4. CARACTERÍSTICAS TÉCNICAS
    # Iteramos sobre la lista de features para clasificar dinámicamente.
    try:
        features_items = driver.find_elements(By.CSS_SELECTOR, "ul.features-summary li.features-summary__item")
        feature_texts = []
        
        for item in features_items:
            text = item.text.lower()
            feature_texts.append(item.text)
            
            # Regex: [^\d] elimina todo lo que NO sea un dígito.
            number = re.sub(r"[^\d]", "", text)

            # Lógica condicional para asignar valores a la columna correcta
            if "hab" in text: 
                data["rooms"] = number
            elif ("baño" in text) or ("aseo" in text): 
                data["baths"] = number
            # Crítico: Diferenciar "100 m²" (tamaño) de "3.000 €/m²" (precio unitario)
            elif "m²" in text and "€" not in text:  
                data["size_m2"] = number
            elif "€/m²" in text: 
                data["price_m2"] = number
            elif "planta" in text or "bajo" in text: 
                data["floor"] = item.text
        
        data["features_list"] = " | ".join(feature_texts)
    except: 
        pass
        
    return data
```

-----

### 🧱 Bloque 3: Algoritmo Principal (Paginación y Evasión)

**[Markdown Cell]**

> ### 3\. Algoritmo de Navegación "Multi-Tab"
>
> Para evitar problemas de **Stale Element Reference** (referencias perdidas al recargar el DOM), se utiliza una estrategia de dos pasos por página:
>
> 1.  **Recolección:** Se obtienen todos los `href` de la página actual y se guardan en memoria.
> 2.  **Procesamiento en Pestañas:** Se iteran los enlaces abriéndolos en nuevas pestañas (`window.open`) mediante inyección de JavaScript.
>
> **Técnicas Anti-Scraping aplicadas:**
>
>   * **Delays Aleatorios:** `random.uniform(1.0, 2.0)` introduce variabilidad humana en los tiempos de espera para reducir el riesgo de bloqueo de IP (Ban).
>   * **ScrollIntoView:** Scrolleamos hasta el botón "Siguiente" antes de hacer click para asegurar que el navegador cargue los scripts de paginación.

**[Code Cell]**

```python
all_records = []
page_number = 1

while len(all_records) < TARGET_LISTINGS:
    
    print(f"\n--- PROCESANDO PÁGINA {page_number} (Recolectados {len(all_records)}/{TARGET_LISTINGS}) ---")
    
    # --- FASE 1: RECOLECCIÓN DE ENLACES (Main Thread) ---
    try:
        # Esperamos a que la rejilla de anuncios esté presente en el DOM
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div.ad-preview")))
        cards = driver.find_elements(By.CSS_SELECTOR, "div.ad-preview")
        
        page_listings = []
        for card in cards:
            try:
                # Extraemos HREF y Precio desde la vista de lista para minimizar peticiones
                link = card.find_element(By.CSS_SELECTOR, "a.ad-preview__title").get_attribute('href')
                price = card.find_element(By.CSS_SELECTOR, "span.ad-preview__price").text
                page_listings.append((link, price))
            except: 
                continue # Saltamos anuncios rotos o publicidad insertada
            
    except Exception as e:
        print(f"Error crítico leyendo paginación: {e}")
        break 

    print(f"Detectados {len(page_listings)} anuncios en esta página.")

    # --- FASE 2: EXTRACCIÓN PROFUNDA (Multi-Tab) ---
    for link, price in page_listings:
        if len(all_records) >= TARGET_LISTINGS: 
            break
        
        try:
            # Abrimos pestaña nueva para preservar el estado de la paginación en la pestaña 0
            driver.execute_script("window.open(arguments[0]);", link)
            
            # Cambio de contexto al driver: foco en la nueva pestaña (índice -1)
            driver.switch_to.window(driver.window_handles[-1])
            
            # Evasión de detección: Simulación de tiempo de lectura humano
            time.sleep(random.uniform(1.0, 2.0))
            
            # Extracción
            details = get_listing_details(driver)
            details["url"] = link
            details["price_total"] = price
            
            all_records.append(details)
            
            # Feedback visual reducido
            print(f"   [{len(all_records)}] {details['size_m2']}m2 | {details['location_text'][:15]}...")
            
            # Limpieza de recursos: cerramos pestaña y volvemos a la lista principal
            driver.close()
            driver.switch_to.window(driver.window_handles[0])
            
        except Exception as e:
            print(f"   Error en extracción individual: {e}")
            # Recuperación de fallos: Aseguramos volver siempre a la pestaña principal
            if len(driver.window_handles) > 1:
                driver.close()
                driver.switch_to.window(driver.window_handles[0])

    # --- FASE 3: TRANSICIÓN DE PÁGINA ---
    if len(all_records) >= TARGET_LISTINGS:
        print("Objetivo alcanzado.")
        break

    try:
        # Buscamos botón de paginación
        next_btn = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div.pagination__next a")))
        
        # Usamos JS para el click porque los banners de publicidad suelen tapar el botón
        # impidiendo un click nativo de Selenium (.click() fallaría).
        driver.execute_script("arguments[0].scrollIntoView();", next_btn)
        time.sleep(1) 
        driver.execute_script("arguments[0].click();", next_btn)
        
        page_number += 1
        time.sleep(3) # Espera pasiva para permitir recarga completa del DOM
        
    except Exception:
        print("Fin de la paginación o error de navegación.")
        break
```

-----

### 🧱 Bloque 4: Persistencia de Datos

**[Markdown Cell]**

> ### 4\. Persistencia y Exportación
>
> Cerramos el driver para liberar memoria RAM.
> Utilizamos `utf-8-sig` en la codificación del CSV. Esto es vital para proyectos en español, ya que añade el BOM (Byte Order Mark) que permite a **Excel** reconocer automáticamente tildes y caracteres como la 'ñ' sin configuración extra.

**[Code Cell]**

```python
# --- FINALIZACIÓN ---
driver.quit() # Liberación de recursos del sistema

df = pd.DataFrame(all_records)

# Exportación con compatibilidad para Excel (utf-8-sig) y separador de punto y coma
filename = f"pisos_madrid_{len(df)}.csv"
df.to_csv(filename, index=False, encoding='utf-8-sig', sep=';')
print(f"Dataset generado exitosamente: {filename}")
```

-----

### 🎓 3 Conceptos Clave para responder al profesor si te pregunta por este código:

1.  **¿Por qué usas `driver.execute_script` para hacer clic?**

      * *"Porque Selenium simula un clic físico en el centro del elemento. Si la página tiene un banner de cookies o publicidad flotante tapando el botón 'Siguiente', el clic fallaría. JavaScript fuerza el evento directamente en el código, ignorando las capas visuales."*

2.  **¿Qué es el `StaleElementReferenceException` y cómo lo evitas?**

      * *"Ocurre cuando guardo una variable de un elemento HTML, cambio de página, y al volver intento usar esa variable antigua. Lo evito recogiendo primero todos los enlaces (strings) y luego navegando, en lugar de navegar elemento a elemento."*

3.  **¿Por qué Regex y no solo `.replace()`?**

      * *"Porque los datos son impredecibles. `.replace('€', '')` funciona si solo hay euros, pero Regex es más potente: me permite decir 'quiero solo los números, ignora cualquier otra cosa', lo cual es mucho más seguro para limpiar datos sucios."*

# Prprocessing pisos.com
¡Estupendo\! Este notebook es el **corazón de la ingeniería de datos** de tu proyecto. Aquí es donde transformas "texto sucio" (descripciones humanas) en "datos limpios" (columnas analizables).

Para el profesor, este es el paso más importante después de la obtención de datos, porque demuestras habilidades de **ETL (Extract, Transform, Load)** y **NLP básico (Procesamiento de Lenguaje Natural)** mediante expresiones regulares (Regex).

Aquí tienes el desglose con comentarios de alto nivel técnico.

-----

### 1\. Carga y Desglose de Ubicación (Regex)

**[Markdown Cell]**

> ### 1\. Normalización de Datos Geográficos
>
> Los datos crudos vienen en un formato combinado string: *"Barrio (Distrito X. Madrid)"*.
> Para poder agrupar y analizar precios por zonas posteriormente, es imperativo **atomizar** esta información.
>
>   * **Técnica:** Utilizamos **Regex** con grupos de captura `()` para separar Barrio y Distrito en columnas independientes. Esto permite hacer un `groupby('district')` más adelante.

**[Code Cell]**

```python
import pandas as pd
import numpy as np
import re

# Cargamos el dataset crudo extraído en la fase anterior
df_pisos = pd.read_csv('pisos_madrid_5000.csv', sep=';')

def parse_location(text):
    """
    Parsea la cadena de ubicación compuesta para separar entidades atómicas.
    Entrada: "Bellas Vistas (Distrito Tetuán. Madrid Capital)"
    Salida: ("Bellas Vistas", "Tetuán")
    """
    # Validación de tipos: Evitamos errores de ejecución si el scraper trajo un NaNs
    if not isinstance(text, str): 
        return None, None
    
    # REGEX EXPLAINED:
    # ^(.*?)          -> Grupo 1 (Barrio): Captura todo desde el inicio...
    # \s+\(Distrito   -> ...hasta encontrar el delimitador " (Distrito"
    # \s+(.*?)\.      -> Grupo 2 (Distrito): Captura lo que sigue hasta el punto final.
    match = re.search(r'^(.*?)\s+\(Distrito\s+(.*?)\.', text)
    
    neighborhood = match.group(1).strip() if match else None
    district = match.group(2).strip() if match else None
    
    return neighborhood, district

# Aplicamos la transformación vectorial (apply) para eficiencia
loc_data = df_pisos['location_text'].apply(lambda x: parse_location(x))
df_pisos['neighborhood'] = [x[0] for x in loc_data]
df_pisos['district'] = [x[1] for x in loc_data]

df_pisos.head()
```

-----

### 2\. Minería de Direcciones Ocultas (Advanced Regex)

Esta es la parte más impresionante del script. Recuperas datos que la web intenta ocultar.

**[Markdown Cell]**

> ### 2\. Recuperación de Direcciones Exactas (Data Mining)
>
> Por privacidad, los portales ocultan la calle exacta. Sin embargo, los agentes suelen escribirla en la descripción.
>
>   * **Heurística:** Creamos un algoritmo que busca patrones de direcciones españolas (`Calle X`, `Avda Y`) dentro del texto libre.
>   * **Filtrado de Ruido:** Implementamos una lista de `forbidden_words` (palabras prohibidas) para evitar falsos positivos (ej: *"Calle tranquila"* no es una dirección real, *"Plaza de garaje"* es una característica, no una dirección).

**[Code Cell]**

```python
def construct_address_and_visibility(row):
    """
    Analiza la descripción con NLP basado en reglas para encontrar direcciones ocultas.
    Devuelve: [Dirección_Encontrada, Es_Exacta (Bool)]
    """
    desc = str(row.get('description', '')).replace('\n', ' ').strip()
    loc_text = str(row.get('location_text', ''))
    
    # Patrón Regex para prefijos viales españoles (Calle, Avda, Paseo...)
    # (?i) hace que sea insensible a mayúsculas/minúsculas
    prefix_pattern = r"(?:Calle|C\/|C\.|Avda\.|Av\.|Avenida|Paseo|Plaza|Plz\.|Glorieta|Gta\.|Ronda|Travesía)"
    
    # Regex compleja: Busca el prefijo seguido del nombre, deteniéndose ante conectores o puntuación.
    regex = fr"(?i)\b({prefix_pattern})(?:\s+de)?\s+([^,.:;\(\)]+?)(?=\s*(?:,|\.|;|\(|\)|\s+junto|\s+cerca|\s+próximo|$))"
    
    # Stop-words: Palabras que, si aparecen, invalidan el hallazgo (Falsos Positivos)
    forbidden_words = ['garaje', 'parking', 'aparcamiento', 'zona', 'finca', 'tranquila', 'principal']

    # Búsqueda iterativa de todas las posibles coincidencias
    matches = re.finditer(regex, desc)
    
    for match in matches:
        street_name = match.group(2).strip()
        
        # Filtro de calidad: Si contiene palabras prohibidas o es muy corta, se descarta
        if any(bad_word in street_name.lower() for bad_word in forbidden_words) or len(street_name) < 2:
            continue
            
        # Normalización: Estandarizamos "C/" a "Calle", etc.
        street_type = "Calle" if re.match(r'(?i)c\/|c\.', match.group(1)) else match.group(1).title()
        
        return pd.Series([f"{street_type} {street_name}", True])

    # FALLBACK: Si no encontramos calle exacta, usamos la zona genérica y marcamos showAddress=False
    if loc_text and loc_text != 'nan':
        clean_loc = re.sub(r'\s*\(Distrito\s+', ', ', loc_text) # Limpieza de formato
        clean_loc = re.sub(r'\.\s*Madrid.*$', '', clean_loc)
        return pd.Series([clean_loc.strip(), False])
    
    return pd.Series([None, False])

# Aplicamos la extracción a todo el dataset
df_pisos[['address', 'showAddress']] = df_pisos.apply(construct_address_and_visibility, axis=1)
```

> **🎓 Pregunta del Profesor:** *"¿Por qué usas Regex y no un modelo de IA como BERT o Spacy para esto?"*
> **Tu Respuesta:** *"Por eficiencia computacional y precisión en el dominio. Las direcciones tienen una estructura muy rígida (Prefijo + Nombre). Un Regex es O(n) y extremadamente rápido procesando 5000 filas, mientras que un modelo de Deep Learning sería matar moscas a cañonazos y requeriría mucho más cómputo para una tarea de extracción de patrones estructurados."*

-----

### 3\. Clasificación y Estandarización

**[Markdown Cell]**

> ### 3\. Estandarización de Tipología y Características
>
>   * **Tipología (URL Parsing):** En lugar de confiar en el título (que es marketing subjetivo), analizamos el **slug de la URL**. El CMS de la web genera la URL basándose en la categoría real de la base de datos, por lo que es una fuente de verdad ("Source of Truth") más fiable (ej: `.../atico-madrid...` vs `.../piso-madrid...`).
>   * **NLP Heurístico:** Usamos reglas lógicas para convertir texto en booleanos. Es vital distinguir contextos negativos (ej: *"Sin ascensor"* vs *"Con ascensor"*).

**[Code Cell]**

```python
# --- CLASIFICACIÓN POR URL ---
def extract_property_type(row):
    """Deriva el tipo estandarizado basándose en palabras clave del slug de la URL."""
    url = str(row.get('url', '')).lower()
    slug = url.split('/comprar/')[-1] if '/comprar/' in url else url
    
    # Jerarquía de clasificación: De más específico a más genérico
    if 'atico' in slug: return 'penthouse'
    elif 'duplex' in slug: return 'duplex'
    elif 'estudio' in slug or 'loft' in slug: return 'studio'
    elif 'casa' in slug or 'chalet' in slug: return 'chalet'
    return 'flat' # Default

# --- EXTRACCIÓN DE CARACTERÍSTICAS (NLP) ---
def nlp_description_extraction(row):
    full_text = str(row.get('description', '')).lower()
    
    # ASCENSOR: Detección de contexto positivo
    # Evitamos falsos positivos como "edificio sin ascensor" buscando preposiciones clave
    has_lift = bool(re.search(r'(con|tiene|dispone de)\s+ascensor', full_text))

    # ESTADO DEL INMUEBLE: Clasificación categórica
    status = 'good' # Valor por defecto
    if re.search(r'(obra nueva|a estrenar|promoción)', full_text):
        status = 'newDevelopment'
    elif re.search(r'(a reformar|necesita reforma|actualizar)', full_text):
        status = 'renew'

    # PARKING: Lógica compleja de inclusión
    has_parking = bool(re.search(r'(garaje|parking|plaza de (aparcamiento|coche))', full_text))
    # Detectamos si se cobra aparte
    parking_included = False
    if has_parking:
        if not re.search(r'(opcional|aparte|no incluido|precio adicional)', full_text):
             # Si no dice explícitamente que se paga aparte, asumimos incluido si dice "incluido"
             if re.search(r'(incluido|en el precio)', full_text):
                 parking_included = True

    return pd.Series([has_lift, 'exterior' in full_text, status, 
                      status == 'newDevelopment', False, has_parking, parking_included, np.nan])

# Aplicación de funciones
df_pisos['propertyType'] = df_pisos.apply(extract_property_type, axis=1)

nlp_cols = ['hasLift', 'exterior', 'status', 'newDevelopment', 'newDevelopmentFinished', 
            'parkingSpace_hasParkingSpace', 'parkingSpace_isParkingSpaceIncludedInPrice', 'parkingSpace_parkingSpacePrice']
df_pisos[nlp_cols] = df_pisos.apply(nlp_description_extraction, axis=1)
```

-----

### 4\. Armonización de Esquema (Schema Matching)

**[Markdown Cell]**

> ### 4\. Armonización del Esquema (Schema Matching)
>
> Para poder unir (merge) este dataset con los datos de **Idealista**, ambos deben compartir estrictamente la misma estructura de columnas y tipos de datos.
>
>   * **Renombrado:** Adaptamos `price_total` a `price` y `price_m2` a `priceByArea` para seguir la convención del dataset maestro.
>   * **Limpieza:** Eliminamos columnas transitorias (`features_list`, `location_text`) que ya han sido procesadas, reduciendo la dimensionalidad y el ruido.

**[Code Cell]**

```python
# Estandarización de nombres de columnas para compatibilidad con Idealista
df_pisos.rename(columns={
    'price_m2': 'priceByArea', # Convención CamelCase
    'price_total': 'price'
}, inplace=True)

# Eliminación de columnas redundantes (Raw Data)
df_pisos.drop(columns=['features_list', 'location_text'], inplace=True, errors='ignore')

# Exportación final con separador punto y coma (Estándar CSV europeo)
df_pisos.to_csv('tupisos_madrid_5000_cleaned.csv', sep=';', index=False)
print("ETL Finalizado. Dataset listo para integración.")
```

-----

### 💡 Nota para tu defensa

Este script es un ejemplo perfecto de **Limpieza de Datos**. Si el profesor te pregunta qué fue lo más difícil, puedes decir:

> *"Lo más complejo fue la **ingeniería de características (Feature Engineering)** sobre el texto libre. Tuve que diseñar una lógica para extraer direcciones ocultas y características del piso (como si tiene ascensor) distinguiendo entre contextos positivos y negativos, ya que simplemente buscar la palabra 'ascensor' me daba muchos falsos positivos cuando el anuncio decía 'sin ascensor'."*

# API Idealista
¡Cambio de tercio\! Pasamos del **Web Scraping** (fuerza bruta sobre HTML) al consumo de una **API REST** (comunicación estructurada y oficial).

Este script es mucho más "limpio" que el anterior, pero tiene sus propios desafíos, principalmente los **límites de uso (Quotas)** y la **autenticación**.

Aquí tienes el código de `scrapping_idealista_V2.ipynb` estructurado con comentarios de alto nivel para tu defensa.

-----

### 1\. Autenticación OAuth2 (El "Pasaporte")

**[Markdown Cell]**

> ### 1\. Autenticación y Seguridad (OAuth2)
>
> A diferencia del scraping anónimo, la API de Idealista requiere identificación. Implementamos el protocolo estándar **OAuth2** (Client Credentials Flow).
>
>   * **Codificación:** Las credenciales viajan codificadas en **Base64** para cumplir con los estándares de seguridad HTTP.
>   * **Token Bearer:** La API nos devuelve un "Token de Acceso" temporal. Este token es la llave que debemos enviar en la cabecera de cada búsqueda posterior.

**[Code Cell]**

```python
import requests
import base64
import urllib.parse
import json
import time

def get_access_token(api_key, api_secret):
    """
    Gestiona el protocolo OAuth2 para obtener credenciales temporales.
    Codifica las claves en Base64 y solicita un Bearer Token.
    """
    # 1. Codificación de Credenciales (URL Encode)
    # Necesario por si las claves contienen caracteres especiales
    encoded_key = urllib.parse.quote(api_key)
    encoded_secret = urllib.parse.quote(api_secret)
    concatenated_credentials = f"{encoded_key}:{encoded_secret}"
    
    # 2. Encriptación para Cabecera HTTP (Base64)
    # La API exige que la autorización vaya en formato "Basic <Base64String>"
    base64_credentials = base64.b64encode(concatenated_credentials.encode()).decode()
    
    auth_url = "https://api.idealista.com/oauth/token"
    
    headers = {
        "Authorization": f"Basic {base64_credentials}",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"
    }
    
    # 3. Solicitud del Token (Grant Type: Client Credentials)
    data = {"grant_type": "client_credentials", "scope": "read"}
    
    print("Solicitando token de acceso...")
    response = requests.post(auth_url, headers=headers, data=data)
    
    if response.status_code == 200:
        token_data = response.json()
        print("Token obtenido con éxito.")
        return token_data.get("access_token") 
    else:
        print(f"Error de autenticación: {response.status_code}")
        return None
```

-----

### 2\. Estrategia de Búsqueda Geoespacial

**[Markdown Cell]**

> ### 2\. Definición de la Búsqueda Geoespacial
>
> En lugar de usar IDs de distritos (que pueden cambiar o ser opacos), utilizamos una **estrategia geoespacial**.
>
>   * **Centro + Radio:** Definimos coordenadas latitud/longitud y un radio en metros. Esto nos permite barrer zonas específicas (ej: "Oeste de Madrid") con precisión quirúrgica.
>   * **Paginación:** La API limita los resultados a 50 por página. Implementamos un parámetro `numPage` para iterar sobre el conjunto total de datos.

**[Code Cell]**

```python
def search_properties(access_token, page):
    """
    Realiza la petición al endpoint de búsqueda (/3.5/es/search).
    Utiliza el método POST para enviar filtros complejos en el cuerpo de la petición.
    """
    search_url = "https://api.idealista.com/3.5/es/search"
    
    # Inyectamos el Token obtenido en la cabecera
    headers = {
        "Authorization": f"Bearer {access_token}"
    }
    
    # --- FILTROS DE BÚSQUEDA ---
    # Estrategia: Definimos un círculo de 11km de radio centrado en coordenadas específicas.
    search_params = {
        "operation": "sale",
        "propertyType": "homes",
        "center": "40.44417,-3.90599",    # Coordenadas del sector objetivo
        "distance": 11000,                # Radio de cobertura (metros)
        "maxPrice": 1300000,              # Filtro de negocio
        "maxItems": 50,                   # Límite máximo permitido por la API por llamada
        "numPage": page                   # Paginación dinámica
    }
    
    print(f"Consultando página {page}...")
    response = requests.post(search_url, headers=headers, data=search_params)
    
    # Control de estado HTTP
    if response.status_code == 200:
        return response.json()
    else:
        # Importante para depurar errores como 429 (Too Many Requests) o 403 (Forbidden)
        print(f"Error en búsqueda: {response.status_code}")
        return None
```

-----

### 3\. Integridad de Datos (Deduplicación)

Esta función es clave para demostrar que te preocupas por la **calidad del dato**.

**[Markdown Cell]**

> ### 3\. Control de Duplicados e Integridad
>
> Las APIs de inmobiliarias son dinámicas: si se inserta un piso nuevo mientras paginamos, los resultados pueden desplazarse, provocando que descarguemos el mismo piso dos veces en páginas consecutivas.
>
>   * **Solución:** Mantenemos un conjunto global (`set`) de `propertyCode`. Verificamos cada resultado nuevo contra este historial. Si detectamos duplicados, sabemos que estamos solapando datos o llegando al final real de la lista.

**[Code Cell]**

```python
# Conjunto global para búsqueda O(1) instantánea
SEEN_PROPERTY_CODES = set()

def check_incremental_duplicates(current_page_results, current_page_number, code_key="propertyCode"):
    """
    Verifica si los inmuebles de la página actual ya han sido procesados.
    Actúa como mecanismo de seguridad ante desplazamientos de paginación.
    """
    if 'elementList' not in current_page_results:
        return

    duplicates_found = []
    current_codes = []
    
    for prop in current_page_results['elementList']:
        code = prop.get(code_key)
        
        # Verificación contra el histórico acumulado
        if code in SEEN_PROPERTY_CODES:
            duplicates_found.append(code)
        else:
            current_codes.append(code)

    # Reporting de calidad del dato
    if duplicates_found:
        print(f"AVISO: {len(duplicates_found)} duplicados detectados en página {current_page_number}.")
        
    # Actualización del conocimiento global
    SEEN_PROPERTY_CODES.update(current_codes)
```

-----

### 4\. Ejecución y Manejo de Límites (Rate Limiting)

Aquí es donde comentamos el error `429` que salía en tu archivo original. Es vital explicarlo.

**[Markdown Cell]**

> ### 4\. Bucle Principal y Gestión de Rate Limits
>
> Iteramos solicitando páginas consecutivas.
>
>   * **Manejo de Errores (Error 429):** En la ejecución se observa un error `429 Too Many Requests`. Esto ocurre porque la API de Idealista tiene un límite estricto de peticiones por segundo (QPS) y por mes.
>   * **Persistencia:** Guardamos cada página en un JSON individual (`dump`) inmediatamente. Esto es una estrategia de **"Checkpointing"**: si el script falla en la página 20, no perdemos las 19 anteriores.

**[Code Cell]**

```python
# Iteramos desde la página 2 hasta la 25 (ajustable según cuota disponible)
for page in range(2, 26):
    
    # Credenciales (Ocultas/Hardcoded para el ejemplo)
    CLIENT_KEY = "TU_API_KEY"  
    CLIENT_SECRET = "TU_SECRET" 
    
    # 1. Autenticación
    # NOTA TÉCNICA: En un entorno productivo óptimo, pediríamos el token 
    # FUERA del bucle y lo reutilizaríamos hasta que caduque (normalmente 1 hora).
    # Pedirlo en cada iteración consume cuota y provoca errores 429 más rápido.
    token = get_access_token(CLIENT_KEY, CLIENT_SECRET)
    
    if token:
        # 2. Petición de Datos
        search_results = search_properties(token, page=page)
        
        if search_results:
            # 3. Guardado Atómico (JSON por página)
            # Garantiza que no perdemos datos si el script crashea a mitad
            filename = f'search_results_oeste_{page}.json'
            
            with open(filename, 'w', encoding='utf-8') as f:
                # ensure_ascii=False permite guardar tildes y ñ correctamente
                f.write(json.dumps(search_results, indent=2, ensure_ascii=False))
            
            print(f"Página {page} guardada en: {filename}")
            
            # Verificación de integridad
            check_incremental_duplicates(search_results, page)
        else:
            print("Deteniendo ejecución por error en la API (posible límite de cuota 429).")
            break
            
    # Pausa de cortesía para no saturar la API
    time.sleep(1) 
```

-----

### 🎓 3 Preguntas de Defensa sobre la API

Si el profesor ve el error en el output o quiere probarte, te preguntará esto:

1.  **"Veo un error 429 en tu log. ¿Qué significa y cómo se soluciona?"**

      * **Respuesta:** *"Significa 'Too Many Requests'. La API me bloqueó temporalmente por hacer demasiadas peticiones seguidas. El error en mi código fue pedir un **token nuevo** en cada vuelta del bucle. La solución correcta es pedir el token una sola vez al principio, reutilizarlo para todas las páginas, y poner un `time.sleep()` más largo entre peticiones."*

2.  **"¿Qué ventaja tiene esto sobre el código de Selenium que vimos antes?"**

      * **Respuesta:** *"Estructura y Estabilidad. Selenium depende de que el diseño visual de la web no cambie (selectores CSS). La API me devuelve un JSON estructurado que no cambia aunque ellos rediseñen la web entera. Además, el JSON es mucho más ligero de descargar que todo el HTML+Imágenes."*

3.  **"¿Por qué guardas un archivo JSON por cada página en lugar de uno grande al final?"**

      * **Respuesta:** *"Es una estrategia de seguridad ante fallos. Como las APIs tienen límites y la red puede caerse, si intento guardar todo al final y falla en la página 99, pierdo todo. Guardando página a página, aseguro tener los datos incrementalmente."*

# Preprocessing Idealista API

### 1\. Fusión y Deduplicación (El "Reducer")

**[Markdown Cell]**

> ### 1\. Consolidación de Resultados (Merge & Deduplicate)
>
> Al extraer datos de una API de forma paginada, terminamos con cientos de archivos JSON pequeños (`page_1.json`, `page_2.json`...).
> Este bloque tiene dos objetivos críticos:
>
> 1.  **Fusión:** Unificar todos los archivos en una sola estructura en memoria.
> 2.  **Deduplicación:** Las inmobiliarias suelen pagar para que sus anuncios salgan en varias zonas o listas ("Top Listing"), o la paginación puede desplazarse. Usamos el `propertyCode` (ID único del inmueble) para asegurar que cada casa aparezca una sola vez en nuestro dataset final.

**[Code Cell]**

```python
import json
import glob
import os

def merge_and_deduplicate_jsons(output_filename='merged_resultsv2.json'):
    print("--- INICIANDO FUSIÓN Y DESDUPLICACIÓN ---")
    
    # 1. Patrón de Búsqueda: 'glob' es muy eficiente para encontrar archivos en disco
    file_pattern = 'search_results*.json'
    filenames = glob.glob(file_pattern)
    
    if not filenames:
        print("No se encontraron archivos de datos.")
        return

    # 2. Estructuras de Control (Set para O(1) lookup)
    unique_codes = set()      # Memoria rápida para verificar duplicados
    merged_elements = []      # Lista final de objetos limpios
    duplicates_count = 0
    
    # 3. Iteración sobre archivos físicos
    for filename in filenames:
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
                # Validación de estructura (Defensive Programming)
                if 'elementList' in data and isinstance(data['elementList'], list):
                    for element in data['elementList']:
                        code = element.get('propertyCode')
                        
                        # LÓGICA DE UNICIDAD
                        if code and code not in unique_codes:
                            unique_codes.add(code)
                            merged_elements.append(element)
                        elif code:
                            duplicates_count += 1 # Tracking de calidad del dato
                            
        except json.JSONDecodeError:
            print(f"   ❌ Archivo corrupto: {filename}")

    # 4. Persistencia del resultado unificado
    final_data = {
        "total_unique_properties": len(merged_elements),
        "discarded_duplicates": duplicates_count,
        "elementList": merged_elements
    }

    with open(output_filename, 'w', encoding='utf-8') as f:
        json.dump(final_data, f, indent=2, ensure_ascii=False)
            
    print(f"🎉 Proceso completado. Duplicados eliminados: {duplicates_count}")

merge_and_deduplicate_jsons()
```

-----

### 2\. Aplanado de Datos (JSON Flattening)

Las APIs devuelven datos anidados (ej: `precio` dentro de `priceInfo` dentro de `operation`). `Pandas` nos salva la vida aquí.

**[Markdown Cell]**

> ### 2\. Transformación de JSON a Tabular (Flattening)
>
> Los datos de la API son **jerárquicos** (diccionarios anidados). Para poder entrenar modelos de Machine Learning, necesitamos una estructura **tabular 2D**.
>
>   * **Técnica:** Utilizamos `pd.json_normalize`. Esta función "aplana" el JSON, convirtiendo claves anidadas en columnas con nombres compuestos (ej: `detailedType.typology` -\> `detailedType_typology`).
>   * **Normalización de Celdas:** Convertimos listas complejas (como características extra) en strings JSON válidos para que no rompan el formato CSV.

**[Code Cell]**

```python
import pandas as pd
import numpy as np
import json

filename = "merged_resultsv2.json"

with open(filename, 'r', encoding='utf-8') as f:
    data = json.load(f)

# Extracción de la lista de diccionarios
props = data['elementList'] if isinstance(data, dict) else data

# APLANADO (Flattening): Convierte JSON anidado en columnas planas separadas por '_'
# Ejemplo: { "priceInfo": { "amount": 100 } }  --> Columna: priceInfo_amount
df = pd.json_normalize(props, sep='_')

# Función auxiliar para manejar tipos de datos complejos (listas dentro de celdas)
def normalize_cell(v):
    if v is None: return np.nan
    # Si la celda contiene una lista o dict, la convertimos a string para poder guardarla en CSV
    if isinstance(v, (list, dict)):
        return json.dumps(v, ensure_ascii=False)
    return v

df = df.map(normalize_cell) # .map es el estándar moderno en Pandas (sustituye a applymap)

# Guardamos una copia maestra antes de filtrar
df.to_csv("properties_dataset_raw.csv", index=False)
```

-----

### 3\. Limpieza y Selección de Features

Aquí aplicamos reglas de negocio para dejar el dataset listo para unirlo con `pisos.com`.

**[Markdown Cell]**

> ### 3\. Limpieza y Estandarización (Data Cleansing)
>
> Seleccionamos solo las columnas relevantes para el negocio y aplicamos correcciones específicas:
>
>   * **Plantas (Floors):** La API devuelve `'bj'` para bajos. Estandarizamos esto a `0` para tener una columna numérica continua.
>   * **Imputación de Estado:** Usamos lógica cruzada. Si el campo `status` es nulo pero `newDevelopment` es True, deducimos que el estado es "Obra Nueva".

**[Code Cell]**

```python
# Selección de columnas útiles (Feature Selection)
# Descartamos columnas técnicas de la API (ej: 'suggestedTexts', 'thumbnails')
columns_to_keep = [
    'propertyCode', 'numPhotos', 'floor', 'price', 'propertyType', 'size', 
    'exterior', 'rooms', 'bathrooms', 'address', 'district', 'neighborhood', 
    'latitude', 'longitude', 'hasLift', 'priceByArea', 'status', 'newDevelopment'
]

df_cleaned = df[columns_to_keep].copy()

# LIMPIEZA DE PISOS (Data Standardization)
# Convertimos categorías de texto ('bj') a representación numérica (0)
df_cleaned['floor'] = df_cleaned['floor'].replace('bj', 0)

# IMPUTACIÓN DE VALORES NULOS (Business Logic Imputation)
# Regla: Si status es NaN pero es Obra Nueva --> status = 'New Development'
df_cleaned['status'] = df_cleaned.apply(
    lambda row: 'New Development' if pd.isna(row['status']) and row['newDevelopment'] == True 
    else row['status'], axis=1
)

# Eliminamos la columna redundante tras la imputación
df_cleaned.drop(columns=['newDevelopment'], inplace=True)

# Guardado final listo para merge
df_cleaned.to_csv("properties_dataset_idealista_cleaned.csv", index=False)
```

-----

### 🎓 3 Preguntas Clave para tu Defensa (Data Engineering)

1.  **"¿Por qué usas `pd.json_normalize` en lugar de cargar el JSON directamente en Pandas?"**

      * **Respuesta:** *"Porque el JSON de Idealista tiene varios niveles de profundidad (datos anidados). Si uso `pd.DataFrame(data)`, tendría columnas con diccionarios enteros dentro. `json_normalize` expande esos diccionarios en columnas independientes automáticamente, ahorrándome horas de parseo manual."*

2.  **"¿Cómo manejaste los duplicados entre las distintas páginas de la API?"**

      * **Respuesta:** *"Implementé una estrategia de consolidación usando un conjunto (`set`) de `propertyCode`. Al fusionar los archivos JSON, comprobaba si el ID del inmueble ya existía en mi conjunto. Esto es mucho más eficiente que cargar todo con duplicados y luego hacer un `drop_duplicates` en Pandas, especialmente con grandes volúmenes de datos."*

3.  **"Veo que conviertes 'bj' a 0 en la columna de planta. ¿Por qué?"**

      * **Respuesta:** *"Para el modelado posterior. Los modelos de regresión funcionan mejor con variables numéricas. 'Bajo' es conceptualmente un piso 0. Al convertirlo, transformo una variable categórica en una numérica ordinal, lo que permite al modelo entender la relación lineal entre la altura del piso y el precio."*


# Merge y Enriquecimiento IA 

### 1\. Normalización y Limpieza de TuPisos

Antes de unir, hay que "traducir" el dialecto de TuPisos al de Idealista.

**[Markdown Cell]**

> ### 1\. Armonización de Esquemas (Schema Mapping)
>
> Tenemos dos datasets con estructuras diferentes. Idealista es nuestra "fuente maestra".
>
>   * **Reto:** TuPisos tiene el precio como texto sucio (`"380.000 €"`) y nombres de columnas distintos (`size_m2` vs `size`).
>   * **Solución:** Implementamos una limpieza manual antes de la fusión. Eliminamos símbolos de moneda, corregimos el separador de miles (el punto europeo) y renombramos columnas para que coincidan exactamente con las de Idealista.

**[Code Cell]**

```python
# Añadimos columna de trazabilidad (Lineage)
df_idealista['origin'] = 'idealista'
df_pisos['origin'] = 'pisos'

# --- LIMPIEZA CRÍTICA DE TUPISOS ---
# 1. Renombrado de columnas para coincidir con el esquema maestro (Idealista)
if 'size_m2' in df_pisos.columns:
    df_pisos['size'] = df_pisos['size_m2']
    df_pisos.drop(columns=['size_m2'], inplace=True)

# 2. Limpieza de Precios (String -> Float)
# Convertimos "380.000 €" -> 380000.0
if 'price' in df_pisos.columns:
    def clean_tupisos_price(price):
        if pd.isna(price): return None
        if isinstance(price, str):
            # Eliminamos €, espacios y puntos de miles. Reemplazamos coma decimal por punto.
            cleaned = price.replace('€', '').replace(' ', '').replace('.', '').replace(',', '.')
            try:
                return float(cleaned)
            except:
                return None
        return float(price)
    
    df_pisos['price'] = df_pisos['price'].apply(clean_tupisos_price)

# 3. Estandarización de baños
if 'baths' in df_pisos.columns:
    df_pisos.rename(columns={'baths': 'bathrooms'}, inplace=True)
```

-----

### 2\. La Fusión (Vertical Stacking)

**[Markdown Cell]**

> ### 2\. Fusión Vertical (Concatenación)
>
> Al tener ya las columnas alineadas, realizamos un `stacking` vertical.
>
>   * **Técnica:** Usamos `pd.concat([df1, df2], axis=0)`. No usamos `merge` porque no estamos cruzando datos por una clave común, sino agregando más observaciones (filas) a nuestro dataset.
>   * **Casteo de Tipos:** Forzamos que las columnas numéricas sean `float` o `int` y rellenamos los booleanos nulos (`NaN`) con `False` (asunción de negocio conservadora: si no dice que tiene ascensor, asumimos que no lo tiene).

**[Code Cell]**

```python
# Fusión vertical de los dos Dataframes
df_master = pd.concat([df_idealista, df_pisos], axis=0, ignore_index=True)

# --- TYPE CASTING Y GESTIÓN DE NULOS ---
# Aseguramos que los números sean números (gestión de errores 'coerce' convierte fallos en NaN)
numeric_cols = ['price', 'size', 'rooms', 'bathrooms', 'latitude', 'longitude']
for col in numeric_cols:
    df_master[col] = pd.to_numeric(df_master[col], errors='coerce')

# Gestión de Booleanos: Imputación de nulos a False
bool_cols = ['hasLift', 'exterior', 'parkingSpace_hasParkingSpace']
for col in bool_cols:
    df_master[col] = df_master[col].fillna(False).astype(bool)

# Guardado del Dataset Maestro
df_master.to_csv("../data/2-joined_tupisos_idealista.csv", index=False, encoding='utf-8-sig', sep=';')
```

-----

### 3\. Enriquecimiento con IA Generativa (Vertex AI) 🤖✨

Este es el punto diferenciador de tu TFM/Proyecto. Usar un LLM para limpiar datos.

**[Markdown Cell]**

> ### 3\. Enriquecimiento Semántico con Vertex AI (Gemini)
>
> Las descripciones de los pisos contienen información valiosa (piscina, okupación, nuda propiedad) que no está en las columnas estructuradas.
>
>   * **Estrategia:** Utilizamos el modelo **Gemini 2.5 Flash** de Google Cloud Vertex AI.
>   * **Ingeniería de Prompt:** Diseñamos un prompt específico que actúa como "Analista Inmobiliario", instruyendo al modelo para extraer características booleanas y **formatear la salida estrictamente como JSON**.
>   * **Configuración Determinista:** Fijamos la `temperature=0.0` para que el modelo sea lo más preciso y menos "creativo" posible.

**[Code Cell]**

```python
import json
import vertexai
from vertexai.generative_models import GenerativeModel, GenerationConfig

# Inicialización del Modelo (Gemini 2.5 Flash es rápido y barato para esta tarea)
model = GenerativeModel("gemini-2.5-flash")

def analyze_properties(description):
    """
    Función ETL con IA: Transforma texto libre -> JSON Estructurado.
    Detecta Piscina, Calefacción, Aire Acondicionado y riesgos legales (Okupas/Nuda Propiedad).
    """
    
    # PROMPT ENGINEERING: Definición clara de reglas de extracción
    prompt = f"""
    Actúa como un analista de datos inmobiliarios. 
    Analiza la siguiente descripción y extrae las características en formato JSON.
    
    REGLAS DE NEGOCIO:
    - Ocupada (bool): True si menciona "Okupa", "Sin posesión", "No visitable".
    - NudaPropiedad (bool): True si menciona "Usufructo" o "Inquilino vitalicio".
    
    Descripción: "{description}"
    
    Responde ÚNICAMENTE con este JSON:
    {{ "hasPiscina": bool, "hasCalefaccion": bool, "hasAire": bool, "Ocupada": bool, "NudaPropiedad": bool }}
    """
    
    # Configuración para forzar salida JSON válida (JSON Mode)
    config = GenerationConfig(
        temperature=0.0, # Determinismo máximo
        response_mime_type="application/json"
    )

    try:
        response = model.generate_content(prompt, generation_config=config)
        return json.loads(response.text) # Convertimos string JSON a Dict Python
    except Exception as e:
        # Manejo de errores silencioso para no detener el proceso por una fila
        return {"hasPiscina": None, "hasCalefaccion": None, "hasAire": None, "Ocupada": None, "NudaPropiedad": None}

# Aplicación vectorial sobre el dataframe (Puede tardar y tener coste)
# results = df_master['description'].apply(analyze_properties) 
```

-----

### 🎓 Preguntas de Defensa (Nivel Alto)

Prepárate para estas preguntas, son las que separan el aprobado del sobresaliente:

1.  **"¿Por qué usas un LLM (Gemini) en lugar de una búsqueda de palabras clave (Regex) para detectar 'Piscina'?"**

      * **Respuesta:** *"Por el contexto semántico. Un Regex simple fallaría con frases como 'No tiene piscina' (falso positivo) o 'Preciosa alberca en el jardín' (falso negativo). El LLM entiende el lenguaje natural y la negación, ofreciendo mucha mayor precisión en la extracción de datos."*

2.  **"¿Cómo garantizas que el LLM no 'alucine' o invente datos?"**

      * **Respuesta:** *"Utilizo dos técnicas: 1) Configuro la temperatura a 0.0 para eliminar la creatividad. 2) Utilizo el `response_mime_type='application/json'`, que fuerza al modelo a ceñirse estrictamente al esquema de datos que le he pedido, reduciendo drásticamente las alucinaciones."*

3.  **"Al unir los datasets, ¿qué hiciste con los datos faltantes que tenía TuPisos pero Idealista sí tenía (o viceversa)?"**

      * **Respuesta:** *"Al usar `pd.concat`, las columnas que no existen en una fuente se rellenan con `NaN` (nulos). Posteriormente, hice una imputación de negocio: en las columnas booleanas (como `hasLift`), asumí que un valor nulo significa `False` (ausencia de característica), para poder procesarlo numéricamente."*

4.  **"¿Por qué usas 'gemini-2.5-flash'?"**

      * **Respuesta:** *"Porque tengo que procesar miles de filas. El modelo Flash es mucho más rápido y económico que la versión Pro, y para una tarea de extracción sencilla como esta, tiene la capacidad suficiente."*

# Datos de Distritos y Ayuntamiento: COntexto


### 1\. Ingesta y Filtrado de Datos Excel

**[Markdown Cell]**

> ### 1\. Ingesta de Datos Institucionales (Ayuntamiento de Madrid)
>
> Cargamos el fichero oficial `FichasDistritales.xlsx`.
>
>   * **Reto:** Los Excel institucionales suelen tener formatos complejos (múltiples pestañas, cabeceras sucias).
>   * **Limpieza:** Seleccionamos la hoja específica 'Indicadores' y limpiamos espacios en blanco (`strip`) en las columnas de texto para asegurar que los filtros funcionen correctamente (ej: evitar que `" Retiro "` sea diferente de `"Retiro"`).

**[Code Cell]**

```python
import pandas as pd

# Carga de la hoja específica donde residen los KPIs
# sheet_name='Indicadores' es vital porque el Excel tiene múltiples pestañas de metadatos
df = pd.read_excel('2024_06_FichasDistritales_v4.xlsx', sheet_name='Indicadores')

# Limpieza de strings (Trim/Strip)
# Elimina espacios invisibles al principio y final que romperían los cruces de datos posteriores
df['Lugar'] = df['Lugar'].str.strip()
df['Indicador'] = df['Indicador'].str.strip()

# Filtrado Jerárquico:
# El dataset contiene datos de toda la ciudad ('Ciudad de Madrid') y de los distritos.
# Excluimos el agregado total para quedarnos solo con el desglose por zonas.
df_filtered = df[df['Lugar'] != 'Ciudad de Madrid']
```

-----

### 2\. Pivotaje (De Formato Largo a Ancho) 🔄

Este es el paso técnico más importante de este script.

**[Markdown Cell]**

> ### 2\. Reestructuración de Datos (Pivoting)
>
> El dataset original viene en formato **"Long"** (una fila por cada indicador y distrito).
>
>   * **Transformación:** Necesitamos formato **"Wide"** (una fila por distrito, y cada indicador como una columna) para poder unirlo con nuestro dataset de precios.
>   * **Técnica:** Usamos `pivot_table`, donde el índice será el Distrito (`Lugar`) y las columnas serán los distintos KPIs (`Indicador`).

**[Code Cell]**

```python
# Transformación Long-to-Wide
df_pivot = df_filtered.pivot_table(
    index='Lugar',       # Las filas serán los distritos
    columns='Indicador', # Los valores de esta columna se convertirán en las nuevas cabeceras
    values='Valor',      # El dato numérico a rellenar
    aggfunc='first'      # En caso de duplicados, tomamos el primero (aunque no debería haber)
)

# Aplanamos el índice para trabajar cómodamente
df_pivot = df_pivot.reset_index()

# Renombrado de la clave primaria para el futuro JOIN
# Cambiamos 'Lugar' por 'Distrito' para que coincida con nuestro dataset maestro de Idealista
df_pivot = df_pivot.rename(columns={'Lugar': 'Distrito'})
```

-----

### 3\. Ingeniería de Características (Nuevos KPIs)

**[Markdown Cell]**

> ### 3\. Creación de KPIs Derivados (Feature Engineering)
>
> Los datos crudos a veces no son suficientes. Creamos métricas relativas para comparar distritos de distinto tamaño de forma justa.
>
>   * **Densidad de Población:** Dividimos habitantes entre superficie (Hectáreas). Esto es un proxy de la **demanda habitacional**.
>   * **Parque Inmobiliario Total:** Sumamos Catastro de Vivienda, Oficinas y Comercial para entender la saturación constructiva de la zona.

**[Code Cell]**

```python
# 1. Densidad Poblacional (Habitantes / Superficie)
# Métrica clave para correlacionar con precios: a mayor densidad, suele haber mayor precio por m2
df_pivot['densidad_poblacion'] = df_pivot['Población'] / df_pivot['Superficie (Ha)']

# 2. Volumen de Activos Inmobiliarios
# Suma de las tipologías principales para estimar el tamaño del mercado en ese distrito
df_pivot['total_inmuebles'] = (
    df_pivot['Inmuebles Catastro (Uso Residencial)'] + 
    df_pivot['Inmuebles Catastro (Uso Oficinas)'] + 
    df_pivot['Inmuebles Catastro (Uso Comercial)']
)

# Vista previa para validar los cálculos
df_pivot[['Distrito', 'densidad_poblacion', 'total_inmuebles']].head()
```

-----

### 4\. Exportación

**[Markdown Cell]**

> ### 4\. Persistencia de Datos Estáticos
>
> Guardamos el dataset enriquecido. Este CSV actuará como una **tabla dimensional** en nuestro modelo de datos, uniéndose a la tabla de hechos (los pisos) mediante la columna `Distrito`.

**[Code Cell]**

```python
# Guardado en CSV limpio
df_pivot.to_csv('datos_distritos_madrid_limpio.csv', index=False)
print("Datos de distritos procesados y guardados.")
```

-----

### 🎓 Preguntas de Defensa (Contexto de Negocio)

Si el profesor te pregunta por qué te molestaste en buscar estos datos, aquí tienes las respuestas ganadoras:

1.  **"¿Por qué transformaste los datos con un `pivot_table`?"**

      * **Respuesta:** *"Porque los datos del Ayuntamiento venían en formato 'tidy' o largo (muchas filas para un mismo distrito). Para poder entrenar un modelo de Machine Learning, necesito que cada distrito sea una única observación (una fila) con todas sus características como columnas. El pivotaje hace esa transposición."*

2.  **"¿Para qué sirve calcular la densidad de población?"**

      * **Respuesta:** *"El precio de la vivienda no solo depende de los metros cuadrados del piso, sino de la presión demográfica. La densidad es una variable exógena que me permite explicar por qué un piso de 50m² en Chamberí (alta densidad/demanda) es más caro que uno igual en Villaverde."*

3.  **"¿Cómo vas a cruzar esto con tus datos de Idealista?"**

      * **Respuesta:** *"Utilizaré la columna `Distrito` como clave primaria (Key) para hacer un `LEFT JOIN`. Así, cada uno de los 18.000 pisos de mi dataset original heredará automáticamente la renta per cápita y la densidad de su distrito."*

# EDA y Modelos
ipynb

# preguntas

### 1. 🎯 Project Goal (El Objetivo)
*Si te preguntan: "¿De qué trata este proyecto?" o "¿Cuál era tu objetivo?"*

> Actualmente, el mercado es ineficiente: los inversores pierden horas buscando manualmente en portales. Mi solución automatiza este proceso creando un **pipeline E2E (End-to-End)** que:
> 1.  **Centraliza** la oferta de múltiples fuentes (Idealista, TuPisos y Ayuntamiento).
> 2.  **Enriquece** los datos usando IA Generativa para estructurar información oculta en las descripciones.
> 3.  **Detecta anomalías** de precio (oportunidades) basándose en modelos de Machine Learning y no solo en la intuición."

---

### 2. 💡 Key Findings (Hallazgos Clave)
*Si te preguntan: "¿Qué descubriste?" o "¿Qué insights sacaste de los datos?"*

Céntrate en 3 puntos: uno técnico, uno de negocio y una curiosidad.

**Tu respuesta:**
> "Destacaría tres hallazgos principales:
>
> 1.  **Dominio del Algoritmo:** En la comparativa de modelos, el **Boosted Tree (XGBoost)** superó claramente a la Regresión Lineal y a las Redes Neuronales Profundas (DNN). Esto confirma que, para datos tabulares estructurados en Real Estate, los árboles de decisión siguen siendo el estado del arte.
>
> 2.  **La Paradoja de los 'Amenities':** Descubrimos que variables como 'Tener Piscina' correlacionan negativamente con el precio por $m^2$ en el global de Madrid. Esto no significa que la piscina baje el valor, sino que actúa como **proxy de ubicación**: las piscinas están en la periferia (donde el suelo es barato), mientras que el centro (donde el suelo es caro) carece de ellas.
>
> 3.  **Eficiencia del Mercado:** De 18.000 inmuebles analizados, mi algoritmo de Z-Score solo identificó unas **900 oportunidades reales** (aprox. el 5%). Esto demuestra que el 95% del mercado está ajustado a precio o sobrevalorado, justificando la necesidad de una herramienta de filtrado automático."

---

### 3. 🚀 State-of-the-Art (El Estado del Arte)
*Si te preguntan: "¿Cómo se compara esto con lo que ya existe?" o "¿Qué tiene de innovador?"*

Aquí tienes que presumir de tu arquitectura moderna.

**Tu respuesta:**
> "Este proyecto va más allá de los **AVM (Automated Valuation Models)** tradicionales que usan solo regresiones lineales simples. Mi enfoque incorpora tres avances del estado del arte actual:
>
> 1.  **LLM-Augmented ETL:** No solo limpio datos, uso **Gemini (GenAI)** para extraer características no estructuradas (nuda propiedad, okupación) que los modelos tradicionales ignoran.
> 2.  **In-Database Machine Learning:** Al usar **BigQuery ML**, entreno los modelos directamente donde residen los datos, eliminando la latencia de movimiento de datos y permitiendo escalabilidad masiva sin depender de la RAM de mi máquina local.
> 3.  **Arquitectura de Microservicios:** La solución está desacoplada. La ingesta, el almacenamiento (Data Warehouse) y la visualización (Streamlit) funcionan de forma independiente, siguiendo las mejores prácticas de MLOps."

---

### ¡Data Analysis Techniques (La Metodología)
> "He utilizado un enfoque híbrido combinando técnicas clásicas y modernas:
>
> * **Para la Ingesta:** Utilicé **Web Scraping avanzado** con Selenium (manejando renderizado dinámico del DOM) y consumo de **APIs REST** con autenticación OAuth2.
> * **Para el Preprocesamiento:** Combiné **Regex** para patrones rígidos (direcciones) con **LLMs** para extracción semántica.
> * **Para el Modelado:** Entrené modelos de regresión supervisada (DNN y Gradient Boosting) optimizando hiperparámetros como el *learning rate* y la regularización L1/L2 para evitar el *overfitting*.
> * **Para la Detección de Oportunidades:** No me limité a la predicción del modelo; implementé un **análisis de residuos** y cálculo de **Z-Scores** segmentados por distrito para encontrar anomalías estadísticas (outliers) en el precio."
