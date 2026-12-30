import streamlit as st
import requests
import feedparser
from urllib.parse import quote
from datetime import datetime
from zoneinfo import ZoneInfo

st.set_page_config(page_title="الأخبار", page_icon="📰")
st.markdown("<style>.stApp{direction:rtl;text-align:right}</style>", unsafe_allow_html=True)

SECTIONS = {
    "🌍 العالم": "أخبار العالم",
    "🇯🇴 الأردن": "أخبار الأردن",
    "🏛️ سياسة": "سياسة",
    "⚔️ حروب": "الحرب",
    "⚽ رياضة": "رياضة",
    "💰 اقتصاد": "اقتصاد",
    "💻 تكنولوجيا": "تكنولوجيا",
    "🌿 صحة وحياة": "صحة ونمط حياة",
    "🎬 فن": "فن ومشاهير",
}

def get_news(query):
    url = f"https://news.google.com/rss/search?q={quote(query + ' when:2d')}&hl=ar&gl=JO&ceid=JO:ar"
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    entries = feedparser.parse(r.content).entries
    entries.sort(key=lambda e: tuple(e.get("published_parsed") or ()), reverse=True)
    unique = {e.title.rsplit(" - ", 1)[0]: e for e in entries}
    return list(unique.values())[:20]

def show(item, featured=False):
    with st.container(border=True):
        if featured:
            st.subheader("🔥 أحدث خبر")
        st.markdown(f"**{item.title}**")
        st.caption(item.get("published", ""))
        st.link_button("اقرأ الخبر", item.link)

st.title("📰 الأخبار")
section = st.radio("اختر القسم", list(SECTIONS), horizontal=True)
st.header(section)

search = st.text_input("🔎 ابحث في عناوين هذا القسم")
st.button("🔄 تحديث الأخبار")

try:
    news = get_news(SECTIONS[section])
    now = datetime.now(ZoneInfo("Asia/Amman")).strftime("%H:%M:%S")
    st.caption(f"آخر تحديث: {now}")
    if search:
        news = [n for n in news if search.lower() in n.title.lower()]
    if news:
        st.caption(f"عدد الأخبار: {len(news)}")
        show(news[0], featured=not search)
        for item in news[1:]:
            show(item)
    else:
        st.info("ما في نتائج، جرب كلمة ثانية أو قسم ثاني.")
except requests.RequestException:
    st.error("تعذر تحميل الأخبار، جرب بعد قليل.")
