import re
from urllib.parse import quote

import altair as alt
import feedparser
import pandas as pd
import streamlit as st
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import TfidfVectorizer

QUERIES = ["سياسة", "حرب", "الأردن", "اقتصاد", "رياضة", "صحة", "تكنولوجيا", "العالم"]
STOP = """في من على الى إلى عن مع هذا هذه ذلك التي الذي بعد قبل بين خلال ما لا لم لن
قد كان كانت يكون أن إن او أو ثم كل بعض غير حتى عند منذ يوم اليوم وفي ومن هل كيف""".split()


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
            rows.append({"العنوان": title, "الرابط": item.link})
    return pd.DataFrame(rows, columns=["العنوان", "الرابط"]).drop_duplicates("العنوان")


def find_topics(titles, k):
    vec = TfidfVectorizer(stop_words=[clean(w) for w in STOP], min_df=2, max_df=0.5)
    X = vec.fit_transform([clean(t) for t in titles])   # النص إلى أرقام
    model = NMF(n_components=k, random_state=42, max_iter=500)
    weights = model.fit_transform(X)                    # قوة كل موضوع بكل خبر
    words = vec.get_feature_names_out()
    names = ["، ".join(words[i] for i in row.argsort()[::-1][:3])
             for row in model.components_]
    return [names[w.argmax()] if w.max() > 0 else "غير مصنف" for w in weights]


st.set_page_config(page_title="أخبار اليوم حسب الموضوع", layout="wide")
st.title("أخبار اليوم حسب الموضوع")

if st.button("تحديث الأخبار"):
    get_news.clear()

news = get_news().copy()
if len(news) < 20:
    st.error("ما وصلت أخبار كفاية. تأكد من الإنترنت واضغط تحديث.")
    st.stop()

k = st.slider("عدد المواضيع", 3, 12, 6)
news["الموضوع"] = find_topics(news["العنوان"], k)

st.metric("عدد الأخبار", len(news))
counts = news["الموضوع"].value_counts().reset_index()
counts.columns = ["الموضوع", "عدد الأخبار"]
chart = alt.Chart(counts).mark_bar().encode(
    x="عدد الأخبار:Q",
    y=alt.Y("الموضوع:N", sort="-x", title=None, axis=alt.Axis(labelLimit=180)),
    tooltip=["الموضوع", "عدد الأخبار"],
)
st.altair_chart(chart, use_container_width=True)

topic = st.selectbox("اختر موضوع", news["الموضوع"].unique())
st.dataframe(
    news[news["الموضوع"] == topic][["العنوان", "الرابط"]],
    column_config={"الرابط": st.column_config.LinkColumn(display_text="افتح الخبر")},
    hide_index=True,
)
