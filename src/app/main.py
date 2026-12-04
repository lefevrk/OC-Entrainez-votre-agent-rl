"""Application Eagle-1 : l'interface graphique et le tableau de bord.

Une seule application Streamlit, deux pages : « Partie » (regarder une partie
jouée par le pilote) et « Tableau de bord » (suivre ses performances). Aucune
logique d'apprentissage par renforcement ici : les pages n'appellent que l'API.

Lancer : `make app`, soit `streamlit run src/app/main.py` (l'API doit tourner).
"""

import streamlit as st

from rl_pilot.client import ApiClient, ApiError

st.set_page_config(page_title="Eagle-1 : pilote automatique", layout="wide")

client = ApiClient()
try:
    client.health()
except ApiError as error:
    st.error(str(error))
    st.write("Démarre l'API dans un autre terminal :")
    st.code("make api", language="bash")
    st.stop()

page = st.navigation(
    [
        st.Page(
            "pages/partie.py",
            title="Partie",
            icon=":material/rocket_launch:",
            default=True,
        ),
        st.Page(
            "pages/tableau_de_bord.py",
            title="Tableau de bord",
            icon=":material/monitoring:",
        ),
    ]
)
page.run()

with st.sidebar:  # après la page : le nombre de parties est à jour
    st.divider()
    st.caption(f"API : {client.base_url}")
    try:
        health = client.health()
    except ApiError as error:  # l'API peut s'arrêter pendant l'utilisation
        st.caption(f"API injoignable : {error}")
    else:
        st.caption(f"Modèle : {health['model']}")
        st.caption(f"Parties enregistrées : {health['runs']}")
