import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Elpris idag", page_icon="⚡")

st.title("⚡ Elpris under dygnet")
st.caption("Påhittad exempeldata, öre/kWh per timme")

# Påhittad elprisdata: lågt på natten, toppar på morgonen och kvällen
rng = np.random.default_rng(seed=42)
timmar = np.arange(24)
baspris = (
    40
    + 60 * np.exp(-((timmar - 8) ** 2) / 6)   # morgontopp
    + 80 * np.exp(-((timmar - 18) ** 2) / 8)  # kvällstopp
)
pris = np.round(baspris + rng.normal(0, 5, size=24), 1)

df = pd.DataFrame({"Timme": [f"{h:02d}:00" for h in timmar], "Pris (öre/kWh)": pris})

col1, col2, col3 = st.columns(3)
col1.metric("Lägsta", f"{pris.min():.1f} öre", df.loc[pris.argmin(), "Timme"], delta_color="off")
col2.metric("Högsta", f"{pris.max():.1f} öre", df.loc[pris.argmax(), "Timme"], delta_color="off")
col3.metric("Medel", f"{pris.mean():.1f} öre")

st.bar_chart(df, x="Timme", y="Pris (öre/kWh)")

with st.expander("Visa data"):
    st.dataframe(df, hide_index=True)
