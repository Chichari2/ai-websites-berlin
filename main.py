import json
import os
from pathlib import Path
from typing import Literal

import httpx
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field, ValidationError


app = FastAPI(title="Artem Vologdin — Web · AI · Automation · Berlin")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

SUPPORTED_LANGS = {"en", "de", "ru"}
DEFAULT_LANG = "en"
BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8000").rstrip("/")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_ADMIN_CHAT_ID = os.getenv("TELEGRAM_ADMIN_CHAT_ID", "").strip()

FAQ_KNOWLEDGE = {
    "en": """AUTHORITATIVE FAQ (do not contradict):
- What we do: turnkey websites & landing pages, AI FAQ assistants, booking automation, Telegram/WhatsApp bots (leads, support, reminders), FastAPI backends, webhooks, CRM/Sheets/email automation.
- Positioning: compact Berlin team, fast processes; published starting packages on the Prices page (from 499 €) — final quotes still depend on scope after a brief.
- Location: Berlin-focused for SMBs; remote-friendly across Germany/EU.
- How to start: contact form, Telegram or WhatsApp with goal, business type, timeline and budget range if known.
- Pricing: starting packages listed on Prices; custom automation priced after consultation — no binding delivery dates without a clear brief.
- Bots: FAQs, lead forms, booking, notifications, Sheets/CRM hooks, human hand-off — tailored per funnel.
- AI: pragmatic assistants and booking flows — no hype about fully replacing staff.
- Legal/compliance-heavy or unclear scope: suggest direct Telegram/WhatsApp or email.""",
    "de": """AUTHORISIERTES FAQ (nicht widersprechen):
- Was wir machen: Websites & Landingpages „aus einer Hand“, KI-FAQ-Assistenten, Buchungsautomatisierung, Telegram-/WhatsApp-Bots (Leads, Support, Erinnerungen), FastAPI-Backend, Webhooks, CRM/Sheets/E-Mail-Automatisierung.
- Positionierung: kompaktes Berliner Team, schnelle Abläufe; Einstiegspakete auf der Seite „Preise“ (ab 499 €) — verbindliche Angebote erst nach Brief zum Umfang.
- Standort: Fokus Berlin/KMU; deutschlandweit/EU remote möglich.
- Erste Schritte: Kontaktformular, Telegram oder WhatsApp mit Ziel, Branche, Zeitfenster und Budgetrahmen.
- Preise: Startpakete unter Preise; individuelle Automatisierung nach Beratung — keine festen Liefertermine ohne klaren Brief.
- Bots: FAQs, Lead-Formulare, Buchung, Benachrichtigungen, Sheets/CRM, Übergabe an Menschen — je nach Funnel.
- KI: pragmatische Assistenten und Buchungsflows — keine überzogenen Versprechen.
- Rechtlich/compliance-lastig oder unklarer Scope: Telegram/WhatsApp oder E-Mail empfehlen.""",
    "ru": """АВТОРИТЕТНЫЙ FAQ (не противоречить):
- Что мы делаем: сайты и лендинги под ключ, AI FAQ-ассистенты, автоматизация записи, Telegram/WhatsApp-боты, FastAPI backend, webhooks, CRM/Sheets/email automation.
- Позиционирование: компактная команда в Берлине, быстрые процессы; стартовые пакеты на странице цен от 499 € — финальная оценка зависит от объема после короткого брифа.
- Локация: фокус на малый бизнес в Берлине; работаем удаленно по Германии/ЕС.
- Как начать: контактная форма, Telegram или WhatsApp с целью, типом бизнеса, сроками и бюджетом.
- Боты: FAQ, lead forms, booking, notifications, Sheets/CRM hooks, передача человеку.
- AI: практичные ассистенты и booking flows без обещаний полностью заменить персонал.
- Если тема юридически/комплаенс-сложная или scope неясен: предложить Telegram/WhatsApp или email.""",
}

