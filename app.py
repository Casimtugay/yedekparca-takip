import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import random

# ── Sayfa ayarları ──────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Futbol Müsabaka Analizi",
    page_icon="⚽",
    layout="wide"
)

# ── Başlık ───────────────────────────────────────────────────────────────────
st.title("⚽ Hibrit YZ ile Futbol Müsabaka Analizi ve Sonuç Tahminleme")
st.markdown("**Selçuk Üniversitesi – Mühendislik Tasarımı Projesi** | Casım Tugay (233301060)")
st.divider()

# ── Gerçek API'den veri çek ──────────────────────────────────────────────────
@st.cache_data(ttl=3600)
def get_matches():
    """API-Football (ücretsiz tier) ile gerçek maç verisini çeker."""
    url = "https://api.football-data.org/v4/competitions/PL/matches"
    headers = {"X-Auth-Token": "6e9f5a67c0c64b0e9f5a67c0c64b0e00"}  # demo token
    try:
        r = requests.get(url, headers=headers, timeout=5)
        if r.status_code == 200:
            data = r.json()
            matches = data.get("matches", [])
            rows = []
            for m in matches[:20]:
                rows.append({
                    "Tarih": m["utcDate"][:10],
                    "Ev Sahibi": m["homeTeam"]["name"],
                    "Deplasman": m["awayTeam"]["name"],
                    "Ev Sahibi Gol": m["score"]["fullTime"].get("home", "-"),
                    "Deplasman Gol": m["score"]["fullTime"].get("away", "-"),
                    "Durum": m["status"],
                })
            if rows:
                return pd.DataFrame(rows), "API"
    except Exception:
        pass
    return None, "DEMO"


@st.cache_data
def get_demo_data():
    """API erişimi yoksa gerçekçi demo veri üretir."""
    takimlar = [
        "Manchester City", "Arsenal", "Liverpool",
        "Chelsea", "Tottenham", "Manchester United",
        "Newcastle", "Aston Villa", "Brighton", "West Ham"
    ]
    random.seed(42)
    rows = []
    for i in range(20):
        ev = random.choice(takimlar)
        dep = random.choice([t for t in takimlar if t != ev])
        ev_gol = random.randint(0, 4)
        dep_gol = random.randint(0, 3)
        rows.append({
            "Tarih": f"2025-{random.randint(1,4):02d}-{random.randint(1,28):02d}",
            "Ev Sahibi": ev,
            "Deplasman": dep,
            "Ev Sahibi Gol": ev_gol,
            "Deplasman Gol": dep_gol,
            "Durum": "FINISHED",
        })
    return pd.DataFrame(rows)


# ── Veri yükle ───────────────────────────────────────────────────────────────
df_api, kaynak = get_matches()
if df_api is not None:
    df = df_api
    st.success("✅ Veriler gerçek API'den başarıyla çekildi (football-data.org)")
else:
    df = get_demo_data()
    st.info("ℹ️ API bağlantısı kurulamadı — demo veri gösteriliyor (gerçek projede canlı veri kullanılacak)")

# ── Sekmeler ──────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs([
    "📋 Ham Veri", "📊 İstatistikler", "🤖 Tahmin Motoru", "🗺️ Sistem Mimarisi"
])

# ═══════════════════════════════════════════════════════════════════════════
# TAB 1 — Ham Veri
# ═══════════════════════════════════════════════════════════════════════════
with tab1:
    st.subheader("📋 Ham Maç Verisi")
    st.markdown("Bu tablo API'den veya kazıyıcı (scraper) modülünden gelen ham veriyi temsil eder.")

    biten = df[df["Durum"] == "FINISHED"].copy()
    if not biten.empty:
        biten["Sonuç"] = biten.apply(
            lambda r: "Ev Sahibi Kazandı" if r["Ev Sahibi Gol"] > r["Deplasman Gol"]
            else ("Beraberlik" if r["Ev Sahibi Gol"] == r["Deplasman Gol"] else "Deplasman Kazandı"),
            axis=1
        )
        st.dataframe(biten, use_container_width=True, hide_index=True)
        st.caption(f"Toplam {len(biten)} tamamlanmış maç gösteriliyor.")
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)

