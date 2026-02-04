# course_parser.py

import requests
from bs4 import BeautifulSoup
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI
from langchain_core.documents import Document
from langchain_community.document_transformers import MarkdownifyTransformer
import json
import os
from dotenv import load_dotenv

load_dotenv()

# Инициализация
md_transformer = MarkdownifyTransformer()


def get_html_from_url(url):
    """Получает HTML со страницы курса"""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        return response.text
    except requests.RequestException as e:
        print(f"Ошибка при получении страницы {url}: {e}")
        return None


def convert_html_to_md(html):
    """Конвертирует HTML в Markdown для лучшего анализа"""
    if not html:
        return ""

    soup = BeautifulSoup(html, 'html.parser')

    # Удаляем ненужные элементы
    for script in soup(["script", "style", "nav", "footer", "header"]):
        script.decompose()

    # Получаем основной контент
    main_content = soup.find('main') or soup.find('body') or soup

    clean_html = str(main_content)

    # Конвертируем в Markdown
    converted_docs = md_transformer.transform_documents([Document(page_content=clean_html)])
    markdown_content = converted_docs[0].page_content

    # Очищаем URL
    markdown_content = markdown_content.replace("https://", "").replace("http://", "")

    return markdown_content


def extract_course_info(url, use_gpt=True):
    """Извлекает информацию о курсе со страницы"""

    # Получаем HTML
    html = get_html_from_url(url)
    if not html:
        return None

    # Конвертируем в Markdown
    markdown_content = convert_html_to_md(html)

    if not markdown_content:
        print("Не удалось получить содержимое страницы")
        return None

    if use_gpt:
        # Используем GPT для извлечения информации
        return extract_with_llm(markdown_content)
    else:
        # Простой парсинг без GPT (менее точный)
        return extract_with_rules(markdown_content)


def extract_with_llm(content):
    """Извлекает информацию используя LLM"""

    # Создаем промпт
    prompt_template = """
    Проанализируй следующий текст со страницы курса и извлеки информацию.
    Верни ответ СТРОГО в формате JSON без дополнительных комментариев.

    Текст курса:
    {content}

    Извлеки следующую информацию:
    1. Есть ли помощь в трудоустройстве - ответь "Да" или "Нет" (если информации нет, возвращай "Нет")
    2. Срок обучения - укажи количество месяцев числом (если информации нет, возвращай "-")
    3. Формат обучения - выбери из: "Онлайн"/"Вебинар"/"Видеоуроки" (если информации нет, возвращай "-")
    4. Есть ли обратная связь - ответь "Да" или "Нет" (если информации нет, возвращай "Нет")
    5. Количество уроков - укажи число (если информации нет, возвращай "-")
    6. Документ - выбери из: "Нет"/"Диплом"/"Удостоверение"/"Сертификат" (если информации нет, возвращай "Нет")
    7. Домашнее задание - ответь "Да" или "Нет" (если информации нет, возвращай "Нет")
    8. Количество модулей - укажи число (если информации нет, возвращай "-")

    Формат ответа (только JSON, без markdown блоков):
    {{
        "employment_assistance": "Да/Нет",
        "duration_months": "число или -",
        "format": "Онлайн/Вебинар/Видеоуроки или -",
        "feedback": "Да/Нет",
        "lessons_count": "число или -",
        "document": "Нет/Диплом/Удостоверение/Сертификат",
        "homework": "Да/Нет",
        "modules_count": "число или -"
    }}
    """

    prompt = PromptTemplate(
        input_variables=["content"],
        template=prompt_template
    )

    # Инициализируем LLM
    llm = ChatOpenAI(
        model="deepseek/deepseek-chat-v3-0324",
        temperature=0,
        openai_api_key=os.environ.get("VSELLM_API_KEY", "your-api-key"),
        openai_api_base="https://api.vsellm.ru/v1"
    )

    # Создаем output parser
    output_parser = StrOutputParser()

    # Создаем цепочку с использованием LCEL
    chain = prompt | llm | output_parser

    # Ограничиваем размер контента (GPT имеет лимиты токенов)
    max_chars = 15000
    content_truncated = content[:max_chars] if len(content) > max_chars else content

    try:
        # Получаем результат
        result = chain.invoke({"content": content_truncated})

        # Очищаем результат от возможных markdown блоков
        result = result.strip()
        if result.startswith("```json"):
            result = result[7:]
        if result.startswith("```"):
            result = result[3:]
        if result.endswith("```"):
            result = result[:-3]
        result = result.strip()

        # Парсим JSON
        course_info = json.loads(result)

        return course_info

    except json.JSONDecodeError as e:
        print(f"Ошибка парсинга JSON: {e}")
        print(f"Ответ LLM: {result}")
        return None
    except Exception as e:
        print(f"Ошибка при работе с LLM: {e}")
        return None


