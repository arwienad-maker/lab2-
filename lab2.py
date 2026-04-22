import streamlit as st
import pandas as pd
import numpy as np
import geopandas as gpd
from shapely.geometry import Point, LineString, Polygon
import folium
from streamlit_folium import st_folium
import json

# 1. KONFIGURASI HALAMAN
st.set_page_config(page_title="PUO Survey Lot System", layout="wide", page_icon="📍")

# LOGO PUO (Menggunakan link direct yang stabil)
LOGO_URL = "https://raw.githubusercontent.com/arwienda/lab2/main/Poli_Logo1-770x450.png" 
# Nota: Jika fail logo ada dalam GitHub anda, tukar link di atas mengikut username/repo anda.
# Sebagai ganti sementara yang pasti berfungsi, saya gunakan link alternatif:
LOGO_URL_ALT = "https://www.puo.edu.my/webportal/wp-content/uploads/2023/12/Poli_Logo1.png"

# --- DATABASE USER ---
if 'user_db' not in st.session_state:
    st.session_state['user_db'] = {
        "admin": {"pass": "puo123", "full_name": "ADMINISTRATOR"},
        "1": {"pass": "puo123", "full_name": "DHIA ARWIENA"},
        "2": {"pass": "puo123", "full_name": "QURRATU AIN"},
        "3": {"pass": "puo123", "full_name": "AIN NURLYDIA"}
    }

if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False
if 'current_user' not in st.session_state:
    st.session_state['current_user'] = ""

# --- CUSTOM CSS ---
st.markdown("""
    <style>
    .header-box {
        background-color: #ffffff; padding: 20px; border-radius: 15px;
        border-left: 10px solid #0056b3; color: #333;
        box-shadow: 0px 4px 10px rgba(0,0,0,0.1); margin-bottom: 20px;
    }
    .main-title { color: #0056b3; font-weight: bold; font-size: 28px; margin-bottom: 0; }
    .sub-title { color: #666; font-size: 16px; margin-top: 0; }
    .stButton>button { border-radius: 8px; }
    </style>
    """, unsafe_allow_html=True)

