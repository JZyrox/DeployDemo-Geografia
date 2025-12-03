import streamlit as st
import psycopg2
import pandas as pd
import altair as alt
import re
from dotenv import load_dotenv
import os
from collections import Counter

# Cargar variables del archivo .env o del entorno de Render
load_dotenv()

def conectar_db():
    try:
        conexion = psycopg2.connect(
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT")
        )
        return conexion
    except Exception as e:
        st.error(f"Error al conectar con la base de datos: {e}")
        return None




# --- Cargar conectores ---
@st.cache_data
def cargar_conectores():
    try:
        with open("conectores.txt", "r", encoding="utf-8") as f:
            return [line.strip().lower() for line in f.readlines()]
    except FileNotFoundError:
        st.warning("⚠️ No se encontró el archivo 'conectores.txt'. Se continuará sin conectores.")
        return []

# --- Procesar texto ---
def analizar_texto(texto, conectores):
    texto_limpio = re.sub(r"[.,;:¿?!¡()\[\]\"']", "", texto.lower())
    palabras = texto_limpio.split()
    palabras_filtradas = [p for p in palabras if p not in conectores]
    return palabras_filtradas

# --- Buscar en la base de datos ---
def buscar_en_bd(palabras):
    conexion = conectar_db()
    if not conexion:
        return pd.DataFrame()

    cursor = conexion.cursor()
    resultados = []
    for palabra, conteo in Counter(palabras).items():
        cursor.execute("""
            SELECT palabra, porcentaje_identidad, sinonimos
            FROM palabras_clave
            WHERE LOWER(palabra) = LOWER(%s);
        """, (palabra,))
        fila = cursor.fetchone()
        if fila:
            resultados.append({
                "Palabra": fila[0],
                "Frecuencia": conteo,
                "Identidad (%)": float(fila[1]),
                "Sinónimos": fila[2]
            })
        else:
            resultados.append({
                "Palabra": palabra,
                "Frecuencia": conteo,
                "Identidad (%)": 0,
                "Sinónimos": "No encontrados"
            })
    conexion.close()
    return pd.DataFrame(resultados)

# --- Interfaz principal ---
def app():
    st.title("Analizador de Texto Geográfico")
    st.write("Analiza un texto, busca palabras clave y consulta coincidencias en tu base de datos geográfica.")

    conectores = cargar_conectores()

    texto = st.text_area("✍️ Escribe o pega tu texto aquí:", height=200)
    palabra_buscar = st.text_input("🔍 Buscar palabra o grafía dentro del texto (opcional):")

    if st.button("Analizar texto"):
        if not texto.strip():
            st.warning("Por favor ingresa un texto antes de analizar.")
            return

        with st.spinner("Procesando texto..."):
            palabras = analizar_texto(texto, conectores)
            df_resultados = buscar_en_bd(palabras)

            # --- Cálculos ---
            total_palabras = len(palabras)
            coincidencias = df_resultados[df_resultados["Identidad (%)"] > 0]
            total_coincidencias = len(coincidencias)
            porcentaje_coincidencia = (total_coincidencias / total_palabras) * 100 if total_palabras > 0 else 0
            promedio_identidad = coincidencias["Identidad (%)"].mean() if not coincidencias.empty else 0

            st.success(f"✅ Análisis completado.")
            st.write(f"**Palabras totales:** {total_palabras}")
            st.write(f"**Coincidencias encontradas:** {total_coincidencias}")
            st.write(f"**Porcentaje de coincidencia:** {porcentaje_coincidencia:.2f}%")
            st.write(f"**Promedio de identidad total:** {promedio_identidad:.2f}%")

            # --- Palabras detectadas ---
            st.subheader("📘 Palabras detectadas (sin conectores):")
            st.write(", ".join(palabras))

            # --- Buscador dentro del texto ---
            if palabra_buscar:
                encontrados = [p for p in palabras if palabra_buscar.lower() in p]
                if encontrados:
                    st.info(f"Coincidencias con '{palabra_buscar}': {', '.join(encontrados)}")
                else:
                    st.warning(f"No se encontró '{palabra_buscar}' en el texto.")

            # --- Resultados de la base de datos ---
            st.subheader("📊 Resultados con frecuencia de palabras:")
            st.dataframe(df_resultados.sort_values(by="Frecuencia", ascending=False))

            # --- Gráfico de Identidad ---
            st.subheader("📈 Gráfico de Identidad de Palabras")
            chart1 = alt.Chart(df_resultados[df_resultados["Identidad (%)"] > 0]).mark_bar().encode(
                x=alt.X("Palabra:N", sort="-y"),
                y=alt.Y("Identidad (%):Q"),
                tooltip=["Palabra", "Frecuencia", "Identidad (%)", "Sinónimos"],
                color="Identidad (%):Q"
            ).properties(width=700, height=400)
            st.altair_chart(chart1, use_container_width=True)

            # --- Gráfico de Frecuencia ---
            st.subheader("📊 Frecuencia de Palabras (todas)")
            chart2 = alt.Chart(df_resultados).mark_bar().encode(
                x=alt.X("Palabra:N", sort="-y"),
                y=alt.Y("Frecuencia:Q"),
                tooltip=["Palabra", "Frecuencia"],
                color="Frecuencia:Q"
            ).properties(width=700, height=400)
            st.altair_chart(chart2, use_container_width=True)

# --- Estilos personalizados ---
st.markdown("""
<style>
.stApp {
    background: linear-gradient(160deg, #0d1b2a 0%, #1b4332 100%);
    color: #e8f1f2;
}
h1, h2, h3 {
    color: #a9dfbf !important;
    text-align: center;
    font-family: 'Segoe UI', sans-serif;
}
textarea, input {
    background-color: #1e272e !important;
    color: #f1f2f6 !important;
    border-radius: 8px !important;
}
.stButton>button {
    background-color: #1e8449;
    color: white;
    border-radius: 8px;
    padding: 0.5em 1.2em;
    font-weight: bold;
}
.stButton>button:hover {
    background-color: #27ae60;
}
</style>
""", unsafe_allow_html=True)

# --- Ejecutar ---
if __name__ == "__main__":
    app()