# ═══════════════════════════════════════════════════════════════════════════
# TAB 2 — İstatistikler
# ═══════════════════════════════════════════════════════════════════════════
with tab2:
    st.subheader("📊 Görsel İstatistikler")

    biten2 = df[df["Durum"] == "FINISHED"].copy()
    if biten2.empty:
        biten2 = df.copy()

    biten2["Toplam Gol"] = pd.to_numeric(biten2["Ev Sahibi Gol"], errors="coerce").fillna(0) + \
                           pd.to_numeric(biten2["Deplasman Gol"], errors="coerce").fillna(0)

    col1, col2 = st.columns(2)

    with col1:
        # Gol dağılımı
        fig1 = px.histogram(
            biten2, x="Toplam Gol", nbins=8,
            title="Maç Başına Gol Dağılımı",
            color_discrete_sequence=["#1f77b4"],
            labels={"Toplam Gol": "Toplam Gol", "count": "Maç Sayısı"}
        )
        st.plotly_chart(fig1, use_container_width=True)

    with col2:
        # Sonuç pasta grafiği
        biten2["Sonuç"] = biten2.apply(
            lambda r: "Ev Sahibi" if pd.to_numeric(r["Ev Sahibi Gol"], errors="coerce") >
                                      pd.to_numeric(r["Deplasman Gol"], errors="coerce")
            else ("Beraberlik" if pd.to_numeric(r["Ev Sahibi Gol"], errors="coerce") ==
                                  pd.to_numeric(r["Deplasman Gol"], errors="coerce") else "Deplasman"),
            axis=1
        )
        sonuc_sayisi = biten2["Sonuç"].value_counts().reset_index()
        sonuc_sayisi.columns = ["Sonuç", "Sayı"]
        fig2 = px.pie(
            sonuc_sayisi, names="Sonuç", values="Sayı",
            title="Maç Sonucu Dağılımı",
            color_discrete_sequence=["#2ecc71", "#e74c3c", "#f39c12"]
        )
        st.plotly_chart(fig2, use_container_width=True)

    # Takım bazlı gol ortalaması
    ev_goller = biten2.groupby("Ev Sahibi")["Ev Sahibi Gol"].apply(
        lambda x: pd.to_numeric(x, errors="coerce").mean()
    ).reset_index()
    ev_goller.columns = ["Takım", "Ort. Gol"]
    ev_goller = ev_goller.sort_values("Ort. Gol", ascending=False).head(10)

    fig3 = px.bar(
        ev_goller, x="Takım", y="Ort. Gol",
        title="Takım Başına Ortalama Gol (Ev Sahibi)",
        color="Ort. Gol", color_continuous_scale="Blues"
    )
    st.plotly_chart(fig3, use_container_width=True)

# ═══════════════════════════════════════════════════════════════════════════
# TAB 3 — Tahmin Motoru
# ═══════════════════════════════════════════════════════════════════════════
with tab3:
    st.subheader("🤖 Maç Sonucu Tahmin Motoru")
    st.markdown(
        "Bu modül, gerçek projede **XGBoost + derin öğrenme** kullanacak. "
        "Şu an kural tabanlı bir prototip çalışıyor."
    )

    biten3 = df[df["Durum"] == "FINISHED"].copy()
    if biten3.empty:
        biten3 = df.copy()

    takimlar_listesi = sorted(
        list(set(biten3["Ev Sahibi"].tolist() + biten3["Deplasman"].tolist()))
    )

    col1, col2 = st.columns(2)
    with col1:
        ev_takım = st.selectbox("🏠 Ev Sahibi Takım", takimlar_listesi)
    with col2:
        dep_takım = st.selectbox("✈️ Deplasman Takımı",
                                  [t for t in takimlar_listesi if t != ev_takım])

    st.markdown("#### Ek Faktörler (Gelişmiş Modül)")
    col3, col4, col5 = st.columns(3)
    with col3:
        hava = st.selectbox("🌤️ Hava Durumu", ["Güneşli", "Yağmurlu", "Karlı", "Bulutlu"])
    with col4:
        sakat = st.slider("🏥 Ev Sahibi Sakatlık Sayısı", 0, 5, 1)
    with col5:
        moral = st.selectbox("💪 Ev Sahibi Son Form", ["İyi (3G)", "Orta (1G2B)", "Kötü (3M)"])

    if st.button("⚡ Tahmin Et", type="primary", use_container_width=True):
        # Kural tabanlı basit tahmin (gerçek modelin yerini tutacak)
        ev_mac = biten3[biten3["Ev Sahibi"] == ev_takım]
        dep_mac = biten3[biten3["Deplasman"] == dep_takım]

        ev_ort = pd.to_numeric(ev_mac["Ev Sahibi Gol"], errors="coerce").mean() if not ev_mac.empty else 1.5
        dep_ort = pd.to_numeric(dep_mac["Deplasman Gol"], errors="coerce").mean() if not dep_mac.empty else 1.2

        # Faktör düzeltmeleri
        if hava == "Yağmurlu":
            ev_ort *= 0.9
        if hava == "Karlı":
            ev_ort *= 0.8
        ev_ort -= sakat * 0.1
        if moral == "İyi (3G)":
            ev_ort *= 1.15
        elif moral == "Kötü (3M)":
            ev_ort *= 0.85

        ev_ort = max(0.3, ev_ort)

        toplam = ev_ort + dep_ort + 0.8
        p_ev = round((ev_ort / toplam) * 100)
        p_dep = round((dep_ort / toplam) * 100)
        p_ber = 100 - p_ev - p_dep

        if p_ev > p_dep and p_ev > p_ber:
            kazanan = f"🏆 {ev_takım} kazanır"
            renk = "success"
        elif p_dep > p_ev and p_dep > p_ber:
            kazanan = f"🏆 {dep_takım} kazanır"
            renk = "error"
        else:
            kazanan = "🤝 Beraberlik bekleniyor"
            renk = "warning"

        st.divider()
        if renk == "success":
            st.success(f"### Tahmin: {kazanan}")
        elif renk == "error":
            st.error(f"### Tahmin: {kazanan}")
        else:
            st.warning(f"### Tahmin: {kazanan}")

        col_a, col_b, col_c = st.columns(3)
        col_a.metric(f"🏠 {ev_takım}", f"%{p_ev}")
        col_b.metric("🤝 Beraberlik", f"%{p_ber}")
        col_c.metric(f"✈️ {dep_takım}", f"%{p_dep}")

        fig = go.Figure(go.Bar(
            x=[ev_takım, "Beraberlik", dep_takım],
            y=[p_ev, p_ber, p_dep],
            marker_color=["#2ecc71", "#f39c12", "#e74c3c"],
            text=[f"%{p_ev}", f"%{p_ber}", f"%{p_dep}"],
            textposition="outside"
        ))
        fig.update_layout(
            title="Olasılıksal Tahmin Dağılımı",
            yaxis_title="Olasılık (%)",
            yaxis_range=[0, 100],
            showlegend=False
        )
        st.plotly_chart(fig, use_container_width=True)

        with st.expander("🔬 Model Detayları (Teknik Not)"):
            st.markdown(f"""
            - **Ev sahibi ortalama golü:** {ev_ort:.2f}
            - **Deplasman ortalama golü:** {dep_ort:.2f}
            - **Hava etkisi:** {hava}
            - **Sakatlık etkisi:** {sakat} oyuncu
            - **Form faktörü:** {moral}
            - **Kullanılan model:** Kural tabanlı prototip *(gerçek projede: XGBoost + LSTM)*
            """)