# --- FUNGSI LOGIN ---
def login_page():
    st.markdown("<br><br>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1,1.5,1])
    with col2:
        st.markdown('<div style="background: #f8f9fa; padding: 40px; border-radius: 20px; border: 1px solid #ddd; text-align: center; box-shadow: 0px 10px 25px rgba(0,0,0,0.1);">', unsafe_allow_html=True)
        st.image(LOGO_URL_ALT, width=220)
        st.markdown("<h2 style='color:#333;'>Sistem Survey Lot</h2>", unsafe_allow_html=True)
        u = st.text_input("Username", placeholder="Masukkan ID anda")
        p = st.text_input("Password", type="password", placeholder="Masukkan Kata Laluan")
        if st.button("LOG MASUK", use_container_width=True, type="primary"):
            if u in st.session_state['user_db'] and st.session_state['user_db'][u]['pass'] == p:
                st.session_state['logged_in'] = True
                st.session_state['current_user'] = u
                st.rerun()
            else:
                st.error("Username atau Password tidak sah!")
        st.markdown('</div>', unsafe_allow_html=True)

if not st.session_state['logged_in']:
    login_page()
else:
    user_id = st.session_state['current_user']
    nama_surveyor = st.session_state['user_db'][user_id]['full_name']

    # --- HEADER UTAMA ---
    head_col1, head_col2 = st.columns([1, 5])
    with head_col1:
        st.image(LOGO_URL_ALT, width=130)
    with head_col2:
        st.markdown(f"""
            <div class="header-box">
                <p class="main-title">SISTEM SURVEY LOT PUO</p>
                <p class="sub-title">Jabatan Kejuruteraan Awam | Juruukur: <b>{nama_surveyor}</b></p>
            </div>
        """, unsafe_allow_html=True)

    # --- SIDEBAR KONTROL ---
    st.sidebar.image(LOGO_URL_ALT, width=150)
    st.sidebar.markdown(f"### 👤 {nama_surveyor}")
    if st.sidebar.button("Log Keluar", use_container_width=True):
        st.session_state['logged_in'] = False
        st.rerun()
    
    st.sidebar.divider()
    st.sidebar.subheader("👁️ Kawalan Paparan")
    show_satelit = st.sidebar.toggle("Imej Satelit (Google)", value=True)
    show_stn_dot = st.sidebar.checkbox("Titik Stesen", value=True)
    show_stn_no = st.sidebar.checkbox("Nombor Stesen", value=True)
    show_brg_dist = st.sidebar.checkbox("Bearing & Jarak", value=True)
    
    st.sidebar.divider()
    uploaded_file = st.sidebar.file_uploader("Muat naik CSV Koordinat", type=["csv"])
    no_lot_input = st.sidebar.text_input("No Lot", "LOT 12345")

    # --- PEMPROSESAN DATA ---
    if uploaded_file:
        df = pd.read_csv(uploaded_file)
        if 'E' in df.columns and 'N' in df.columns:
            try:
                # 1. Tukar RSO (m) ke WGS84 (Lat/Lon)
                gdf_rso = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.E, df.N), crs="EPSG:4390")
                gdf_wgs = gdf_rso.to_crs("EPSG:4326")
                df['lat'], df['lon'] = gdf_wgs.geometry.y, gdf_wgs.geometry.x
                
                # Kira Luas & Perimeter
                coords_meter = df[['E', 'N']].values.tolist()
                poly_obj = Polygon(coords_meter)
                area_val = poly_obj.area
                perimeter_val = poly_obj.length

                # Setup Map
                m = folium.Map(location=[df['lat'].mean(), df['lon'].mean()], zoom_start=19, max_zoom=25)
                if show_satelit:
                    folium.TileLayer(
                        tiles='https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}', 
                        attr='Google', name='Google Hybrid', max_zoom=25, overlay=False
                    ).add_to(m)

                # Lukis Poligon Lot
                folium.Polygon(
                    locations=list(zip(df.lat, df.lon)),
                    color='yellow', weight=3, fill=True, fill_opacity=0.2,
                    popup=f"Lot: {no_lot_input}\nLuas: {area_val:.2f} m²"
                ).add_to(m)

                # Tambah Label Bearing/Jarak
                line_data = []
                for i in range(len(df)):
                    p1 = (df.lat.iloc[i], df.lon.iloc[i])
                    p2 = (df.lat.iloc[(i+1)%len(df)], df.lon.iloc[(i+1)%len(df)])
                    m1 = (df.E.iloc[i], df.N.iloc[i])
                    m2 = (df.E.iloc[(i+1)%len(df)], df.N.iloc[(i+1)%len(df)])
                    
                    dist = np.sqrt((m2[0]-m1[0])**2 + (m2[1]-m1[1])**2)
                    brg_rad = np.arctan2(m2[0]-m1[0], m2[1]-m1[1])
                    brg_deg = np.degrees(brg_rad) % 360
                    
                    d = int(brg_deg); m_ = int((brg_deg-d)*60); s = round(((brg_deg-d)*60-m_)*60)
                    brg_text = f"{d}°{m_:02d}'{s:02d}\""

                    if show_brg_dist:
                        folium.Marker(
                            location=[(p1[0]+p2[0])/2, (p1[1]+p2[1])/2],
                            icon=folium.DivIcon(html=f'<div style="font-size:9pt; color:white; font-weight:bold; text-shadow:1px 1px black;">{brg_text}<br>{dist:.2f}m</div>')
                        ).add_to(m)

                # Tambah Marker Stesen
                for i, row in df.iterrows():
                    if show_stn_dot:
                        folium.CircleMarker([row['lat'], row['lon']], radius=5, color='red', fill=True).add_to(m)
                    if show_stn_no:
                        folium.Marker(
                            [row['lat'], row['lon']], 
                            icon=folium.DivIcon(html=f'<b style="color:yellow; text-shadow:1px 1px black;">{int(row["STN"])}</b>')
                        ).add_to(m)

                # PAPARAN DASHBOARD
                col_map, col_info = st.columns([3, 1])
                with col_map:
                    st_folium(m, width="100%", height=550)
                with col_info:
                    st.metric("Luas", f"{area_val:.3f} m²")
                    st.metric("Perimeter", f"{perimeter_val:.2f} m")
                    st.divider()
                    st.write("**Senarai Koordinat:**")
                    st.dataframe(df[['STN','E','N']], hide_index=True)

            except Exception as e:
                st.error(f"Ralat data: {e}")
    else:
        st.info("Sila muat naik fail CSV untuk memulakan.")