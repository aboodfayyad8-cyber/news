import re
from datetime import date
from html import escape
from urllib.parse import quote

import altair as alt
import feedparser
import pandas as pd
import streamlit as st
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import TfidfVectorizer

QUERIES = ["سياسة", "حرب", "الأردن", "اقتصاد", "رياضة", "صحة", "تكنولوجيا", "العالم",
           "تعليم", "ثقافة", "فن", "علوم", "فضاء", "بيئة", "طقس", "سياحة", "سيارات", "منوعات"]
STOP = """في من على الى إلى عن مع هذا هذه ذلك التي الذي بعد قبل بين خلال ما لا لم لن
قد كان كانت يكون أن إن او أو ثم كل بعض غير حتى عند منذ يوم اليوم وفي ومن هل كيف حول عام الجديد ماذا لماذا الذين بها له لها فيها""".split()


def clean(text):
    text = re.sub(r"[\u064B-\u0652]", "", text)        # حذف التشكيل
    text = re.sub("[إأآ]", "ا", text)                   # توحيد الألف
    return re.sub(r"[^\u0621-\u064A\s]", " ", text)     # إبقاء العربي فقط


@st.cache_data(ttl=60)
def get_news():
    rows = []
    for q in QUERIES:
        url = f"https://news.google.com/rss/search?q={quote(q + ' when:1d')}&hl=ar&gl=JO&ceid=JO:ar"
        for item in feedparser.parse(url).entries:
            title = item.title.rsplit(" - ", 1)[0]      # حذف اسم المصدر
            rows.append({"العنوان": title, "الرابط": item.link, "القسم": q})
    return pd.DataFrame(rows, columns=["العنوان", "الرابط", "القسم"]).drop_duplicates("العنوان")


@st.cache_data(ttl=60)
def get_trending():
    feed = feedparser.parse("https://news.google.com/rss?hl=ar&gl=JO&ceid=JO:ar")
    return [(i.title.rsplit(" - ", 1)[0], i.link) for i in feed.entries[:10]]


def find_topics(titles, k):
    vec = TfidfVectorizer(stop_words=[clean(w) for w in STOP], min_df=2, max_df=0.5)
    X = vec.fit_transform([clean(t) for t in titles])   # النص إلى أرقام
    model = NMF(n_components=k, random_state=42, max_iter=500)
    weights = model.fit_transform(X)                    # قوة كل موضوع بكل خبر
    words = vec.get_feature_names_out()
    names = ["، ".join(words[i] for i in row.argsort()[::-1][:3])
             for row in model.components_]
    return [names[w.argmax()] if w.max() > 0 else "غير مصنف" for w in weights]


st.set_page_config(page_title="أخبار اليوم", page_icon="📰", layout="centered")
st.markdown("""<style>
.stApp {background:#fff; color:#111;}
.block-container {direction:rtl; text-align:right;}
.stApp p, .stApp label, .stApp h1, .stApp h3 {color:#111;}
.head {border-top:6px solid #b80000; border-bottom:2px solid #111; text-align:center; padding:8px;}
.item {border-bottom:1px solid #ddd; padding:10px 0;}
.item a {color:#111; text-decoration:none; font-weight:600;}
.stButton button {background:#b80000; border:0;}
.stButton button p {color:#fff;}
[data-testid="stSlider"] {direction:ltr;}
[data-baseweb="select"] * {background:#fff; color:#111;}
</style>""", unsafe_allow_html=True)
st.markdown(f'<div class="head"><h1>أخبار اليوم</h1><p>{date.today():%Y/%m/%d} · مصنفة حسب الموضوع</p></div>',
            unsafe_allow_html=True)

if st.button("تحديث الأخبار"):
    get_news.clear()
    get_trending.clear()

news = get_news().copy()
if len(news) < 20:
    st.error("ما وصلت أخبار كفاية. تأكد من الإنترنت واضغط تحديث.")
    st.stop()


def bar_chart(column):
    counts = news[column].value_counts().reset_index()
    counts.columns = [column, "عدد الأخبار"]
    chart = alt.Chart(counts, background="white").mark_bar(color="#b80000").encode(
        x="عدد الأخبار:Q",
        y=alt.Y(f"{column}:N", sort="-x", title=None, axis=alt.Axis(labelLimit=180)),
        tooltip=[column, "عدد الأخبار"],
    )
    st.altair_chart(chart, use_container_width=True, theme=None)


col1, col2 = st.columns(2)
col1.metric("عدد الأخبار", len(news))
col2.metric("عدد الأقسام", news["القسم"].nunique())

st.subheader("الأكثر تداولاً الآن")
for i, (title, link) in enumerate(get_trending(), 1):
    st.markdown(f'<div class="item"><b style="color:#b80000">{i}</b>&nbsp; <a href="{escape(link)}" target="_blank">{escape(title)}</a></div>',
                unsafe_allow_html=True)

tab_news, tab_stats, tab_model = st.tabs(["الأخبار", "الإحصائيات", "تحليل المواضيع"])

with tab_news:
    section = st.selectbox("اختر القسم", news["القسم"].unique())
    search = st.text_input("ابحث في العناوين")
    shown = news[news["القسم"] == section]
    if search:
        shown = shown[shown["العنوان"].str.contains(search, regex=False)]
    for row in shown.head(30).itertuples():
        st.markdown(f'<div class="item"><a href="{escape(row.الرابط)}" target="_blank">{escape(row.العنوان)}</a></div>',
                    unsafe_allow_html=True)

with tab_stats:
    bar_chart("القسم")

with tab_model:
    st.write("النموذج يكتشف المواضيع من العناوين باستخدام TF-IDF و NMF.")
    k = st.slider("عدد المواضيع", 3, 20, 10)
    news["الموضوع"] = find_topics(news["العنوان"], k)
    bar_chart("الموضوع")