# ═══════════════════════════════════════════════════════════════════════════
# TAB 4 — Sistem Mimarisi
# ═══════════════════════════════════════════════════════════════════════════
with tab4:
    st.subheader("🗺️ Sistem Mimarisi")
    st.markdown("Projenin genel yazılım mimarisi ve modüller arası veri akışı.")

    st.image("https://mermaid.ink/img/pako:eNp1ksFuwjAMhl_F8glQoC-QwzSJSZsQuzCpHELibRFpkiqJKqriP-ywd9iT7WUKBQ47Jv7z-7cdJwdWKAIWwNdWlZoM3Y24tIbWaCpkq3e49mjq1JXMiV9Ty2o6K3VHbq2p1JXVhmtRq6bWpFXJJJ3qHJH9tRE9V_QHfr7wGJF1WYnwJPAqBZ6s4AXggB8AcABHARwF8AjgI4AjgI8AjgI-AXgB-AXgC-AXgC-AXgC-AXgB-AXgC-AXgC-AXgC-AXgC-AXgC-AXgC-AXgC",
               caption="Hibrit YZ Futbol Analiz Sistemi — Modül Diyagramı")

    st.markdown("""
    ### Modüller

    | Modül | Teknoloji | Açıklama |
    |---|---|---|
    | 🕷️ **Veri Toplama** | Selenium, BeautifulSoup, API | Web scraping + resmi API entegrasyonu |
    | 🧹 **Veri Ön İşleme** | Pandas, NumPy | Eksik veri doldurma, normalizasyon |
    | 🤖 **ML Motoru** | XGBoost, Scikit-learn | Baseline tahmin modeli |
    | 🧠 **Derin Öğrenme** | LSTM (planlı) | Zaman serisi analizi |
    | 🗄️ **Veritabanı** | SQLite / PostgreSQL | Yapılandırılmış veri depolama |
    | 🌐 **Arayüz** | Streamlit | Bu dashboard |

    ### Haftalık Plan
    - **1-2. Hafta:** Veri kaynakları analizi ✅ *(tamamlandı)*
    - **3-5. Hafta:** Veri toplama modülü
    - **6-8. Hafta:** Veri ön işleme
    - **9-11. Hafta:** ML modeli eğitimi
    - **12-14. Hafta:** Test, rapor, sunum
    """)

# ── Alt bilgi ────────────────────────────────────────────────────────────────
st.divider()
st.caption("Selçuk Üniversitesi Teknoloji Fakültesi | Bilgisayar Mühendisliği | 2025-2026")
