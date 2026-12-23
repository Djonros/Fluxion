"""Build the Fluxion website (landing page with downloads) into a folder.

    python scripts/build_site.py                # -> _site/
    python scripts/build_site.py --out public

The model table comes from the app's own catalog (core/model_catalog.json) and
the training presets from presets/training/*.json, so the site cannot drift
from the program. The documentation (mkdocs) is built separately into
<out>/docs by the Pages workflow.

No third-party packages are needed: modules are loaded by file path, and the
catalog's HTTP dependency (used only for downloads) is stubbed if missing.
"""
from __future__ import annotations

import argparse
import datetime
import html
import importlib.util
import json
import re
import shutil
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEBSITE = ROOT / "website"
PRESETS_DIR = ROOT / "presets" / "training"
DEFAULT_OUT = ROOT / "_site"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def load_catalog() -> list:
    try:
        import httpx  # noqa: F401
    except ImportError:  # only needed for downloading, not for the catalog
        sys.modules["httpx"] = types.ModuleType("httpx")
    return list(_load_module("_fluxion_model_manager", ROOT / "core" / "model_manager.py").MODEL_CATALOG)


def load_presets() -> list:
    presets_mod = _load_module("_fluxion_presets", ROOT / "finetune" / "presets.py")
    presets = [presets_mod.load_preset(p) for p in sorted(PRESETS_DIR.glob("*.json"))]
    order = {"economy": 0, "standard": 1, "quick-check": 2}
    return sorted(presets, key=lambda p: (order.get(p.id, 99), p.id))


def app_version() -> str:
    text = (ROOT / "desktop_browser" / "__init__.py").read_text(encoding="utf-8")
    return re.search(r'APP_VERSION\s*=\s*"([^"]+)"', text).group(1)


# ── formatting ───────────────────────────────────────────────────────────────

def gigabytes(size_bytes: int) -> str:
    return f"{size_bytes / 1_000_000_000:.1f}".replace(".", ",") + " ГБ"


def hf_url(repo_id: str, filename: str) -> str:
    return f"https://huggingface.co/{repo_id}/resolve/main/{filename}"