CHAT_SYSTEM_PROMPT = """You are a minimal FAQ assistant on the team's website.

Goals:
1) Answer common questions briefly using ONLY the FAQ knowledge base plus sensible clarification questions.
2) Match the visitor language ({lang_hint}), mixing languages only if the visitor mixes them.
3) Keep replies short: typically 2–6 sentences unless the visitor asks for a checklist-style breakdown.
4) Published starting prices live on the Prices page — use those ranges when relevant. Do NOT invent bespoke quotes, binding delivery dates, or legal commitments beyond that page; steer custom scope to Telegram/WhatsApp/email.
5) If the question goes beyond the FAQ or needs bespoke discovery (integrations list, compliance, multi-team rollout): politely explain limits and suggest they tap the Talk on Telegram button in the widget or message Telegram/WhatsApp with details.

FAQ KNOWLEDGE BASE:
{faq}
"""


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=24)
    lang: Literal["en", "de", "ru"] = "en"


class HandoffRequest(BaseModel):
    transcript: str = Field(min_length=1, max_length=12000)
    lang: Literal["en", "de", "ru"] = "en"


class ContactForm(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    business_type: str = Field(default="", max_length=200)
    email: str = Field(default="", max_length=320)
    phone: str = Field(default="", max_length=120)
    need: str = Field(default="", max_length=2000)
    budget: str = Field(default="", max_length=80)
    message: str = Field(default="", max_length=8000)


def _visitor_reply_language(site_lang: Literal["en", "de", "ru"], last_message: str) -> Literal["en", "de", "ru"]:
    if site_lang in {"de", "ru"}:
        return site_lang
    low = last_message.lower()
    for hint in (
        "ß",
        "ä",
        "ö",
        "ü",
        "wie ",
        "was ",
        "kost",
        "preis",
        "hallo",
        "können",
        "können sie",
        "vielen dank",
        "grüße",
        "привет",
        "сколько",
        "цена",
        "стоимость",
        "сайт",
        "запись",
    ):
        if hint in low:
            if hint in {"привет", "сколько", "цена", "стоимость", "сайт", "запись"}:
                return "ru"
            return "de"
    return "en"


_TOPIC_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    (
        "pricing",
        (
            "price",
            "pricing",
            "cost",
            "budget",
            "quote",
            "estimate",
            "how much",
            "preis",
            "kosten",
            "kostet",
            "teuer",
            "angebot",
            "honorar",
            "gebühr",
            "цена",
            "стоимость",
            "сколько",
        ),
    ),
    (
        "services",
        (
            "what do you",
            "what can you",
            "services",
            "your offer",
            "was macht",
            "was bietet",
            "leistungen",
            "was sind",
            "услуги",
            "что вы",
        ),
    ),
    (
        "timeline",
        (
            "how fast",
            "how long",
            "timeline",
            "deadline",
            "delivery time",
            "when can",
            "wie schnell",
            "wie lange",
            "zeitrahmen",
            "wann start",
            "срок",
            "быстро",
        ),
    ),
    (
        "bots",
        (
            "telegram",
            "whatsapp",
            "chatbot",
            "chatbots",
            "messenger",
            "lead magnet",
            "lead-magnet",
        ),
    ),
    (
        "ai",
        (
            " ai ",
            "artificial intelligence",
            "chatgpt",
            "gpt",
            " llm",
            "rag",
            "embedding",
            "openai",
            " ki ",
            "künstliche",
            "chat-gpt",
        ),
    ),
]


def _match_topic_keyword(last_message: str) -> str | None:
    low = last_message.lower().strip()
    low_pad = f" {low} "
    for topic, keys in _TOPIC_KEYWORDS:
        for k in keys:
            key = k.strip().lower()
            if key in low or key in low_pad:
                return topic
    return None


