import json
from datetime import datetime
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo

import feedparser
import requests
import streamlit as st

st.set_page_config(page_title="الأخبار", page_icon="📰")
st.markdown("<style>.stApp{direction:rtl;text-align:right}</style>", unsafe_allow_html=True)

FAV_FILE = Path("favorites.json")
FAV = "⭐ المفضلة"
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

def load_favs():
    try:
        return json.loads(FAV_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}

def toggle_fav(news):
    favs = load_favs()
    if news["link"] in favs:
        del favs[news["link"]]
    else:
        favs[news["link"]] = news
    FAV_FILE.write_text(json.dumps(favs, ensure_ascii=False), encoding="utf-8")

def get_news(query):
    url = f"https://news.google.com/rss/search?q={quote(query + ' when:2d')}&hl=ar&gl=JO&ceid=JO:ar"
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    entries = feedparser.parse(r.content).entries
    entries.sort(key=lambda e: tuple(e.get("published_parsed") or ()), reverse=True)
    unique = {e.title.rsplit(" - ", 1)[0]: e for e in entries}
    return [{"title": e.title, "link": e.link, "published": e.get("published", "")}
            for e in list(unique.values())]

def next_batch():
    st.session_state.batch = st.session_state.get("batch", 0) + 1

def show(news, favs, featured=False):
    with st.container(border=True):
        if featured:
            st.subheader("🔥 أحدث خبر")
        st.markdown(f"**{news['title']}**")
        st.caption(news["published"])
        st.link_button("اقرأ الخبر", news["link"])
        label = "❤️ بالمفضلة (إزالة)" if news["link"] in favs else "🤍 أضف للمفضلة"
        st.button(label, key=news["link"], on_click=toggle_fav, args=(news,))

st.title("📰 الأخبار")
section = st.radio("اختر القسم", list(SECTIONS) + [FAV], horizontal=True)
st.header(section)
search = st.text_input("🔎 ابحث في العناوين")
st.button("🔄 تحديث الأخبار", on_click=next_batch)
favs = load_favs()

try:
    if section == FAV:
        items = list(favs.values())[::-1]
    else:
        items = get_news(SECTIONS[section])
        now = datetime.now(ZoneInfo("Asia/Amman")).strftime("%H:%M:%S")
        st.caption(f"آخر تحديث: {now}")
    if search:
        items = [n for n in items if search.lower() in n["title"].lower()]
    if items and section != FAV:
        start = st.session_state.get("batch", 0) * 30 % len(items)
        items = (items[start:] + items[:start])[:30]
    if items:
        st.caption(f"عدد الأخبار: {len(items)}")
        for i, news in enumerate(items):
            show(news, favs, featured=(i == 0 and section != FAV and not search
                                      and st.session_state.get("batch", 0) == 0))
    else:
        st.info("ما في أخبار هون لسا.")
except requests.RequestException:
    st.error("تعذر تحميل الأخبار، جرب بعد قليل.")
