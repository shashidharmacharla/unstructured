import streamlit as st
import pandas as pd
import re
from textblob import TextBlob
import matplotlib.pyplot as plt
from wordcloud import WordCloud

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.lib import styles
from reportlab.lib.units import inch

st.set_page_config(page_title="Amazon Review Analytics", layout="wide")

st.title("🛒 Amazon-Style Review Analytics Dashboard")

# ---------------- FILE UPLOAD ----------------
uploaded_file = st.file_uploader("Upload Review CSV", type=["csv"])

if uploaded_file:

    df = pd.read_csv(uploaded_file)

    # ----------- STRUCTURING -------------
    def extract_rating(text):
        match = re.search(r'Rating:\s*(\d)/5', str(text))
        return int(match.group(1)) if match else None

    df["Rating"] = df["review_text"].apply(extract_rating)

    def get_sentiment(text):
        polarity = TextBlob(str(text)).sentiment.polarity
        if polarity > 0.2:
            return "Positive"
        elif polarity < -0.2:
            return "Negative"
        return "Neutral"

    df["Sentiment"] = df["review_text"].apply(get_sentiment)

    # ----------- FAKE REVIEW DETECTION -------------
    def detect_fake(text):
        text = str(text).lower()
        if text.count("!") > 3 or "buy now" in text or "100% genuine" in text:
            return "Suspicious"
        if len(text.split()) < 4:
            return "Suspicious"
        return "Genuine"

    df["Review_Type"] = df["review_text"].apply(detect_fake)

    # ---------------- SIDEBAR FILTERS ----------------
    st.sidebar.header("Advanced Filters")

    selected_product = st.sidebar.multiselect(
        "Select Product",
        options=df["product"].unique(),
        default=df["product"].unique()
    )

    selected_sentiment = st.sidebar.multiselect(
        "Select Sentiment",
        options=df["Sentiment"].unique(),
        default=df["Sentiment"].unique()
    )

    rating_range = st.sidebar.slider(
        "Select Rating Range",
        1, 5, (1, 5)
    )

    filtered_df = df[
        (df["product"].isin(selected_product)) &
        (df["Sentiment"].isin(selected_sentiment)) &
        (df["Rating"] >= rating_range[0]) &
        (df["Rating"] <= rating_range[1])
    ]

    # ---------------- KPI METRICS ----------------
    st.subheader("Key Metrics")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Reviews", len(filtered_df))
    col2.metric("Average Rating", round(filtered_df["Rating"].mean(), 2))
    col3.metric("Positive %", 
                round((filtered_df["Sentiment"]=="Positive").mean()*100,1))
    col4.metric("Suspicious Reviews",
                len(filtered_df[filtered_df["Review_Type"]=="Suspicious"]))

    # ---------------- PRODUCT-WISE ANALYSIS ----------------
    st.subheader("Product-wise Rating Analysis")

    product_avg = filtered_df.groupby("product")["Rating"].mean()

    fig1 = plt.figure()
    product_avg.plot(kind="bar")
    plt.ylabel("Average Rating")
    st.pyplot(fig1)

    # ---------------- SENTIMENT DISTRIBUTION ----------------
    st.subheader("Sentiment Distribution")

    fig2 = plt.figure()
    filtered_df["Sentiment"].value_counts().plot(kind="pie", autopct="%1.1f%%")
    st.pyplot(fig2)

    # ---------------- WORD CLOUD ----------------
    st.subheader("Word Cloud")

    text = " ".join(filtered_df["review_text"].astype(str))
    wordcloud = WordCloud(width=800, height=400, background_color="white").generate(text)

    fig3 = plt.figure(figsize=(10,5))
    plt.imshow(wordcloud)
    plt.axis("off")
    st.pyplot(fig3)

    # ---------------- DATA TABLE ----------------
    st.subheader("Filtered Structured Data")
    st.dataframe(filtered_df)

    # ---------------- PDF REPORT DOWNLOAD ----------------
    if st.button("Download A4 PDF Report"):

        pdf_path = "review_report.pdf"
        doc = SimpleDocTemplate(pdf_path, pagesize=A4)
        elements = []

        style = styles.getSampleStyleSheet()
        elements.append(Paragraph("E-Commerce Review Analytics Report", style["Title"]))
        elements.append(Spacer(1, 0.5 * inch))

        summary_data = [
            ["Total Reviews", str(len(filtered_df))],
            ["Average Rating", str(round(filtered_df["Rating"].mean(),2))],
            ["Positive %", str(round((filtered_df["Sentiment"]=="Positive").mean()*100,1))],
            ["Suspicious Reviews", str(len(filtered_df[filtered_df["Review_Type"]=="Suspicious"]))]
        ]

        table = Table(summary_data)
        table.setStyle(TableStyle([
            ('BACKGROUND',(0,0),(-1,0),colors.grey),
            ('GRID',(0,0),(-1,-1),1,colors.black)
        ]))

        elements.append(table)
        elements.append(Spacer(1, 0.5 * inch))

        # Add product-wise table
        product_table_data = [["Product", "Avg Rating"]]
        for p, r in product_avg.items():
            product_table_data.append([p, round(r,2)])

        product_table = Table(product_table_data)
        product_table.setStyle(TableStyle([
            ('GRID',(0,0),(-1,-1),1,colors.black)
        ]))

        elements.append(product_table)

        doc.build(elements)

        with open(pdf_path, "rb") as f:
            st.download_button("Click to Download Report", f, file_name="Review_Report_A4.pdf")

else:
    st.info("Upload a CSV file to start analysis.")