def extract_with_rules(content):
    """Простое извлечение информации по правилам (без LLM)"""
    content_lower = content.lower()

    info = {
        "employment_assistance": "Нет",
        "duration_months": "-",
        "format": "-",
        "feedback": "Нет",
        "lessons_count": "-",
        "document": "Нет",
        "homework": "Нет",
        "modules_count": "-"
    }

    # Трудоустройство
    if any(word in content_lower for word in ["трудоустройств", "помощь в поиске работы", "карьерн"]):
        info["employment_assistance"] = "Да"

    # Формат
    if "вебинар" in content_lower:
        info["format"] = "Вебинар"
    elif "видеоурок" in content_lower:
        info["format"] = "Видеоуроки"
    elif "онлайн" in content_lower:
        info["format"] = "Онлайн"

    # Обратная связь
    if any(word in content_lower for word in ["обратная связь", "поддержка", "менtor"]):
        info["feedback"] = "Да"

    # Документ
    if "диплом" in content_lower:
        info["document"] = "Диплом"
    elif "удостоверение" in content_lower:
        info["document"] = "Удостоверение"
    elif "сертификат" in content_lower:
        info["document"] = "Сертификат"

    # Домашнее задание
    if any(word in content_lower for word in ["домашн", "практическ", "задани"]):
        info["homework"] = "Да"

    return info


def print_course_info(info, url):
    """Красиво выводит информацию о курсе"""
    if not info:
        print("Не удалось извлечь информацию")
        return

    print(f"\n{'=' * 60}")
    print(f"Информация о курсе: {url}")
    print(f"{'=' * 60}")
    print(f"Помощь в трудоустройстве: {info.get('employment_assistance', '-')}")
    print(f"Срок обучения: {info.get('duration_months', '-')} месяцев")
    print(f"Формат обучения: {info.get('format', '-')}")
    print(f"Обратная связь: {info.get('feedback', '-')}")
    print(f"Количество уроков: {info.get('lessons_count', '-')}")
    print(f"Документ: {info.get('document', '-')}")
    print(f"Домашнее задание: {info.get('homework', '-')}")
    print(f"Количество модулей: {info.get('modules_count', '-')}")
    print(f"{'=' * 60}\n")


def main():
    """Главная функция"""

    # Пример использования
    #course_url = "https://skillfactory.ru/data-scientist-pro"
    course_url = "https://go.avnxt.site/34f7e15c4468eee0?dl=https%3A%2F%2Fnetology.ru%2Fprograms%2Ffull-stack-razrabotka&m=4&erid=LdtCKCxkP"
    #course_url = "https://netology.ru/programs/full-stack-razrabotka?utm_source=advcake&utm_medium=cpa&utm_campaign=affiliate&utm_content=8607cd7a&advcake_params=77231f29d677127b70e085db374d20de&utm_term=77231f29d677127b70e085db374d20de&erid=LdtCKCxkP&advcake_method=4&m=4"

    print("Анализ страницы курса...")

    # Извлекаем информацию с помощью LLM
    course_info = extract_course_info(course_url, use_gpt=True)

    # Выводим результаты
    print_course_info(course_info, course_url)

    # Также можно сохранить в JSON
    if course_info:
        with open("course_info.json", "w", encoding="utf-8") as f:
            json.dump(course_info, f, ensure_ascii=False, indent=2)
        print("Результат сохранен в course_info.json")


if __name__ == "__main__":
    main()