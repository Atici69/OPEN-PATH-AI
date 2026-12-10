"""Erişilebilirlik ihtiyaç kataloğu.

Kodlar veritabanında saklanır. Arayüz metinleri buradan gelir.
Teşhis istenmez; yalnızca ihtiyaç ve tercih sorulur.
"""

from __future__ import annotations

from typing import Literal

Groups = Literal["mobility", "sensory", "family", "general"]

CATALOG: tuple[dict[str, str], ...] = (
    {
        "code": "no_stairs",
        "group": "mobility",
        "label_tr": "Merdivensiz güzergâh",
        "label_en": "Step-free route",
    },
    {
        "code": "ramp",
        "group": "mobility",
        "label_tr": "Rampa olan güzergâh",
        "label_en": "Route with ramp",
    },
    {
        "code": "elevator",
        "group": "mobility",
        "label_tr": "Asansör gerekli",
        "label_en": "Elevator required",
    },
    {
        "code": "gentle_slope",
        "group": "mobility",
        "label_tr": "Az eğimli yol",
        "label_en": "Gentle slope",
    },
    {
        "code": "short_walk",
        "group": "mobility",
        "label_tr": "Az yürüme mesafesi",
        "label_en": "Short walking distance",
    },
    {
        "code": "few_transfers",
        "group": "mobility",
        "label_tr": "Az aktarma",
        "label_en": "Fewer transfers",
    },
    {
        "code": "accessible_toilet",
        "group": "general",
        "label_tr": "Erişilebilir tuvalet",
        "label_en": "Accessible toilet",
    },
    {
        "code": "rest_areas",
        "group": "general",
        "label_tr": "Dinlenme noktaları",
        "label_en": "Rest areas",
    },
    {
        "code": "voice_guidance",
        "group": "sensory",
        "label_tr": "Sesli yönlendirme",
        "label_en": "Voice guidance",
    },
    {
        "code": "large_text",
        "group": "sensory",
        "label_tr": "Büyük yazı ve yüksek kontrast",
        "label_en": "Large text and high contrast",
    },
    {
        "code": "screen_reader",
        "group": "sensory",
        "label_tr": "Ekran okuyucu desteği",
        "label_en": "Screen reader support",
    },
    {
        "code": "vision_support",
        "group": "sensory",
        "label_tr": "Görme desteği",
        "label_en": "Vision support",
    },
    {
        "code": "hearing_support",
        "group": "sensory",
        "label_tr": "İşitme desteği",
        "label_en": "Hearing support",
    },
    {
        "code": "stroller",
        "group": "family",
        "label_tr": "Bebek arabasıyla geçiş",
        "label_en": "Stroller friendly",
    },
    {
        "code": "avoid_crowds",
        "group": "general",
        "label_tr": "Kalabalıktan kaçınma",
        "label_en": "Avoid crowds",
    },
)

NEED_CODES: frozenset[str] = frozenset(item["code"] for item in CATALOG)
