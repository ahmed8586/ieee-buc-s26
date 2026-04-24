import streamlit as st
import pandas as pd
import requests
from io import StringIO

# ── CONFIG ──────────────────────────────────────────────────────────────────
COMM_URL  = "https://docs.google.com/spreadsheets/d/e/2PACX-1vT1BM7P4aaCfKoLdzRbglqPlAAH5PCCvV36_V7rbmsHmrXqSwpLSDduQVjwkCl_CHKyrdSSfavFFOtP/pub?gid=1051252089&single=true&output=csv"
TRACK_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vT1BM7P4aaCfKoLdzRbglqPlAAH5PCCvV36_V7rbmsHmrXqSwpLSDduQVjwkCl_CHKyrdSSfavFFOtP/pub?gid=1282875989&single=true&output=csv"

st.set_page_config(page_title="IEEE BUC S26", page_icon="⚡", layout="wide", initial_sidebar_state="expanded")

# ── CSS ──────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@600;700;900&family=Exo+2:wght@300;400;600;700&display=swap');
html,body,[class*="css"]{ font-family:'Exo 2',sans-serif; }
.main{ background:#060d1a; }
.block-container{ padding:1.5rem 2rem; }
h1,h2,h3{ font-family:'Orbitron',sans-serif !important; color:#00d4ff !important; }

.kpi{ background:linear-gradient(135deg,#0b1a2e,#0f2540); border:1px solid #00d4ff30;
      border-radius:14px; padding:1.2rem 1.5rem; text-align:center;
      box-shadow:0 4px 24px #00d4ff12; position:relative; overflow:hidden; }
.kpi::before{ content:''; position:absolute; top:0; left:0; right:0; height:2px;
              background:linear-gradient(90deg,transparent,#00d4ff,transparent); }
.kpi .lb{ font-size:.7rem; color:#557799; text-transform:uppercase; letter-spacing:1.5px; }
.kpi .vl{ font-size:2rem; font-weight:700; font-family:'Orbitron',sans-serif; line-height:1.1; }
.kpi .sb{ font-size:.72rem; color:#4499bb; margin-top:.2rem; }

.vc{ background:linear-gradient(135deg,#0b1a2e,#0f2540); border:1px solid #00d4ff18;
     border-left:3px solid #00d4ff; border-radius:10px; padding:.85rem 1.1rem; margin:.35rem 0; }
.bw{ background:#0a1828; border-radius:999px; height:8px; overflow:hidden; margin:4px 0; }
.bf{ height:100%; border-radius:999px; }
.bg{ display:inline-block; background:#00d4ff12; color:#00d4ff; border:1px solid #00d4ff35;
     border-radius:20px; padding:1px 8px; font-size:.7rem; font-weight:600; margin:1px; }
.bg-g{ background:#00ffaa12; color:#00ffaa; border-color:#00ffaa35; }
.bg-y{ background:#ffd70012; color:#ffd700; border-color:#ffd70035; }
.bg-o{ background:#ff880012; color:#ff8800; border-color:#ff880035; }

.stTabs [data-baseweb="tab-list"]{ gap:8px; background:transparent; }
.stTabs [data-baseweb="tab"]{ background:#0b1a2e; border:1px solid #00d4ff22;
    border-radius:8px; color:#557799; padding:5px 16px; }
.stTabs [aria-selected="true"]{ background:#00d4ff15 !important; color:#00d4ff !important;
    border-color:#00d4ff !important; }
[data-testid="stSidebar"]{ background:linear-gradient(180deg,#060d1a,#0a1525);
    border-right:1px solid #00d4ff12; }
div[data-testid="stMetric"]{ background:#0b1a2e; border-radius:10px; padding:.6rem 1rem;
    border:1px solid #00d4ff20; }
</style>
""", unsafe_allow_html=True)

# ── DATA ─────────────────────────────────────────────────────────────────────
@st.cache_data(ttl=60)
def load_data():
    def fetch(url):
        r = requests.get(url, timeout=15)
        r.raise_for_status()
        df = pd.read_csv(StringIO(r.text))
        df.columns = df.columns.str.strip()
        return df

    comm  = fetch(COMM_URL)
    track = fetch(TRACK_URL)

    # ── Normalize BUC_ID as string key ──
    comm['BUC_ID']  = comm.iloc[:, 0].astype(str).str.strip()
    track['BUC_ID'] = track.iloc[:, 0].astype(str).str.strip()

    # ── Committee score columns (expected: Attendance, Task, Creativity, Communication, Bonus) ──
    score_cols_comm = comm.columns[3:8].tolist()   # iloc-based: safe against rename
    for c in score_cols_comm:
        comm[c] = pd.to_numeric(comm[c], errors='coerce').fillna(0)
    comm['Committee_Score'] = comm[score_cols_comm].sum(axis=1)

    # ── Track score columns ──
    # Expected layout (0-indexed):
    #   0=BUC_ID, 1=Name, 2=First Track Name,
    #   3=Att1, 4=Task1, 5=Creat1, 6=Comm1, 7=Bonus1,
    #   8=Second Track Name,
    #   9=Att2, 10=Task2, 11=Creat2, 12=Comm2, 13=Bonus2

    def safe_num(df, idx):
        if idx < len(df.columns):
            return pd.to_numeric(df.iloc[:, idx], errors='coerce').fillna(0)
        return pd.Series(0, index=df.index)

    track['Track1_Name']  = track.iloc[:, 2].astype(str).str.strip() if len(track.columns) > 2 else ''
    track['T1_Score']     = safe_num(track,3)+safe_num(track,4)+safe_num(track,5)+safe_num(track,6)+safe_num(track,7)

    def has_t2(row):
        if len(row) <= 8: return False
        v = str(row.iloc[8]).strip().lower()
        return v not in ['none','nan','','—','-']

    track['Has_T2']      = track.apply(has_t2, axis=1)
    track['Track2_Name'] = track.apply(lambda r: str(r.iloc[8]).strip() if has_t2(r) else '', axis=1)
    track['T2_Score']    = track.apply(
        lambda r: safe_num(track,9)[r.name]+safe_num(track,10)[r.name]+
                  safe_num(track,11)[r.name]+safe_num(track,12)[r.name]+safe_num(track,13)[r.name]
        if r['Has_T2'] else 0, axis=1)

    # ── Merge ──
    merged = pd.merge(
        comm[['BUC_ID'] + list(comm.columns[1:])],
        track[['BUC_ID','Track1_Name','T1_Score','Has_T2','Track2_Name','T2_Score']],
        on='BUC_ID', how='left'
    )
    merged['T1_Score'] = merged['T1_Score'].fillna(0)
    merged['T2_Score'] = merged['T2_Score'].fillna(0)
    merged['Total_Score'] = merged['Committee_Score'] + merged['T1_Score'] + merged['T2_Score']

    # ── Tier ──
    def tier(s):
        if s >= 23: return ('S', '#00ffaa')
        if s >= 18: return ('A', '#00d4ff')
        if s >= 13: return ('B', '#ffd700')
        if s >= 8:  return ('C', '#ff8800')
        return ('D', '#ff4444')
    merged['Tier'], merged['Tier_Color'] = zip(*merged['Total_Score'].map(tier))

    return comm, track, merged

# ── SIDEBAR ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚡ IEEE BUC S26")
    st.markdown("---")

    if st.button("🔄 Refresh Data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.markdown("---")
    st.markdown("### 🔍 Filters")

    try:
        comm_df, track_df, merged = load_data()
        data_ok = True
        st.success(f"✅ {len(merged)} volunteers")
        st.caption("Auto-refresh every 60s")

        committees_list = sorted([c for c in merged.iloc[:,2].dropna().unique()
                                   if str(c) not in ['nan','']])
        comm_filter = st.multiselect("Committee", committees_list)

        tracks_list = sorted([t for t in pd.concat([
            track_df['Track1_Name'], track_df['Track2_Name']
        ]).dropna().unique() if str(t) not in ['nan','','None','-']])
        track_filter = st.multiselect("Track", tracks_list)

        score_min = st.slider("Min Total Score", 0, 30, 0)

    except Exception as e:
        data_ok = False
        st.error(f"❌ {e}")

    st.markdown("---")
    st.markdown("**Data Sources**")
    st.caption("🔗 Live from Google Sheets")
    st.caption("IEEE BUC Season 26")

# ── HEADER ────────────────────────────────────────────────────────────────────
st.markdown("""
<div style='text-align:center;padding:.6rem 0 1.2rem;'>
  <h1 style='font-size:1.85rem;margin:0;letter-spacing:2px;'>⚡ IEEE BUC — SEASON 26</h1>
  <p style='color:#446688;font-size:.85rem;margin:.3rem 0;'>Volunteer Performance Dashboard · Live Data</p>
</div>
""", unsafe_allow_html=True)

if not data_ok:
    st.error("Failed to load data from Google Sheets. Check the URLs or your internet connection.")
    st.stop()

# ── APPLY FILTERS ────────────────────────────────────────────────────────────
filtered = merged.copy()
filtered = filtered[filtered['Total_Score'] >= score_min]
if comm_filter:
    filtered = filtered[filtered.iloc[:,2].isin(comm_filter)]
if track_filter:
    filtered = filtered[
        filtered['Track1_Name'].isin(track_filter) |
        filtered['Track2_Name'].isin(track_filter)
    ]

# ── KPI ROW ───────────────────────────────────────────────────────────────────
k1,k2,k3,k4,k5 = st.columns(5)
multi_track = merged['Has_T2'].fillna(False).sum()
avg_score   = merged['Total_Score'].mean()
top_name    = merged.loc[merged['Total_Score'].idxmax()].iloc[1] if len(merged) else '—'

for col, (lb, vl, sb, color) in zip([k1,k2,k3,k4,k5],[
    ("Total Volunteers", len(merged),      "registered",       "#00d4ff"),
    ("Avg Total Score",  f"{avg_score:.1f}","/ 30",            "#00d4ff"),
    ("Multi-Track",      int(multi_track),  "in 2 tracks",     "#00ffaa"),
    ("Showing",          len(filtered),     "after filters",   "#ffd700"),
    ("Top Scorer",       top_name[:16]+"…" if len(str(top_name))>16 else top_name,
                                            "this season",     "#ff8800"),
]):
    with col:
        st.markdown(f"""<div class='kpi'>
          <div class='lb'>{lb}</div>
          <div class='vl' style='color:{color};'>{vl}</div>
          <div class='sb'>{sb}</div>
        </div>""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# helper: get column value safely by position
def col(df_row, i, default='—'):
    try:
        v = df_row.iloc[i]
        return default if str(v) in ['nan','None',''] else v
    except: return default

# ── TABS ──────────────────────────────────────────────────────────────────────
tab1,tab2,tab3,tab4,tab5 = st.tabs([
    "🏆 Leaderboard","🔍 Volunteer Card","📊 Committee Analytics",
    "🛤 Track Analytics","📋 Full Table"
])

# ════════════════════════════════════════
# TAB 1 — LEADERBOARD
# ════════════════════════════════════════
with tab1:
    lh, ln = st.columns([3,1])
    with lh: st.markdown("### 🏆 Season 26 Leaderboard")
    with ln: top_n = st.number_input("Top N", 5, len(filtered), min(20,len(filtered)), 5)

    board = filtered.sort_values('Total_Score', ascending=False).head(int(top_n)).reset_index(drop=True)

    for i, row in board.iterrows():
        rank  = i + 1
        tc    = row['Tier_Color']
        score = row['Total_Score']
        name  = col(row, 1)
        buc   = row['BUC_ID']
        committee = col(row, 2)
        t1    = row.get('Track1_Name','—') or '—'
        t2    = row.get('Track2_Name','') 
        t1s   = row.get('T1_Score', 0)
        t2s   = row.get('T2_Score', 0)
        cs    = row.get('Committee_Score', 0)
        pct   = min(score/30*100, 100)

        rk_bg  = ["#FFD700","#C0C0C0","#CD7F32"][rank-1] if rank<=3 else "#0f2540"
        rk_clr = "#000" if rank<=3 else "#00d4ff"
        rk_lbl = ["🥇","🥈","🥉"][rank-1] if rank<=3 else str(rank)

        t2_badge = f"<span class='bg bg-g'>{t2}: {t2s:.1f}pts</span>" if t2 and t2 not in ['','—','None'] else ""
        comm_badge = f"<span class='bg'>{committee}</span>" if str(committee) not in ['nan','—',''] else ""

        st.markdown(f"""
        <div class='vc' style='border-left-color:{tc};'>
          <div style='display:flex;align-items:center;gap:8px;flex-wrap:wrap;'>
            <span style='width:28px;height:28px;border-radius:50%;background:{rk_bg};color:{rk_clr};
                display:inline-flex;align-items:center;justify-content:center;
                font-weight:700;font-size:.78rem;flex-shrink:0;'>{rk_lbl}</span>
            <span style='color:#ddeeff;font-weight:600;'>{name}</span>
            <span style='color:#2a4466;font-size:.75rem;'>{buc}</span>
            <span class='bg bg-y'>Tier {row["Tier"]}</span>
            {comm_badge}
            <span class='bg'>{t1}: {t1s:.1f}pts</span>
            {t2_badge}
            <span style='margin-left:auto;color:{tc};font-weight:700;font-size:1.05rem;'>{score:.1f}</span>
          </div>
          <div class='bw'><div class='bf' style='width:{pct:.1f}%;background:linear-gradient(90deg,{tc}66,{tc});'></div></div>
          <div style='font-size:.7rem;color:#2a4466;margin-top:2px;'>
            Committee: {cs:.1f} · Track1: {t1s:.1f} · Track2: {t2s:.1f}
          </div>
        </div>
        """, unsafe_allow_html=True)

# ════════════════════════════════════════
# TAB 2 — VOLUNTEER CARD
# ════════════════════════════════════════
with tab2:
    st.markdown("### 🔍 Volunteer Profile Card")
    s1,s2 = st.columns([1,2])
    with s1: mode = st.radio("Search by", ["BUC_ID","Name"])
    with s2: query = st.text_input(f"Enter {mode}", placeholder="BUC001  or  Ahmed")

    if query:
        if mode == "BUC_ID":
            res = merged[merged['BUC_ID'].str.upper() == query.upper().strip()]
        else:
            res = merged[merged.iloc[:,1].astype(str).str.lower().str.contains(query.lower())]

        if res.empty:
            st.error(f"❌ No volunteer found: {query}")
        else:
            for _, r in res.iterrows():
                score = r['Total_Score']
                tc    = r['Tier_Color']
                name  = col(r,1)
                committee = col(r,2)
                t1    = r.get('Track1_Name','—')
                t2    = r.get('Track2_Name','')
                has_t2 = r.get('Has_T2', False)
                cs    = r.get('Committee_Score',0)
                t1s   = r.get('T1_Score',0)
                t2s   = r.get('T2_Score',0)

                st.markdown(f"""
                <div style='background:linear-gradient(135deg,#0b1a2e,#0f2540);
                    border:1px solid {tc}44;border-radius:16px;padding:1.6rem 2rem;margin:.5rem 0;
                    box-shadow:0 0 30px {tc}12;'>
                  <div style='display:flex;align-items:flex-start;gap:1.5rem;flex-wrap:wrap;'>
                    <div style='flex:1;min-width:180px;'>
                      <div style='font-size:1.25rem;font-weight:700;color:#ddeeff;'>{name}</div>
                      <div style='color:#3a5577;font-size:.82rem;margin:.25rem 0;'>ID: {r["BUC_ID"]}</div>
                      <div style='margin-top:.5rem;'>
                        <span class='bg' style='border-color:{tc};color:{tc};'>Tier {r["Tier"]}</span>
                        <span class='bg'>{committee}</span>
                      </div>
                    </div>
                    <div style='text-align:center;'>
                      <div style='font-size:2.8rem;font-weight:900;color:{tc};
                          font-family:Orbitron,sans-serif;line-height:1;'>{score:.1f}</div>
                      <div style='color:#3a5577;font-size:.72rem;'>Total Score</div>
                    </div>
                  </div>
                </div>
                """, unsafe_allow_html=True)

                # Score breakdown cards
                c1,c2,c3 = st.columns(3)
                for bcol, (lbl, val, max_val, color) in zip([c1,c2,c3],[
                    ("🏢 Committee", cs, 10, "#00d4ff"),
                    (f"🛤 {t1}", t1s, 10, "#00ffaa"),
                    (f"🛤 {t2 or 'No 2nd Track'}", t2s if has_t2 else "—", 10, "#ffd700"),
                ]):
                    with bcol:
                        st.markdown(f"""<div class='kpi' style='margin-bottom:.5rem;'>
                          <div class='lb'>{lbl}</div>
                          <div class='vl' style='color:{color};font-size:1.7rem;'>{val if val!="—" else "—"}</div>
                          <div class='sb'>{'out of '+str(max_val) if val!="—" else 'not enrolled'}</div>
                        </div>""", unsafe_allow_html=True)

                # Committee score breakdown
                st.markdown("#### 🏢 Committee Score Breakdown")
                comm_row = comm_df[comm_df['BUC_ID'] == r['BUC_ID']]
                if not comm_row.empty:
                    cr = comm_row.iloc[0]
                    score_items = list(zip(
                        comm_df.columns[3:8],
                        [cr.iloc[3], cr.iloc[4], cr.iloc[5], cr.iloc[6], cr.iloc[7]],
                        [2, 4, 3, 1, 2]
                    ))
                    bc = st.columns(5)
                    for bcol,(lbl,val,mx) in zip(bc, score_items):
                        with bcol:
                            v = float(val) if str(val) not in ['nan',''] else 0
                            pct = v/mx*100 if mx else 0
                            color = "#00ffaa" if pct>=80 else ("#00d4ff" if pct>=60 else "#ffd700")
                            st.markdown(f"""<div class='kpi' style='padding:.8rem;'>
                              <div class='lb' style='font-size:.65rem;'>{lbl}</div>
                              <div class='vl' style='color:{color};font-size:1.4rem;'>{v:.0f}/{mx}</div>
                              <div class='bw' style='margin-top:6px;'>
                                <div class='bf' style='width:{pct:.0f}%;background:{color};'></div>
                              </div>
                            </div>""", unsafe_allow_html=True)

                # Track score breakdown
                if has_t2:
                    st.markdown(f"#### 🛤 Track Score Breakdown")
                    track_row = track_df[track_df['BUC_ID'] == r['BUC_ID']]
                    if not track_row.empty:
                        tr = track_row.iloc[0]
                        t1c,t2c = st.columns(2)
                        for tcol, (t_name, offsets) in zip([t1c,t2c],[
                            (t1, [3,4,5,6,7]),
                            (t2, [9,10,11,12,13])
                        ]):
                            with tcol:
                                st.markdown(f"**{t_name}**")
                                labels = ['Attendance','Task','Creativity','Communication','Bonus']
                                maxes  = [2,4,3,1,2]
                                for lbl,idx,mx in zip(labels,offsets,maxes):
                                    v = float(tr.iloc[idx]) if idx < len(tr) and str(tr.iloc[idx]) not in ['nan',''] else 0
                                    pct = v/mx*100 if mx else 0
                                    color = "#00ffaa" if pct>=80 else "#00d4ff"
                                    st.markdown(f"""
                                    <div style='display:flex;align-items:center;gap:8px;margin:4px 0;'>
                                      <span style='color:#557799;width:110px;font-size:.8rem;'>{lbl}</span>
                                      <div class='bw' style='flex:1;'><div class='bf' style='width:{pct:.0f}%;background:{color};'></div></div>
                                      <span style='color:{color};font-size:.8rem;'>{v:.0f}/{mx}</span>
                                    </div>""", unsafe_allow_html=True)
    else:
        st.info("👆 Enter BUC_ID (e.g. BUC001) or a name to see their full profile.")

# ════════════════════════════════════════
# TAB 3 — COMMITTEE ANALYTICS
# ════════════════════════════════════════
with tab3:
    st.markdown("### 📊 Committee Performance")

    comm_col_name = comm_df.columns[2]  # 3rd column = Committee name
    comm_df['Committee_Score'] = comm_df.iloc[:,3:8].apply(pd.to_numeric, errors='coerce').fillna(0).sum(axis=1)

    groups = comm_df.groupby(comm_col_name).agg(
        Members=(comm_df.columns[1],'count'),
        Avg_Score=('Committee_Score','mean'),
        Max_Score=('Committee_Score','max'),
        Total=('Committee_Score','sum'),
    ).reset_index().rename(columns={comm_col_name:'Committee'})
    groups = groups[groups['Committee'].astype(str).str.strip().isin(
        [s for s in groups['Committee'].astype(str) if s not in ['nan','']]
    )].sort_values('Avg_Score', ascending=False)

    if len(groups):
        max_avg = groups['Avg_Score'].max() or 1
        for _, g in groups.iterrows():
            pct = g['Avg_Score']/10*100
            color = "#00ffaa" if pct>=80 else ("#00d4ff" if pct>=60 else "#ffd700")
            st.markdown(f"""
            <div class='vc' style='border-left-color:{color};'>
              <div style='display:flex;align-items:center;gap:12px;'>
                <span style='color:#ddeeff;font-weight:600;width:120px;'>{g["Committee"]}</span>
                <span class='bg'>{int(g["Members"])} members</span>
                <div class='bw' style='flex:1;'><div class='bf' style='width:{pct:.0f}%;background:{color};'></div></div>
                <span style='color:{color};font-weight:700;'>avg {g["Avg_Score"]:.1f}/10</span>
              </div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("#### Individual Breakdown")
        for _, g in groups.iterrows():
            committee_name = g['Committee']
            if str(committee_name) in ['nan','']: continue
            members = comm_df[comm_df[comm_col_name] == committee_name].sort_values('Committee_Score', ascending=False)
            with st.expander(f"🏢 {committee_name} — {int(g['Members'])} members · avg {g['Avg_Score']:.1f}"):
                for __, m in members.iterrows():
                    pct = min(m['Committee_Score']/10*100, 100)
                    st.markdown(f"""
                    <div style='display:flex;align-items:center;gap:10px;margin:3px 0;'>
                      <span style='color:#334455;font-size:.75rem;width:55px;'>{m.iloc[0]}</span>
                      <span style='color:#ccd6f6;width:200px;font-size:.83rem;'>{m.iloc[1]}</span>
                      <div class='bw' style='flex:1;'><div class='bf' style='width:{pct:.0f}%;background:#00d4ff;'></div></div>
                      <span style='color:#00d4ff;font-size:.83rem;'>{m["Committee_Score"]:.1f}</span>
                    </div>""", unsafe_allow_html=True)
    else:
        st.info("Committee column is not filled yet. Fill it in your Google Sheet and refresh.")

# ════════════════════════════════════════
# TAB 4 — TRACK ANALYTICS
# ════════════════════════════════════════
with tab4:
    st.markdown("### 🛤 Track Performance")

    all_tracks = pd.concat([
        track_df[['BUC_ID','Track1_Name','T1_Score']].rename(columns={'Track1_Name':'Track','T1_Score':'Score'}),
        track_df[track_df['Has_T2']][['BUC_ID','Track2_Name','T2_Score']].rename(columns={'Track2_Name':'Track','T2_Score':'Score'}),
    ]).dropna(subset=['Track'])
    all_tracks = all_tracks[~all_tracks['Track'].isin(['','—','None','nan'])]

    if len(all_tracks):
        tg = all_tracks.groupby('Track').agg(
            Enrollments=('BUC_ID','count'),
            Avg_Score=('Score','mean'),
            Max_Score=('Score','max'),
        ).reset_index().sort_values('Avg_Score', ascending=False)

        for _, t in tg.iterrows():
            pct = min(t['Avg_Score']/10*100, 100)
            color = "#00ffaa" if pct>=80 else ("#00d4ff" if pct>=60 else "#ffd700")
            st.markdown(f"""
            <div class='vc' style='border-left-color:{color};'>
              <div style='display:flex;align-items:center;gap:10px;'>
                <span style='color:#ddeeff;font-weight:600;width:160px;font-size:.88rem;'>{t["Track"]}</span>
                <span class='bg'>{int(t["Enrollments"])} enrolled</span>
                <div class='bw' style='flex:1;'><div class='bf' style='width:{pct:.0f}%;background:{color};'></div></div>
                <span style='color:{color};font-weight:700;'>avg {t["Avg_Score"]:.1f}</span>
              </div>
            </div>""", unsafe_allow_html=True)

        st.markdown("#### Top 3 per Track")
        for _, t in tg.iterrows():
            track_name = t['Track']
            top3 = all_tracks[all_tracks['Track']==track_name].nlargest(3,'Score')
            medals = ["🥇","🥈","🥉"]
            with st.expander(f"🔬 {track_name}"):
                for i,(__, row) in enumerate(top3.iterrows()):
                    vol = merged[merged['BUC_ID']==row['BUC_ID']]
                    name = vol.iloc[0,1] if len(vol) else row['BUC_ID']
                    st.markdown(f"{medals[i] if i<3 else '·'} **{name}** — {row['Score']:.1f} pts")
    else:
        st.info("Track data not filled yet. Fill Track Names in your Google Sheet and refresh.")

# ════════════════════════════════════════
# TAB 5 — FULL TABLE
# ════════════════════════════════════════
with tab5:
    st.markdown("### 📋 Full Volunteer Database")

    fc1,fc2 = st.columns([2,1])
    with fc1: fsearch = st.text_input("🔍 Search name or BUC_ID")
    with fc2: fsort   = st.selectbox("Sort by", ['Total_Score','Committee_Score','T1_Score'])

    disp = filtered.copy()
    if fsearch:
        mask = (disp['BUC_ID'].str.lower().str.contains(fsearch.lower()) |
                disp.iloc[:,1].astype(str).str.lower().str.contains(fsearch.lower()))
        disp = disp[mask]
    disp = disp.sort_values(fsort, ascending=False)

    # Build display table
    name_col  = merged.columns[1]
    comm_col  = merged.columns[2]
    show = disp[['BUC_ID', name_col, comm_col, 'Committee_Score',
                 'Track1_Name','T1_Score','Track2_Name','T2_Score','Total_Score','Tier']].copy()
    show.columns = ['BUC_ID','Name','Committee','Comm Score',
                    'Track 1','T1 Score','Track 2','T2 Score','Total','Tier']

    csv = show.to_csv(index=False).encode('utf-8')
    st.download_button("⬇ Export CSV", csv, "IEEE_BUC_S26_scores.csv", "text/csv")

    st.dataframe(
        show.reset_index(drop=True),
        use_container_width=True,
        hide_index=True,
        column_config={
            'Total': st.column_config.ProgressColumn('Total', min_value=0, max_value=30, format="%.1f"),
            'Comm Score': st.column_config.NumberColumn(format="%.1f"),
            'T1 Score':   st.column_config.NumberColumn(format="%.1f"),
            'T2 Score':   st.column_config.NumberColumn(format="%.1f"),
        }
    )
    st.caption(f"Showing {len(disp)} of {len(merged)} volunteers")
