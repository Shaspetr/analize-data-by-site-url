# app.py
import streamlit as st
from course_parser import extract_course_info
import pandas as pd

st.title("📊 Сравнение курсов")

urls = st.text_area(
    "Введите URLs курсов (по одному на строку):",
    height=150
)

if st.button("Проанализировать все"):
    url_list = [url.strip() for url in urls.split('\n') if url.strip()]

    if url_list:
        results = []
        progress_bar = st.progress(0)

        for i, url in enumerate(url_list):
            st.write(f"Анализирую: {url}")
            info = extract_course_info(url, use_gpt=True)

            if info:
                info['url'] = url
                results.append(info)

            progress_bar.progress((i + 1) / len(url_list))

        if results:
            # Создаем DataFrame
            df = pd.DataFrame(results)

            # Переупорядочиваем колонки
            cols = ['url', 'employment_assistance', 'duration_months', 'format',
                    'feedback', 'lessons_count', 'document', 'homework', 'modules_count']
            df = df[cols]

            st.subheader("Результаты сравнения")
            st.dataframe(df, use_container_width=True)

            # Скачивание CSV
            csv = df.to_csv(index=False, encoding='utf-8-sig')
            st.download_button(
                "📥 Скачать сравнение (CSV)",
                csv,
                "course_comparison.csv",
                "text/csv"
            )