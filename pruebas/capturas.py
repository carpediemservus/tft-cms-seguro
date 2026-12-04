import os, re
from playwright.sync_api import sync_playwright
PW = "Demo-Pass-2026!"; OUT = "/home/claude/poc/capturas"
os.makedirs("/tmp/cap", exist_ok=True)
open("/tmp/cap/imagen.jpg.html", "w").write("<html><script>alert(document.domain)</script></html>")
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    # versión segura: subida rechazada
    ctx = b.new_context(ignore_https_errors=True, viewport={"width": 1100, "height": 760})
    pg = ctx.new_page()
    pg.goto("https://localhost:8443/cuenta/entrar/")
    pg.fill("#id_username", "autor1"); pg.fill("#id_password", PW); pg.click("form button[type=submit] >> nth=-1")
    pg.goto("https://localhost:8443/panel/")
    href = pg.locator("a", has_text="Borrador privado de autor1").get_attribute("href")
    pid = re.search(r"/(\d+)/", href).group(1)
    pg.goto(f"https://localhost:8443/articulos/{pid}/editar/")
    pg.set_input_files("#id_image", "/tmp/cap/imagen.jpg.html")
    pg.click("form[enctype] button[type=submit]")
    pg.wait_for_load_state()
    pg.screenshot(path=f"{OUT}/seguro_subida_rechazada.png", full_page=True)
    # versión segura: registro con aviso de privacidad y medidor
    pg.goto("https://localhost:8443/cuenta/salir/")
    ctx2 = b.new_context(ignore_https_errors=True, viewport={"width": 1100, "height": 900})
    pg2 = ctx2.new_page(); pg2.goto("https://localhost:8443/cuenta/registro/")
    pg2.fill("#id_password1", "Frase-de-paso-larga-2026")
    pg2.screenshot(path=f"{OUT}/seguro_registro.png", full_page=True)
    # línea base: inyección SQL en la búsqueda
    ctx3 = b.new_context(viewport={"width": 1100, "height": 700})
    pg3 = ctx3.new_page()
    pg3.goto("http://127.0.0.1:8000/?q=" + "zzz' UNION SELECT id, username || ':' || password, 'x' FROM auth_user --")
    pg3.screenshot(path=f"{OUT}/base_inyeccion_sql.png", full_page=True)
    b.close()
print("ok")