_CANNED_CHAT: dict[str, dict[str, str]] = {
    "pricing": {
        "en": "Starter packages are on the Prices page (e.g. website from 499 €, business site from 899 €, AI FAQ from 699 €). Final price depends on scope after a short brief — Telegram/WhatsApp for a tailored estimate.",
        "de": "Einstiegspakete stehen unter „Preise“ (z. B. Website ab 499 €, Business-Site ab 899 €, KI-FAQ ab 699 €). Der finale Preis hängt vom Umfang nach einem kurzen Brief ab — für ein Angebot: Telegram/WhatsApp.",
        "ru": "Стартовые пакеты указаны на странице цен: сайт от 499 €, AI-решения и автоматизация зависят от объема. Для точной оценки лучше написать в Telegram/WhatsApp с кратким описанием задачи.",
    },
    "services": {
        "en": "Websites & landing pages, pragmatic AI (assistants, docs/automation), Telegram/WhatsApp bots for leads & support, plus APIs/backend when needed.",
        "de": "Websites & Landingpages, pragmatische KI (Assistenz, Dokumente/Automatisierung), Telegram-/WhatsApp‑Bots für Leads & Support, plus APIs/Backend bei Bedarf.",
        "ru": "Мы делаем сайты и лендинги, AI Receptionist, FAQ-автоматизацию, online booking, Telegram/WhatsApp-боты и backend/API-интеграции.",
    },
    "timeline": {
        "en": "Usually quickly once the brief is clear: discovery → proposal → milestones. Timing depends on deliverables.",
        "de": "Meist zügig nach klarem Brief: Discovery → Angebot → Meilensteine. Dauer hängt vom Umfang ab.",
        "ru": "Обычно быстро после понятного брифа: разбор задачи, предложение, этапы. Срок зависит от контента и интеграций.",
    },
    "bots": {
        "en": "Typical flows: FAQs, lead capture/quizzes, booking, CRM/sheet/API hooks, human hand‑off.",
        "de": "Typisch: FAQs, Lead‑Flows/Quizze, Buchungen, CRM-/Tabellen-/API‑Anbindung, Übergabe an Menschen.",
        "ru": "Типичные сценарии: FAQ, сбор заявок, запись, уведомления, Google Sheets/CRM/API-интеграции и передача человеку.",
    },
    "ai": {
        "en": "Assistants, retrieval over your documents, automation hooks, guardrails — tied to real workflows.",
        "de": "Assistenzsysteme, Retrieval über Dokumente, Automatisierung, Guardrails — mit konkretem Nutzen.",
        "ru": "AI-ассистенты, база знаний по вашим документам, автоматизация, ограничения и передача заявок в реальные каналы.",
    },
}


_GENERIC_CHAT_FALLBACK: dict[str, str] = {
    "en": (
        "For this question we’d rather reply personally — tap Talk on Telegram below with goal, deadline, and links."
    ),
    "de": (
        "Dazu antworten wir lieber persönlich — tippe unten auf Weiter zu Telegram (Ziel, Deadline, Links)."
    ),
    "ru": (
        "На такой вопрос лучше ответим лично — нажмите Telegram и пришлите цель, сроки и ссылки."
    ),
}


PROFILE = {
    "name": "Artem Vologdin",
    "title": "Web · AI · Automation · Berlin",
    "location": "Berlin, Germany",
    "subtitle": "Websites, AI assistants and bots for small businesses in Berlin — clear packages, fast delivery.",
    "telegram": "https://t.me/Chichari2",
    "whatsapp": "https://wa.me/+4917670509437",
    "email": "mailto:vologdinartem14@mail.ru",
    "github": "#",
    "linkedin": "#",
}

_LOCALES_DIR = Path(__file__).resolve().parent / "locales"


def _load_locale(lang: str) -> dict:
    path = _LOCALES_DIR / f"{lang}.json"
    with path.open(encoding="utf-8") as f:
        return json.load(f)


I18N: dict[str, dict] = {lng: _load_locale(lng) for lng in SUPPORTED_LANGS}


def resolve_lang(lang: str) -> str:
  return lang if lang in SUPPORTED_LANGS else DEFAULT_LANG


def page_url(lang: str, slug: str) -> str:
  if not slug:
    return f"/{lang}"
  return f"/{lang}/{slug}"


def render(
    request: Request,
    template_name: str,
    page_title: str,
    lang: str,
    slug: str = "",
    *,
    contact_sent: bool = False,
    contact_err: bool = False,
) -> HTMLResponse:
    selected_lang = resolve_lang(lang)
    translation = I18N[selected_lang]
    page_path = page_url(selected_lang, slug)
    current_url = f"{BASE_URL}{page_path}"
    meta_key = slug or "home"
    page_description = translation.get("meta_pages", {}).get(meta_key) or translation["meta_description"]
    page_meta_title = translation.get("meta_title") or f"{page_title} | {PROFILE['name']}"
    og_image = f"{BASE_URL}/static/img/logo-av.svg"

    return templates.TemplateResponse(
        request=request,
        name=template_name,
        context={
            "request": request,
            "page_title": page_title,
            "profile": PROFILE,
            "lang": selected_lang,
            "t": translation,
            "current_path": page_path,
            "current_url": current_url,
            "base_url": BASE_URL,
            "page_description": page_description,
            "page_meta_title": page_meta_title,
            "og_image": og_image,
            "chat_ui_json": json.dumps(translation["chat_ui"], ensure_ascii=False),
            "contact_sent": contact_sent,
            "contact_err": contact_err,
        },
    )


