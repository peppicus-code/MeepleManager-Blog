import streamlit as st
from supabase import create_client, Client
from datetime import datetime
import uuid

# Connessione a Supabase usando i dati salvati in secrets.toml
@st.cache_resource
def init_supabase() -> Client:
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)

# Funzione per caricare una foto sul cloud di Supabase e ottenere il link
def carica_foto_su_supabase(supabase: Client, uploaded_file):
    if uploaded_file is None:
        return None
    try:
        estensione = uploaded_file.name.split(".")[-1]
        nome_file = f"{uuid.uuid4()}.{estensione}"
        file_bytes = uploaded_file.getvalue()
        
        supabase.storage.from_("blog-foto").upload(
            path=nome_file,
            file=file_bytes,
            file_options={"content-type": uploaded_file.type}
        )
        return supabase.storage.from_("blog-foto").get_public_url(nome_file)
    except Exception as e:
        st.error(f"Errore durante il caricamento della foto: {e}")
        return None

def mostra_sezione_blog():
    st.markdown("## 🎲 Il Blog delle Recensioni")
    st.caption("Le nostre partite, i pareri a caldo e i voti della ludoteca!")

    try:
        supabase = init_supabase()
    except Exception as e:
        st.error(f"Errore di connessione a Supabase. Controlla secrets.toml: {e}")
        return

    # Gestione dello stato di login per scrivere/eliminare recensioni
    if "blog_autenticato" not in st.session_state:
        st.session_state.blog_autenticato = False

    # Area riservata per scrivere una nuova recensione (protetta da password)
    with st.expander("✍️ Scrivi una nuova recensione (Area Riservata)", expanded=st.session_state.blog_autenticato):
        if not st.session_state.blog_autenticato:
            pwd_inserita = st.text_input("Inserisci la password per pubblicare:", type="password", key="pwd_blog_input")
            if st.button("Sblocca Area Autori"):
                if pwd_inserita == st.secrets.get("BLOG_PASSWORD", ""):
                    st.session_state.blog_autenticato = True
                    st.rerun()
                else:
                    st.error("Password errata!")
        else:
            col_top1, col_top2 = st.columns([4, 1])
            with col_top1:
                st.success("Accesso effettuato! Ora puoi pubblicare una recensione.")
            with col_top2:
                if st.button("Esci 🔒"):
                    st.session_state.blog_autenticato = False
                    st.rerun()

            with st.form("form_nuova_recensione", clear_on_submit=True):
                c1, c2 = st.columns([2, 1])
                with c1:
                    titolo_gioco = st.text_input("Nome del Gioco *")
                with c2:
                    autore = st.selectbox("Chi sta scrivendo? *", ["Federica", "Nicolò", "Entrambi"])

                sottotitolo = st.text_input("Titolo breve / Sottotitolo (es. 'Una serata epica!')")
                testo_recensione = st.text_area("La vostra recensione *", height=150)

                st.markdown("**🎯 Doppio Voto (da 1 a 10)**")
                v1, v2 = st.columns(2)
                with v1:
                    voto_federica = st.slider("Voto Federica 🎲", 1.0, 10.0, 8.0, 0.5)
                with v2:
                    voto_nicolo = st.slider("Voto Nicolò 🛡️", 1.0, 10.0, 8.0, 0.5)

                p1, p2 = st.columns(2)
                with p1:
                    pro = st.text_area("👍 Cosa ci è piaciuto (Pro)", height=80)
                with p2:
                    contro = st.text_area("👎 Cosa ci è piaciuto meno (Contro)", height=80)

                foto = st.file_uploader("📸 Carica una foto della partita o della scatola", type=["jpg", "jpeg", "png", "webp"])

                inviato = st.form_submit_button("🚀 Pubblica Recensione")

                if inviato:
                    if not titolo_gioco.strip() or not testo_recensione.strip():
                        st.warning("Inserisci almeno il Nome del Gioco e il testo della recensione!")
                    else:
                        with st.spinner("Pubblicazione in corso..."):
                            foto_url = carica_foto_su_supabase(supabase, foto)
                            nuovo_post = {
                                "titolo_gioco": titolo_gioco.strip(),
                                "sottotitolo": sottotitolo.strip(),
                                "autore": autore,
                                "testo_recensione": testo_recensione.strip(),
                                "voto_federica": float(voto_federica),
                                "voto_nicolo": float(voto_nicolo),
                                "pro": pro.strip(),
                                "contro": contro.strip(),
                                "foto_url": foto_url
                            }
                            supabase.table("recensioni_blog").insert(nuovo_post).execute()
                            st.success("Recensione pubblicata con successo!")
                            st.rerun()

    st.divider()

    # Lettura e visualizzazione di tutte le recensioni dal database Supabase
    try:
        risposta = supabase.table("recensioni_blog").select("*").order("created_at", desc=True).execute()
        recensioni = risposta.data
    except Exception as e:
        st.error(f"Impossibile caricare le recensioni: {e}")
        return

    if not recensioni:
        st.info("Nessuna recensione ancora pubblicata. Apri l'Area Riservata qui sopra per scrivere la prima!")
        return

    for post in recensioni:
        with st.container(border=True):
            data_str = ""
            if post.get("created_at"):
                try:
                    dt = datetime.fromisoformat(post["created_at"].replace("Z", "+00:00"))
                    data_str = dt.strftime("%d/%m/%Y")
                except Exception:
                    data_str = post["created_at"][:10]

            st.subheader(f"🎲 {post['titolo_gioco']}")
            if post.get("sottotitolo"):
                st.markdown(f"*{post['sottotitolo']}*")
            st.caption(f"✍️ Scritto da **{post['autore']}** • 📅 {data_str}")

            if post.get("foto_url"):
                col_img, col_txt = st.columns([1, 2])
                with col_img:
                    st.image(post["foto_url"], use_container_width=True)
                with col_txt:
                    st.write(post["testo_recensione"])
            else:
                st.write(post["testo_recensione"])

            vf = float(post.get("voto_federica", 0))
            vn = float(post.get("voto_nicolo", 0))
            media = round((vf + vn) / 2, 1)

            m1, m2, m3 = st.columns(3)
            m1.metric("🎲 Voto Federica", f"{vf}/10")
            m2.metric("🛡️ Voto Nicolò", f"{vn}/10")
            m3.metric("⭐ Media Coppia", f"{media}/10")

            if post.get("pro") or post.get("contro"):
                pc1, pc2 = st.columns(2)
                if post.get("pro"):
                    with pc1:
                        st.success(f"**👍 Pro:**\n\n{post['pro']}")
                if post.get("contro"):
                    with pc2:
                        st.error(f"**👎 Contro:**\n\n{post['contro']}")

            if st.session_state.blog_autenticato:
                if st.button("🗑️ Elimina recensione", key=f"del_{post['id']}"):
                    supabase.table("recensioni_blog").delete().eq("id", post["id"]).execute()
                    st.rerun()
