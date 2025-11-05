import streamlit as st
import json
import pandas as pd
import requests
from pathlib import Path
import plotly.express as px
from streamlit_autorefresh import st_autorefresh
import re

st.set_page_config(page_title="Brand Conversion Dashboard", page_icon="📊", layout="wide")

# ==== вспомогательные функции ====
def extract_drive_id(url: str) -> str:
    patterns = [r"/d/([a-zA-Z0-9_-]+)", r"id=([a-zA-Z0-9_-]+)", r"/folders/([a-zA-Z0-9_-]+)"]
    for pat in patterns:
        m = re.search(pat, url)
        if m:
            return m.group(1)
    return url


@st.cache_data
def preprocess_df(df: pd.DataFrame) -> pd.DataFrame:
    from datetime import datetime

    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    df = df.loc[:, ~df.columns.str.contains("^unnamed", case=False)]

    # очищаем %, запятые, пробелы
    for col in df.columns:
        if df[col].dtype == "object":
            s = df[col].astype(str).str.replace(",", "").str.replace("%", "").str.strip()
            df[col] = pd.to_numeric(s, errors="ignore")

    # создаём колонку даты
    date_col = None
    for c in df.columns:
        if any(k in c for k in ["date", "time", "update", "period", "timestamp"]):
            date_col = c
            break

    def parse_flexible_date(x: str):
        if not isinstance(x, str) or not x.strip():
            return None
        x = re.sub(r"(?i)updated[:\s]*", "", x)
        try:
            return pd.to_datetime(x, errors="coerce")
        except Exception:
            return None

    if date_col:
        parsed = df[date_col].apply(parse_flexible_date)
        df["date"] = parsed.fillna(pd.Timestamp.today().normalize())
    else:
        df["date"] = pd.Timestamp.today().normalize()
    return df.fillna(0)


@st.cache_data
def load_latest_csv(path: str) -> pd.DataFrame:
    p = Path(path)
    if not p.exists():
        st.error("❌ Указанная папка не существует или недоступна.")
        return pd.DataFrame()
    files = list(p.glob("*.csv"))
    if not files:
        st.warning("⚠️ В папке нет CSV-файлов.")
        return pd.DataFrame()
    latest = max(files, key=lambda f: f.stat().st_mtime)
    st.info(f"📄 Загружается: {latest.name}")
    return preprocess_df(pd.read_csv(latest))


@st.cache_data
def download_from_drive(file_id: str, api_key: str) -> pd.DataFrame:
    """Загружает CSV из Google Drive."""
    import io

    url = f"https://www.googleapis.com/drive/v3/files/{file_id}?alt=media&key={api_key}"
    r = requests.get(url)
    if r.status_code != 200:
        st.error(f"❌ Ошибка загрузки с Google Drive: {r.status_code}")
        return pd.DataFrame()

    return preprocess_df(pd.read_csv(io.StringIO(r.text)))



# ==== основной блок ====
st.title("📊 Brand Conversion Dashboard")

source = st.radio("Источник данных", ["local", "google_drive"], index=0, horizontal=True)

if source == "local":
    path = st.text_input("📁 Путь к CSV-файлу или папке")
    if path:
        df = load_latest_csv(path)
    else:
        df = pd.DataFrame()
else:
    drive_link = st.text_input("🔗 Ссылка на Google Drive")
    api_key = st.text_input("🔑 Google API Key", type="password")
    if drive_link and api_key:
        file_id = extract_drive_id(drive_link)
        df = download_from_drive(file_id, api_key)
    else:
        df = pd.DataFrame()

if df.empty:
    st.warning("⚠️ Нет данных для отображения.")
    st.stop()

st.success(f"✅ Загружено {len(df)} строк и {len(df.columns)} столбцов.")
st.caption(f"📅 Последнее обновление: {pd.Timestamp.now():%Y-%m-%d %H:%M:%S}")
st.markdown("---")

# фильтры
num_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
cat_cols = [c for c in df.columns if c not in num_cols and c != "date"]

filters = {}
if cat_cols:
    st.subheader("🎛️ Фильтры")
    cols = st.columns(min(3, len(cat_cols)))
    for i, c in enumerate(cat_cols):
        vals = df[c].dropna().unique().tolist()
        filters[c] = cols[i % len(cols)].selectbox(c.capitalize(), ["Все"] + sorted(map(str, vals)))

df_f = df.copy()
for c, val in filters.items():
    if val != "Все":
        df_f = df_f[df_f[c].astype(str) == val]

# визуализация
if not num_cols:
    st.warning("⚠️ Не найдено числовых колонок для визуализации.")
else:
    st.subheader("📈 Графики")
    x_col = "date" if "date" in df_f.columns else None
    if x_col:
        fig = px.line(df_f, x=x_col, y=num_cols, title="Динамика метрик")
    else:
        fig = px.bar(df_f, y=num_cols, title="Срез метрик")
    st.plotly_chart(fig, use_container_width=True)

st.markdown("---")
st.dataframe(df_f.tail(10), use_container_width=True)
