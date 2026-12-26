"""The website is generated from the app's catalog and preset files."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from core.model_manager import MODEL_CATALOG, hf_download_url
from finetune.presets import load_preset

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    import importlib.util

    spec = importlib.util.spec_from_file_location("build_site", ROOT / "scripts" / "build_site.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.build(tmp_path_factory.mktemp("site") / "out")


def test_page_is_complete(site):
    page = (site / "index.html").read_text(encoding="utf-8")
    assert "{{" not in page and "}}" not in page
    for name in ("styles.css", "site.js", "favicon.png", "og-image.png", ".nojekyll"):
        assert (site / name).exists(), name
    assert 'lang="ru"' in page


def test_every_catalog_model_is_listed(site):
    """Free models link to the file; Pro models point to the app (licence)."""
    page = (site / "index.html").read_text(encoding="utf-8")
    for model in MODEL_CATALOG:
        url = hf_download_url(model.repo_id, model.filename)
        if model.pro:
            assert url not in page
            assert model.name.split(" — ")[0] in page
        else:
            assert url in page and model.filename in page
    assert page.count('class="pro"') == sum(1 for m in MODEL_CATALOG if m.pro)


def test_every_preset_is_published_and_valid(site):
    page = (site / "index.html").read_text(encoding="utf-8")
    sources = sorted((ROOT / "presets" / "training").glob("*.json"))
    assert sources
    for source in sources:
        published = site / "presets" / source.name
        assert f'href="presets/{source.name}"' in page
        assert load_preset(published) == load_preset(source)


def test_internal_links_resolve(site):
    page = (site / "index.html").read_text(encoding="utf-8")
    for href in re.findall(r'(?:href|src)="([^"]+)"', page):
        if href.startswith(("http", "#", "docs/", "mailto:")) or not href:
            continue
        assert (site / href).exists(), href


def test_catalog_json(site):
    data = json.loads((site / "data" / "catalog.json").read_text(encoding="utf-8"))
    assert {m["id"] for m in data["models"]} == {m.model_id for m in MODEL_CATALOG}
    # the app reads this file for new models: every record must be valid for it
    from core.model_manager import parse_catalog

    assert len(parse_catalog(data)) == len(data["models"])
    assert data["presets"] and all((site / p["url"]).is_file() for p in data["presets"])


def test_site_repo_matches_update_check():
    """Download buttons and the in-app update check must use the same repo."""
    from core.update import DEFAULT_RELEASES_URL

    repo = json.loads((ROOT / "website" / "site.json").read_text(encoding="utf-8"))["repo"]
    assert f"/repos/{repo}/releases" in DEFAULT_RELEASES_URL


def test_flux_canvas_on_the_page(site):
    """The living logo: ribbon image + sparks on canvas, site.js driven."""
    page = (site / "index.html").read_text(encoding="utf-8")
    script = (site / "site.js").read_text(encoding="utf-8")
    assert 'id="flux-canvas"' in page
    assert "flux-canvas" in script and "logo-ribbon.png" in script
    # новогоднее: снег и шапка на канвасе, сезон 1 дек — 14 янв
    assert (site / "santa-hat.png").is_file() and (site / "logo-ribbon.png").is_file()
    assert "santa-hat.png" in script and "snowflakes" in script
    assert "holidayOn" in script


def test_page_text_escaped(site, monkeypatch):
    """Catalog text goes through html.escape."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("build_site3", ROOT / "scripts" / "build_site.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    fake = type("M", (), dict(name="<b>x</b>", task="chat", default=False, vram_gb=0, pro=False,
                              summary="<i>y</i>", size_bytes=1, repo_id="a/b", filename="f.gguf"))
    rows = module.model_rows([fake])
    assert "<b>x</b>" not in rows and "&lt;b&gt;x&lt;/b&gt;" in rows
    assert "<i>y</i>" not in rows


def test_prices_come_from_site_json(site):
    page = (site / "index.html").read_text(encoding="utf-8")
    pricing = json.loads((ROOT / "website" / "site.json").read_text(encoding="utf-8"))["pricing"]
    assert 'id="pricing"' in page and 'href="#pricing"' in page
    assert f"{pricing['pro_price']:,}".replace(",", "\u00a0") + "\u00a0₽" in page
    assert f"{pricing['renewal_price']:,}".replace(",", "\u00a0") + "\u00a0₽" in page
    assert 'href="pay/launch/"' in page and 'href="pay/renewal/">Продлить</a>' in page
    if pricing.get("launch_price"):
        assert 'class="price-old"' in page
        assert pricing["launch_note"] in page


def test_payment_pages_match_prices(site):
    """Each payment page embeds the YooKassa form with the site.json sum."""
    pricing = json.loads((ROOT / "website" / "site.json").read_text(encoding="utf-8"))["pricing"]
    products = {
        "pro": ("pro_price", "лицензия на 1 год"),
        "launch": ("launch_price", "стартовая цена"),
        "renewal": ("renewal_price", "продление на год"),
    }
    for pid, (price_key, subject_part) in products.items():
        page = (site / "pay" / pid / "index.html").read_text(encoding="utf-8")
        assert "{{" not in page and "}}" not in page
        assert f'value="{pricing[price_key]}"' in page
        assert pricing["yookassa_shop_id"] in page
        assert subject_part in page
        assert pricing["payment_success_url"] in page
        assert ("Продлить ключ" if pid == "renewal" else "Получить ключ") in page


