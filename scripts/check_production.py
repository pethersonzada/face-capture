"""Verifica desktop, API e formulário real com um contato exclusivamente artificial."""
import os
import time
from playwright.sync_api import sync_playwright
from face_capture.cloud import API_URL, check_cloud
from face_capture.selfcheck import check_mvp

SITE = "https://face-recognition-frontend-rho.vercel.app"


def main():
    check_mvp()
    for _ in range(8):
        if check_cloud(timeout=15):
            break
        time.sleep(10)
    else:
        raise RuntimeError("API indisponível.")
    print("Desktop SQLite e saúde da API aprovados.")
    email = f'e2e-{os.environ["GITHUB_RUN_ID"]}-{os.environ["GITHUB_RUN_ATTEMPT"]}@example.com'
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        page.goto(SITE, wait_until="networkidle", timeout=90000)
        assert page.title() == "Face Recognition | Presença com clareza"
        assert page.locator('meta[property="og:title"]').get_attribute("content") == page.title()
        og = page.locator('meta[property="og:image"]').get_attribute("content")
        assert og and og.startswith(SITE)
        assert page.request.get(og).ok
        for asset in ("/brand.svg", "/favicon.ico", "/apple-touch-icon.png"):
            assert page.request.get(SITE + asset).ok, asset
        assert page.locator(".brand-mark").count() == 2
        assert page.locator(".brand-mark").first.evaluate("(img) => img.complete && img.naturalWidth > 0")
        print("Marca, favicon, Apple touch icon e Open Graph verificados.")
        page.locator("#contact input[name=name]").fill("TESTE AUTOMATIZADO")
        page.locator("#contact input[name=email]").fill(email)
        page.locator("#contact input[name=organization]").fill("Organização fictícia")
        page.locator("#contact textarea[name=message]").fill("Validação sintética de integração. Não é contato comercial.")
        page.locator("#contact input[name=consent]").check()
        page.locator("#contact input[name=international_consent]").check()
        with page.expect_response(lambda r: r.url == API_URL + "/v1/demo-requests" and r.request.method == "POST", timeout=90000) as info:
            page.locator("#contact button").click()
        assert info.value.status == 202, f"HTTP {info.value.status}"
        page.locator("#status").get_by_text("Solicitação recebida. Obrigado pelo interesse.").wait_for(timeout=10000)
        browser.close()
    print("Formulário real: HTTP 202 e confirmação exibida.")
    print(f"Identificador sintético para conferir persistência: {email}")


if __name__ == "__main__":
    main()