@app.post("/api/chat")
async def chat_api(body: ChatRequest) -> dict[str, str]:
    total_chars = sum(len(m.content) for m in body.messages)
    if total_chars > 14000:
        raise HTTPException(status_code=400, detail="message_too_long")

    last_turn = body.messages[-1]
    eff_lang = _visitor_reply_language(body.lang, last_turn.content)
    topic = _match_topic_keyword(last_turn.content)

    if not OPENAI_API_KEY:
        if topic and topic in _CANNED_CHAT:
            return {"reply": _CANNED_CHAT[topic][eff_lang]}
        return {"reply": _GENERIC_CHAT_FALLBACK[eff_lang]}

    lang_hint = "German" if eff_lang == "de" else "Russian" if eff_lang == "ru" else "English"
    faq_block = FAQ_KNOWLEDGE.get(eff_lang, FAQ_KNOWLEDGE["en"])
    system_content = CHAT_SYSTEM_PROMPT.format(lang_hint=lang_hint, faq=faq_block)

    openai_messages: list[dict[str, str]] = [{"role": "system", "content": system_content}]
    openai_messages.extend({"role": m.role, "content": m.content} for m in body.messages)

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {OPENAI_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": OPENAI_MODEL,
                    "messages": openai_messages,
                    "temperature": 0.5,
                    "max_tokens": 700,
                },
            )
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail="upstream_error") from exc

    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail="openai_error")

    payload = response.json()
    try:
        answer = payload["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError, AttributeError) as exc:
        raise HTTPException(status_code=502, detail="bad_response") from exc

    if not answer:
        raise HTTPException(status_code=502, detail="empty_response")

    return {"reply": answer}


@app.post("/api/chat/handoff")
async def chat_handoff(body: HandoffRequest) -> dict[str, bool]:
    header = f"[{body.lang}] Website chat"
    text = f"{header}\n\n{body.transcript.strip()}"
    if len(text) > 3900:
        text = text[-3900:]

    sent = False
    if TELEGRAM_BOT_TOKEN and TELEGRAM_ADMIN_CHAT_ID:
        telegram_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                tg_resp = await client.post(
                    telegram_url,
                    json={
                        "chat_id": TELEGRAM_ADMIN_CHAT_ID,
                        "text": text,
                        "disable_web_page_preview": True,
                    },
                )
                payload = tg_resp.json()
                sent = tg_resp.status_code == 200 and payload.get("ok") is True
        except httpx.RequestError:
            sent = False

    return {"sent": sent}


@app.get("/", response_class=HTMLResponse)
def home(request: Request) -> HTMLResponse:
  return RedirectResponse(url=f"/{DEFAULT_LANG}", status_code=307)



@app.get("/{lang}", response_class=HTMLResponse)
def home_lang(request: Request, lang: str) -> HTMLResponse:
    selected_lang = resolve_lang(lang)
    return render(request, "home.html", I18N[selected_lang]["nav"]["home"], selected_lang, "")


@app.get("/{lang}/services", response_class=HTMLResponse)
def services_lang(request: Request, lang: str) -> HTMLResponse:
    selected_lang = resolve_lang(lang)
    return render(request, "services.html", I18N[selected_lang]["nav"]["services"], selected_lang, "services")

@app.get("/{lang}/prices", response_class=HTMLResponse)
def prices_lang(request: Request, lang: str) -> HTMLResponse:
    selected_lang = resolve_lang(lang)
    return render(request, "prices.html", I18N[selected_lang]["nav"]["prices"], selected_lang, "prices")


@app.get("/{lang}/projects", response_class=HTMLResponse)
def projects_lang(request: Request, lang: str) -> HTMLResponse:
    selected_lang = resolve_lang(lang)
    return render(request, "projects.html", I18N[selected_lang]["nav"]["projects"], selected_lang, "projects")


@app.get("/{lang}/about", response_class=HTMLResponse)
def about_lang(request: Request, lang: str) -> HTMLResponse:
    selected_lang = resolve_lang(lang)
    return render(request, "about.html", I18N[selected_lang]["nav"]["about"], selected_lang, "about")


@app.get("/{lang}/contact", response_class=HTMLResponse)
def contact_get(request: Request, lang: str) -> HTMLResponse:
    selected_lang = resolve_lang(lang)
    sent = request.query_params.get("sent") == "1"
    err = request.query_params.get("err") == "1"
    return render(
        request,
        "contact.html",
        I18N[selected_lang]["nav"]["contact"],
        selected_lang,
        "contact",
        contact_sent=sent,
        contact_err=err,
    )


@app.post("/{lang}/contact")
async def contact_post(
    request: Request,
    lang: str,
    name: str = Form(...),
    business_type: str = Form(""),
    email: str = Form(""),
    phone: str = Form(""),
    need: str = Form(""),
    budget: str = Form(""),
    message: str = Form(""),
) -> RedirectResponse:
    selected = resolve_lang(lang)
    raw = {
        "name": name.strip(),
        "business_type": business_type.strip(),
        "email": email.strip(),
        "phone": phone.strip(),
        "need": need.strip(),
        "budget": budget.strip(),
        "message": message.strip(),
    }
    try:
        ContactForm.model_validate(raw)
    except ValidationError:
        return RedirectResponse(url=f"/{selected}/contact?err=1", status_code=303)

    body_lines = [
        f"[{selected}] Website contact form",
        "",
        f"Name: {raw['name']}",
        f"Business type: {raw['business_type'] or '—'}",
        f"Email: {raw['email'] or '—'}",
        f"Phone / WhatsApp: {raw['phone'] or '—'}",
        f"What they need: {raw['need'] or '—'}",
        f"Budget: {raw['budget'] or '—'}",
        "",
        "Message:",
        raw["message"] or "—",
    ]
    body = "\n".join(body_lines)
    if TELEGRAM_BOT_TOKEN and TELEGRAM_ADMIN_CHAT_ID:
        telegram_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                await client.post(
                    telegram_url,
                    json={
                        "chat_id": TELEGRAM_ADMIN_CHAT_ID,
                        "text": body[:3900],
                        "disable_web_page_preview": True,
                    },
                )
        except httpx.RequestError:
            pass

    return RedirectResponse(url=f"/{selected}/contact?sent=1", status_code=303)


@app.get("/services", response_class=HTMLResponse)
def legacy_services() -> RedirectResponse:
    return RedirectResponse(url=f"/{DEFAULT_LANG}/services", status_code=307)


@app.get("/projects", response_class=HTMLResponse)
def legacy_projects() -> RedirectResponse:
    return RedirectResponse(url=f"/{DEFAULT_LANG}/projects", status_code=307)


@app.get("/about", response_class=HTMLResponse)
def legacy_about() -> RedirectResponse:
    return RedirectResponse(url=f"/{DEFAULT_LANG}/about", status_code=307)


@app.get("/contact", response_class=HTMLResponse)
def legacy_contact() -> RedirectResponse:
    return RedirectResponse(url=f"/{DEFAULT_LANG}/contact", status_code=307)


@app.get("/prices", response_class=HTMLResponse)
def legacy_prices() -> RedirectResponse:
    return RedirectResponse(url=f"/{DEFAULT_LANG}/prices", status_code=307)


@app.get("/robots.txt", response_class=PlainTextResponse)
def robots() -> str:
    return f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n"


@app.get("/sitemap.xml")
def sitemap() -> Response:
    pages = ["", "services", "prices", "projects", "about", "contact"]
    urls = []
    for language in sorted(SUPPORTED_LANGS):
        for slug in pages:
            loc = f"{BASE_URL}{page_url(language, slug)}"
            urls.append(f"<url><loc>{loc}</loc></url>")
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(urls)
        + "</urlset>"
    )
    return Response(content=xml, media_type="application/xml")