def test_payment_page_links_resolve(site):
    for pid in ("pro", "maxi", "launch", "renewal"):
        page = (site / "pay" / pid / "index.html").read_text(encoding="utf-8")
        for href in re.findall(r'(?:href|src)="([^"]+)"', page):
            if href.startswith(("http", "#", "mailto:")) or not href:
                continue
            target = href.split("#", 1)[0] or "."
            if target.strip("./").rstrip("/") == "docs":  # built separately by the Pages workflow
                continue
            assert (site / "pay" / pid / target).exists(), f"{pid}: {href}"


def test_maxi_payment_page_and_button(site):
    """Макси: своя страница оплаты (сумма из site.json), прямая кнопка на главной и бета-метка."""
    config = json.loads((ROOT / "website" / "site.json").read_text(encoding="utf-8"))
    maxi = int(config["pricing"]["maxi_price"])
    page = (site / "pay" / "maxi" / "index.html").read_text(encoding="utf-8")
    assert f'value="{maxi}"' in page
    assert "Fluxion Макси — лицензия на 1 год" in page
    assert "yoomoney-payment-form" in page
    index = (site / "index.html").read_text(encoding="utf-8")
    button = re.search(r'href="(pay/maxi/)">(Купить Макси)</a>', index)
    assert button is not None and button.group(1) == "pay/maxi/" and button.group(2) == "Купить Макси"
    price = re.search(r"<strong class=\"price\">4[^<]*</strong>", index)
    assert price is not None  # «4 990 ₽» начинается с 4
    assert "плательщика" in index  # бета: оплата под ответственность плательщика
    assert "Бета" in index


def test_maxi_button_without_yookassa_is_the_order_letter():
    import importlib.util

    spec = importlib.util.spec_from_file_location("build_site_maxi", ROOT / "scripts" / "build_site.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    base = {"pro_price": 1990, "renewal_price": 990, "maxi_price": 4990, "contact_email": "a@example.com"}
    values = module.pricing_values(base)
    assert values["MAXI_URL"].startswith("mailto:a@example.com")
    assert values["MAXI_BUTTON"] == "Запросить Макси"
    ready = {**base, "yookassa_shop_id": "1535874"}
    values = module.pricing_values(ready)
    assert values["MAXI_URL"] == "pay/maxi/" and values["MAXI_BUTTON"] == "Купить Макси"


def test_thanks_page(site):
    """The post-payment page exists, is rendered and carries the user's text."""
    config = json.loads((ROOT / "website" / "site.json").read_text(encoding="utf-8"))
    page = (site / "thanks" / "index.html").read_text(encoding="utf-8")
    assert config["pricing"]["payment_success_url"] == config["site_url"] + "thanks/"
    assert "{{" not in page and "}}" not in page
    assert "Благодарим вас за покупку и использование Fluxion, ключ будет вам направлен на указанную вами почту в ближайшее время." in page
    assert 'src="../thanks-promo.jpg"' in page
    for href in re.findall(r'(?:href|src)="([^"]+)"', page):
        if href.startswith(("http", "#", "mailto:")) or not href:
            continue
        target = href.split("#", 1)[0] or "."
        if target.strip("./").rstrip("/") == "docs":  # built separately by the Pages workflow
            continue
        assert (site / "thanks" / target).exists(), href
    assert (site / "thanks-promo.jpg").read_bytes() == (ROOT / "assets" / "thanks-promo.jpg").read_bytes()


def test_buy_button_without_yookassa_is_the_order_letter():
    import importlib.util

    spec = importlib.util.spec_from_file_location("build_site4", ROOT / "scripts" / "build_site.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    base = {"pro_price": 1990, "renewal_price": 990, "contact_email": "a@example.com"}
    assert module.buy_pro_url(base).startswith("mailto:a@example.com")
    assert module.renewal_buy_html(base) == ""
    ready = {**base, "yookassa_shop_id": "1535874"}
    assert module.buy_pro_url(ready) == "pay/pro/"
    assert module.buy_pro_url({**ready, "launch_price": 990}) == "pay/launch/"
    assert module.renewal_buy_html(ready) == '<a class="button" href="pay/renewal/">Продлить</a>'


def test_launch_discount_can_be_switched_off():
    import importlib.util

    spec = importlib.util.spec_from_file_location("build_site", ROOT / "scripts" / "build_site.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    base = {"pro_price": 1990, "renewal_price": 990, "contact_email": "a@example.com"}
    plain = module.pricing_values({**base, "launch_price": 0})
    assert "price-old" not in plain["PRO_PRICE_HTML"]
    assert plain["PRO_PRICE_NOTE"] == ""
    assert module.format_price(1990) == "1\u00a0990\u00a0₽"
    sale = module.pricing_values({**base, "launch_price": 990, "launch_note": "первым десяти"})
    assert "price-old" in sale["PRO_PRICE_HTML"]
    assert "первым десяти" in sale["PRO_PRICE_NOTE"]


def test_license_dialog_points_to_the_payment_page():
    import ast

    source = (ROOT / "desktop_browser" / "license_dialog.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    urls = {
        node.targets[0].id: node.value.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in ("PRO_BUY_URL", "PRO_RENEWAL_URL")
    }
    site_url = json.loads((ROOT / "website" / "site.json").read_text(encoding="utf-8"))["site_url"]
    assert urls["PRO_BUY_URL"] == site_url + "pay/launch/"
    assert urls["PRO_RENEWAL_URL"] == site_url + "pay/renewal/"



def test_one_program_to_download(site):
    """One program: the installer and its portable .7z — no «Lite» or «Full» builds on the page."""
    page = (site / "index.html").read_text(encoding="utf-8")
    script = (site / "site.js").read_text(encoding="utf-8")
    assert "Fluxion Lite" not in page and "Fluxion Full" not in page and 'data-asset="Full"' not in page
    assert "Full" not in script and "data-full" not in page
    assert 'data-asset="Setup"' in page