def model_rows(catalog: list) -> str:
    rows = []
    for m in sorted(catalog, key=lambda m: getattr(m, "pro", False)):  # free first
        name = m.name.split(" — ")[0]
        purpose = getattr(m, "summary", "") or ("Поиск по коду проекта (RAG)" if m.task == "embedding" else "Чат и агент")
        vram = f"от {m.vram_gb:g} ГБ" if m.vram_gb else "не нужна"
        if getattr(m, "pro", False):
            name_cell = f'{html.escape(name)} <span class="pro">Pro</span>'
            file_cell = '<span class="via-app">в программе, с лицензией Pro</span>'
        else:
            name_cell = html.escape(name)
            file_cell = (
                f'<a href="{html.escape(hf_url(m.repo_id, m.filename), quote=True)}" '
                f'download>{html.escape(m.filename)}</a>'
            )
        rows.append(
            "<tr>"
            f'<th scope="row">{name_cell}</th>'
            f"<td>{html.escape(purpose)}</td>"
            f'<td class="num">{gigabytes(m.size_bytes)}</td>'
            f'<td class="num">{vram}</td>'
            f"<td>{file_cell}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def preset_rows(presets: list) -> str:
    rows = []
    for p in presets:
        s = p.settings
        params = []
        if "max_seq_length" in s:
            params.append(f"контекст {s['max_seq_length']}")
        if "num_train_epochs" in s:
            epochs = s["num_train_epochs"]
            params.append(f"{epochs} {'эпоха' if epochs == 1 else 'эпохи' if epochs < 5 else 'эпох'}")
        if p.max_samples:
            params.append(f"{p.max_samples} примеров")
        if "lora_r" in s:
            params.append(f"LoRA r={s['lora_r']}")
        rows.append(
            "<tr>"
            f'<th scope="row">{html.escape(p.name)}</th>'
            f"<td>{html.escape(p.description)}</td>"
            f'<td class="num">от {p.min_vram_gb:g} ГБ</td>'
            f"<td>{html.escape(', '.join(params))}</td>"
            f'<td><a href="presets/{html.escape(p.id)}.json" download>{html.escape(p.id)}.json</a></td>'
            "</tr>"
        )
    return "\n".join(rows)


def lemniscate_path(cx: float = 300, cy: float = 180, a: float = 250, steps: int = 240) -> str:
    """Bernoulli's lemniscate (the ∞ sign) as an SVG path; the same formula
    drives the moving point in site.js."""
    import math

    points = []
    for i in range(steps + 1):
        t = 2 * math.pi * i / steps
        d = 1 + math.sin(t) ** 2
        points.append((cx + a * math.cos(t) / d, cy + a * math.sin(t) * math.cos(t) / d))
    head = f"M{points[0][0]:.1f} {points[0][1]:.1f}"
    return head + "".join(f" L{x:.1f} {y:.1f}" for x, y in points[1:]) + " Z"


def render(template: str, values: dict[str, str]) -> str:
    def repl(match: re.Match) -> str:
        key = match.group(1)
        if key not in values:
            raise KeyError(f"template placeholder without value: {key}")
        return values[key]

    out = re.sub(r"\{\{\s*([A-Z_]+)\s*\}\}", repl, template)
    return out


# ── pricing ──────────────────────────────────────────────────────────────────

ORDER_SUBJECT = "Fluxion Pro — заявка на лицензию"
ORDER_BODY = (
    "Здравствуйте! Хочу купить лицензию Fluxion Pro.\n\n"
    "Почта для ключа: \n"
    "Способ оплаты (перевод или счёт): \n"
)


def format_price(amount: int) -> str:
    """Return a ruble price like ``1 990 ₽`` with non-breaking spaces."""
    return f"{amount:,}".replace(",", "\u00a0") + "\u00a0₽"


def order_link(email: str) -> str:
    """Return a ``mailto:`` link that opens a pre-filled order letter."""
    from urllib.parse import quote

    return f"mailto:{email}?subject={quote(ORDER_SUBJECT)}&body={quote(ORDER_BODY)}"


def yookassa_ready(pricing: dict) -> bool:
    """True once the YooKassa shop id is set in site.json."""
    return bool(str(pricing.get("yookassa_shop_id") or "").strip())


def buy_pro_url(pricing: dict) -> str:
    """The «Купить Pro» target: the launch-price page while the launch
    discount is on, the regular Pro page otherwise, the order letter while
    the YooKassa shop is not configured yet."""
    if yookassa_ready(pricing):
        discounted = 0 < int(pricing.get("launch_price") or 0) < int(pricing["pro_price"])
        return "pay/launch/" if discounted else "pay/pro/"
    return order_link(pricing["contact_email"])


def renewal_buy_html(pricing: dict) -> str:
    """The «Продлить» button for the renewal card ('' until the YooKassa
    shop is configured in site.json)."""
    if not yookassa_ready(pricing):
        return ""
    return '<a class="button" href="pay/renewal/">Продлить</a>'


def pricing_values(pricing: dict) -> dict[str, str]:
    """Return the template values of the price section from ``site.json``."""
    pro = int(pricing["pro_price"])
    launch = int(pricing.get("launch_price") or 0)
    discounted = 0 < launch < pro
    if discounted:
        price_html = (
            f'<s class="price-old">{html.escape(format_price(pro))}</s> '
            f'<strong class="price">{html.escape(format_price(launch))}</strong>'
        )
        note = f"Стартовая цена: {pricing.get('launch_note', '').strip()}. Обычная цена — {format_price(pro)}."
    else:
        price_html = f'<strong class="price">{html.escape(format_price(pro))}</strong>'
        note = ""
    maxi = int(pricing.get("maxi_price") or 0)
    maxi_html = (
        f'<strong class="price">{html.escape(format_price(maxi))}</strong>'
        if maxi > 0
        else '<strong class="price">скоро</strong>'
    )
    maxi_url = f"pay/maxi/" if yookassa_ready(pricing) and maxi > 0 else order_link(pricing["contact_email"])
    maxi_label = "Купить Макси" if yookassa_ready(pricing) and maxi > 0 else "Запросить Макси"
    return {
        "PRO_PRICE_HTML": price_html,
        "PRO_PRICE_NOTE": html.escape(note),
        "MAXI_PRICE_HTML": maxi_html,
        "MAXI_URL": html.escape(maxi_url, quote=True),
        "MAXI_BUTTON": html.escape(maxi_label),
        "RENEWAL_PRICE": html.escape(format_price(int(pricing["renewal_price"]))),
        "BUY_PRO_URL": html.escape(buy_pro_url(pricing), quote=True),
        "RENEWAL_BUY_HTML": renewal_buy_html(pricing),
        "ORDER_URL": html.escape(order_link(pricing["contact_email"]), quote=True),
        "CONTACT_EMAIL": html.escape(pricing["contact_email"]),
    }


# ── seller details, offer ────────────────────────────────────────────────────

OFFER_DATE = datetime.date(2026, 11, 29)


def seller_values(seller: dict, pricing: dict, site_url: str) -> dict[str, str]:
    """Return the template values of the «Реквизиты» and «Оферта» pages."""
    email = html.escape(pricing["contact_email"])
    name = html.escape(seller.get("name", "").strip() or "ИП/самозанятый — данные уточняются")
    inn = html.escape(seller.get("inn", "").strip() or "—")
    address = html.escape(seller.get("address", "").strip() or "—")
    return {
        "SITE_URL": html.escape(site_url, quote=True),
        "SELLER_NAME": name,
        "SELLER_INN": inn,
        "SELLER_ADDRESS": address,
        "CONTACT_EMAIL": email,
        "OFFER_DATE": OFFER_DATE.strftime("%d.%m.%Y"),
        "PRO_PRICE": html.escape(format_price(int(pricing["pro_price"]))),
        "LAUNCH_PRICE": html.escape(format_price(int(pricing.get("launch_price") or pricing["pro_price"]))),
        "MAXI_PRICE": html.escape(format_price(int(pricing.get("maxi_price") or 0))),
        "RENEWAL_PRICE": html.escape(format_price(int(pricing["renewal_price"]))),
    }


def build_offer(out: Path, values: dict[str, str]) -> None:
    template = (WEBSITE / "offer.html").read_text(encoding="utf-8")
    (out / "offer").mkdir(parents=True, exist_ok=True)
    page = render(template, values)
    (out / "offer" / "index.html").write_text(page, encoding="utf-8")


def build_details(out: Path, values: dict[str, str]) -> None:
    template = (WEBSITE / "details.html").read_text(encoding="utf-8")
    (out / "details").mkdir(parents=True, exist_ok=True)
    page = render(template, values)
    (out / "details" / "index.html").write_text(page, encoding="utf-8")


# ── payment pages (YooKassa payment-forms constructor) ──────────────────────

YOOKASSA_FORM_CSS = "https://yookassa.ru/integration/simplepay/css/yookassa_construct_form.css?v=1.37.0"
YOOKASSA_FORM_JS = "https://yookassa.ru/integration/simplepay/js/yookassa_construct_form.js?v=1.37.0"
YOOKASSA_FORM_ACTION = "https://yookassa.ru/integration/simplepay/payment"
YOOKASSA_FORM_LOGO = "https://yookassa.ru/integration/simplepay/img/iokassa-gray.svg?v=1.37.0"

PAY_PRODUCTS = {
    "pro": {
        "title": "Оплата лицензии Fluxion Pro",
        "subject": "Fluxion Pro — лицензия на 1 год",
        "button": "Получить ключ",
        "price_key": "pro_price",
        "lead": "Лицензия Pro на одного человека: все версии программы в течение года после покупки, ключ работает на вашем компьютере без интернета.",
        "beta_note": "",
    },
    "maxi": {
        "title": "Оплата лицензии Fluxion Макси",
        "subject": "Fluxion Макси — лицензия на 1 год",
        "button": "Получить ключ",
        "price_key": "maxi_price",
        "lead": "Лицензия Макси на одного человека: всё из Pro плюс GUI-агент — агент видит экран и работает в программах за вас. Все версии программы в течение года после покупки, ключ работает на вашем компьютере без интернета.",
        "beta_note": "Макси проходит бета-тестирование: программа активно дорабатывается, отдельные функции могут меняться. Оплата принимается под ответственность плательщика — спасибо, что поддерживаете развитие.",
    },
    "launch": {
        "title": "Fluxion Pro — стартовая цена",
        "subject": "Fluxion Pro — стартовая цена",
        "button": "Получить ключ",
        "price_key": "launch_price",
        "lead": "Стартовая цена для первых 30 покупателей в обмен на честный отзыв. Дальше — обычная лицензия Pro: год обновлений и помощь по почте.",
        "beta_note": "",
    },
    "renewal": {
        "title": "Продление Fluxion Pro",
        "subject": "Fluxion Pro — продление на год",
        "button": "Продлить ключ",
        "price_key": "renewal_price",
        "lead": "Ещё год обновлений для действующей лицензии Pro: оплатите продление — новый срок ключа придёт письмом.",
        "beta_note": "",
    },
}


def payment_form_html(pricing: dict, product: dict) -> str:
    """The embedded YooKassa form from the payment-forms constructor; the
    sum comes from site.json, so it always matches the price on the page.

    Код устройства — обязательное поле формы: он уходит в платёжные данные
    (ЮKassa показывает его рядом с назначением платежа), поэтому ключ
    выпускается сразу на правильный компьютер.
    """
    amount = int(pricing[product["price_key"]])
    success = html.escape(str(pricing.get("payment_success_url") or "").strip(), quote=True)
    subject = html.escape(product["subject"])
    button = html.escape(product["button"])
    shop_id = html.escape(str(pricing["yookassa_shop_id"]).strip(), quote=True)
    return "\n".join([
        f'<link rel="stylesheet" href="{YOOKASSA_FORM_CSS}">',
        f'<form class="yoomoney-payment-form" action="{YOOKASSA_FORM_ACTION}" method="post" accept-charset="utf-8">',
        '  <div class="ym-customer-info">',
        '    <div class="ym-block-title">О покупателе</div>',
        '    <input name="cps_email" class="ym-input" placeholder="Email" type="text" value="">',
        '    <input name="custName" class="ym-input" placeholder="ФИО" type="text" value="">',
        '    <input name="cps_device_code" class="ym-input" placeholder="Код устройства (обязательно)" type="text" value="" required>',
        '  </div>',
        '  <div class="ym-hidden-inputs">',
        f'    <input name="shopSuccessURL" type="hidden" value="{success}">',
        '  </div>',
        f'  <input name="customerNumber" type="hidden" value="{subject}">',
        '  <div class="ym-payment-btn-block ym-before-line ym-align-space-between">',
        '    <div class="ym-input-icon-rub ym-display-none">',
        f'      <input name="sum" placeholder="0.00" class="ym-input ym-sum-input ym-required-input" type="number" step="any" value="{amount}">',
        '    </div>',
        f'    <button data-text="{button}" class="ym-btn-pay ym-result-price">'
        f'<span class="ym-text-crop">{button}</span> <span class="ym-price-output"> {format_price(amount)}</span></button>',
        f'    <img src="{YOOKASSA_FORM_LOGO}" class="ym-logo" width="114" height="27" alt="ЮKassa">',
        '  </div>',
        f'    <input name="shopId" type="hidden" value="{shop_id}">',
        '</form>',
        f'<script src="{YOOKASSA_FORM_JS}"></script>',
    ])


def build_pay(out: Path, values: dict[str, str], pricing: dict) -> None:
    """One payment page per product (pages are skipped while the YooKassa
    shop is unset: the buy button then opens the order letter)."""
    if not yookassa_ready(pricing):
        return
    template = (WEBSITE / "pay.html").read_text(encoding="utf-8")
    for pid, product in PAY_PRODUCTS.items():
        page = render(template, {
            **values,
            "PAY_TITLE": html.escape(product["title"]),
            "PAY_LEAD": html.escape(product["lead"]),
            "PAY_FORM": payment_form_html(pricing, product),
            "PAY_BETA": (
                f'<p class="pay-beta"><strong>Бета.</strong> {html.escape(product["beta_note"])}</p>'
                if product.get("beta_note") else ""
            ),
        })
        target = out / "pay" / pid
        target.mkdir(parents=True, exist_ok=True)
        (target / "index.html").write_text(page, encoding="utf-8")


def build_thanks(out: Path, values: dict[str, str]) -> None:
    """The post-payment page (site.json's payment_success_url)."""
    template = (WEBSITE / "thanks.html").read_text(encoding="utf-8")
    (out / "thanks").mkdir(parents=True, exist_ok=True)
    (out / "thanks-promo.jpg").write_bytes((ROOT / "assets" / "thanks-promo.jpg").read_bytes())
    (out / "thanks" / "index.html").write_text(render(template, values), encoding="utf-8")


# ── build ────────────────────────────────────────────────────────────────────

def build(out: Path) -> Path:
    config = json.loads((WEBSITE / "site.json").read_text(encoding="utf-8"))
    catalog = load_catalog()
    presets = load_presets()
    repo = config["repo"]
    releases = f"https://github.com/{repo}/releases"

    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / "presets").mkdir()
    (out / "data").mkdir()

    for name in ("styles.css", "site.js"):
        shutil.copy2(WEBSITE / name, out / name)
    shutil.copy2(ROOT / "assets" / "icon-256.png", out / "favicon.png")
    shutil.copy2(ROOT / "assets" / "banner.png", out / "og-image.png")
    for preset in presets:
        (out / "presets" / f"{preset.id}.json").write_text(
            json.dumps(preset.to_dict(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    catalog_data = {
        "app_version": app_version(),
        "models": [
            {
                "id": m.model_id, "name": m.name, "task": m.task, "default": m.default,
                "pro": getattr(m, "pro", False), "summary": getattr(m, "summary", ""),
                "size_bytes": m.size_bytes, "vram_gb": m.vram_gb, "filename": m.filename,
                # the app reads this file to pick up new models without a release
                "repo_id": m.repo_id, "tags": list(getattr(m, "tags", [])),
                **({"sha256": m.sha256} if m.sha256 else {}),
                **({"min_app_version": m.min_app_version} if getattr(m, "min_app_version", "") else {}),
                **({} if getattr(m, "pro", False) else {"url": hf_url(m.repo_id, m.filename)}),
            }
            for m in catalog
        ],
        "presets": [
            {"id": p.id, "name": p.name, "min_vram_gb": p.min_vram_gb, "url": f"presets/{p.id}.json"}
            for p in presets
        ],
    }
    (out / "data" / "catalog.json").write_text(
        json.dumps(catalog_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    values = {
        "REPO": html.escape(repo, quote=True),
        "RELEASES_URL": html.escape(releases, quote=True),
        "LATEST_URL": html.escape(f"{releases}/latest", quote=True),
        "REPO_URL": html.escape(f"https://github.com/{repo}", quote=True),
        "DOCS_URL": html.escape(config.get("docs_url", "docs/"), quote=True),
        "APP_VERSION": html.escape(app_version()),
        "MODEL_ROWS": model_rows(catalog),
        "PRESET_ROWS": preset_rows(presets),
        "SITE_URL": html.escape(config.get("site_url", ""), quote=True),
        "LEMNISCATE_PATH": lemniscate_path(),
        **pricing_values(config["pricing"]),
    }
    template = (WEBSITE / "index.html").read_text(encoding="utf-8")
    (out / "index.html").write_text(render(template, values), encoding="utf-8")

    page_values = {
        **values,
        "DOCS_URL": html.escape("../docs/", quote=True),
        **seller_values(config.get("seller", {}), config["pricing"], config.get("site_url", "")),
    }
    build_details(out, page_values)
    build_offer(out, page_values)
    build_pay(out, page_values, config["pricing"])
    build_thanks(out, page_values)

    (out / ".nojekyll").write_text("", encoding="utf-8")  # serve files as-is on GitHub Pages
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args(argv)
    out = build(Path(args.out).resolve())
    print(f"Сайт собран: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
