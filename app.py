import streamlit as st
import sqlite3
import pandas as pd
from PIL import Image
import os
from datetime import datetime
from blog import mostra_sezione_blog

# --- CONFIGURAZIONE PAGINA E TEMA ---
st.set_page_config(page_title="MeepleManager", page_icon="🎲", layout="wide")

# Inizializzazione cartella copertine e database
if not os.path.exists("copertine"):
    os.makedirs("copertine")

conn = sqlite3.connect('collezione_giochi.db', check_same_thread=False)
c = conn.cursor()

# Creazione tabelle se non esistono
c.execute('''CREATE TABLE IF NOT EXISTS giochi
             (id INTEGER PRIMARY KEY AUTOINCREMENT,
              titolo TEXT,
              giocatori_min INTEGER,
              giocatori_max INTEGER,
              durata INTEGER,
              difficolta REAL,
              categoria TEXT,
              proprietario TEXT,
              copertina TEXT,
              note TEXT)''')

c.execute('''CREATE TABLE IF NOT EXISTS partite
             (id INTEGER PRIMARY KEY AUTOINCREMENT,
              gioco_id INTEGER,
              data TEXT,
              vincitore TEXT,
              punteggi TEXT,
              note TEXT)''')
conn.commit()

# --- TITOLO PRINCIPALE ---
st.title("🎲 MeepleManager")
st.markdown("*La ludoteca digitale di Federica & Nicolò*")

# --- NAVIGAZIONE A SCHEDE ---
tab_ludoteca, tab_blog = st.tabs(["📚 La nostra Ludoteca", "✍️ Blog & Recensioni"])

# ==========================================
# SCHEDA 1: LA LUDOTECA (CODICE ORIGINALE)
# ==========================================
with tab_ludoteca:
    st.sidebar.header("➕ Aggiungi Gioco")
    with st.sidebar.form("form_gioco", clear_on_submit=True):
        titolo = st.text_input("Titolo del Gioco *")
        col1, col2 = st.columns(2)
        g_min = col1.number_input("Min Giocatori", 1, 20, 2)
        g_max = col2.number_input("Max Giocatori", 1, 20, 4)
        durata = st.number_input("Durata media (minuti)", 5, 600, 60, step=5)
        difficolta = st.slider("Complessità (1-5)", 1.0, 5.0, 2.5, 0.5)
        categoria = st.selectbox("Categoria", ["Strategia", "Party Game", "Cooperativo", "Carte", "Astratto", "Family", "Ameritrash", "Eurogame", "Altro"])
        proprietario = st.selectbox("Proprietario", ["Federica", "Nicolò", "Condiviso"])
        copertina_file = st.file_uploader("Copertina (opzionale)", type=["jpg", "png", "jpeg"])
        note_gioco = st.text_area("Note / Espansioni")

        if st.form_submit_button("Salva Gioco"):
            if titolo:
                percorso_img = ""
                if copertina_file is not None:
                    percorso_img = os.path.join("copertine", f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{copertina_file.name}")
                    with open(percorso_img, "wb") as f:
                        f.write(copertina_file.getbuffer())
                c.execute("INSERT INTO giochi (titolo, giocatori_min, giocatori_max, durata, difficolta, categoria, proprietario, copertina, note) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                          (titolo, g_min, g_max, durata, difficolta, categoria, proprietario, percorso_img, note_gioco))
                conn.commit()
                st.sidebar.success(f"'{titolo}' aggiunto alla collezione!")
                st.rerun()
            else:
                st.sidebar.error("Inserisci almeno il titolo!")

    # Filtri di ricerca
    st.subheader("🔍 Cerca nella Collezione")
    f1, f2, f3, f4 = st.columns(4)
    filtro_nome = f1.text_input("Cerca per nome")
    filtro_giocatori = f2.number_input("Numero di giocatori", 0, 20, 0, help="0 = tutti")
    filtro_cat = f3.selectbox("Filtra Categoria", ["Tutte", "Strategia", "Party Game", "Cooperativo", "Carte", "Astratto", "Family", "Ameritrash", "Eurogame", "Altro"])
    filtro_prop = f4.selectbox("Filtra Proprietario", ["Tutti", "Federica", "Nicolò", "Condiviso"])

    query = "SELECT * FROM giochi WHERE 1=1"
    params = []
    if filtro_nome:
        query += " AND titolo LIKE ?"
        params.append(f"%{filtro_nome}%")
    if filtro_giocatori > 0:
        query += " AND giocatori_min <= ? AND giocatori_max >= ?"
        params.extend([filtro_giocatori, filtro_giocatori])
    if filtro_cat != "Tutte":
        query += " AND categoria = ?"
        params.append(filtro_cat)
    if filtro_prop != "Tutti":
        query += " AND proprietario = ?"
        params.append(filtro_prop)

    df_giochi = pd.read_sql_query(query, conn, params=params)

    st.write(f"**Giochi trovati:** {len(df_giochi)}")

    if not df_giochi.empty:
        cols = st.columns(3)
        for idx, row in df_giochi.iterrows():
            with cols[idx % 3]:
                with st.container(border=True):
                    if row['copertina'] and os.path.exists(row['copertina']):
                        st.image(row['copertina'], use_container_width=True)
                    st.markdown(f"### {row['titolo']}")
                    st.caption(f"🏷️ {row['categoria']} | 👤 {row['proprietario']}")
                    st.write(f"👥 **{row['giocatori_min']}-{row['giocatori_max']}** gioc. | ⏱️ **{row['durata']}** min | 🧠 **{row['difficolta']}/5**")
                    if row['note']:
                        st.info(row['note'])
                    if st.button("🗑️ Elimina", key=f"del_gioco_{row['id']}"):
                        c.execute("DELETE FROM giochi WHERE id=?", (row['id'],))
                        conn.commit()
                        st.rerun()
    else:
        st.info("Nessun gioco trovato con questi filtri. Aggiungine uno dalla barra laterale!")

# ==========================================
# SCHEDA 2: IL BLOG DELLE RECENSIONI
# ==========================================
with tab_blog:
    mostra_sezione_blog()
