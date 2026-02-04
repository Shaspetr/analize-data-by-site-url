def extract_target_url(redirect_url):
    """Извлекает целевой URL из параметра dl"""
    from urllib.parse import urlparse, parse_qs, unquote

    parsed = urlparse(redirect_url)
    params = parse_qs(parsed.query)

    # Ищем параметр dl
    if 'dl' in params:
        target_url = unquote(params['dl'][0])
        return target_url

    return redirect_url


# В функции main:
def main():
    course_url = "https://go.avnxt.site/34f7e15c4468eee0?dl=https%3A%2F%2Fnetology.ru%2Fprograms%2Ffull-stack-razrabotka&m=4&erid=LdtCKCxkP"

    # Пробуем извлечь прямой URL
    direct_url = extract_target_url(course_url)
    print(f"Извлеченный URL: {direct_url}")

if __name__ == "__main__":
    main()