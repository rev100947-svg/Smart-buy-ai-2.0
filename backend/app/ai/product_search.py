from difflib import get_close_matches
import re
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session, joinedload

from app.ai.math_utils import tfidf_cosine_scores
from app.models.models import Brand, Category, Product, ProductListing, ProductVariant


class ProductSearchService:
    """Natural-language + semantic TF-IDF product search with typo tolerance,
    Indian-language transliteration synonyms, and structured filter extraction."""

    CATEGORY_KEYWORDS = {
        "laptops": ["laptop", "notebook", "macbook", "ultrabook", "cse", "aiml", "coding", "programming", "workstation"],
        "smartphones": ["phone", "smartphone", "mobile", "5g", "camera phone", "android", "iphone"],
        "headphones": ["headphone", "headphones", "earbuds", "tws", "anc", "audio", "earphone", "headset"],
        "accessories": ["mouse", "keyboard", "dock", "hub", "charger", "ssd", "webcam"],
        "smartwatches": ["watch", "smartwatch", "fitness band", "tracker"],
        "tablets": ["tablet", "ipad", "tab"],
        "televisions": ["tv", "television", "oled", "qled", "smart tv"],
        "cameras": ["camera", "mirrorless", "dslr", "vlogging"],
        "monitors": ["monitor", "ultrawide", "display"],
        "home-appliances": ["ac", "air conditioner", "fridge", "refrigerator", "washing machine", "purifier", "microwave"],
        "gaming": ["gaming", "console", "ps5", "controller", "xbox"],
        "networking": ["router", "wifi", "mesh", "modem"],
        "smart-home": ["cctv", "smart camera", "security camera", "smart lock", "doorbell", "smart bulb"],
        "mobility-auto": ["scooter", "ev", "electric scooter", "dash cam", "dashcam", "helmet", "car"],
        "personal-care": ["trimmer", "shaver", "hair dryer", "toothbrush"],
        "fashion-lifestyle": ["shoes", "running shoes", "sneakers", "footwear", "bag", "jacket"],
        "fitness-sports": ["dumbbell", "treadmill", "cycle", "gym", "yoga"],
        "furniture-study": ["chair", "office chair", "desk", "study table", "mattress"],
    }

    KNOWN_BRANDS = [
        "apple", "samsung", "lenovo", "asus", "hp", "dell", "acer", "oneplus", "xiaomi", "redmi",
        "realme", "iqoo", "poco", "sony", "bose", "jbl", "logitech", "nothing", "motorola", "lg",
        "nike", "adidas", "philips", "tp-link", "ather", "qubo", "wakefit", "decathlon", "daikin", "canon",
    ]

    USE_CASE_TERMS = {
        "aiml": "gpu rtx ram 16gb ssd performance",
        "cse": "ram 16gb ssd processor coding linux",
        "programming": "ram 16gb ssd processor coding",
        "gaming": "rtx refresh rate 144hz cooling gpu console",
        "camera": "ois sensor camera 50mp telephoto",
        "battery": "mah battery fast charging backup",
        "student": "lightweight battery value",
        "sasta": "budget affordable value under",
        "kam": "budget low price under",
        "takuva": "budget low price affordable",
        "manchi": "best top rated quality",
        "badiya": "best top rated quality",
        "khareedna": "buy recommendation price",
        "dhara": "price discount deal",
        "kimmat": "price cost budget",
    }

    VOCAB_CORRECTIONS = [
        "laptop", "smartphone", "mobile", "headphones", "earbuds", "television", "camera", "monitor",
        "purifier", "trimmer", "scooter", "shoes", "chair", "dumbbell", "router", "smartwatch",
        "apple", "samsung", "lenovo", "asus", "xiaomi", "oneplus", "sony", "nike", "daikin", "qubo",
    ]

    def _correct_typos(self, query: str) -> str:
        tokens = query.split()
        fixed = []
        for tok in tokens:
            clean = re.sub(r"[^a-zA-Z0-9]", "", tok.lower())
            if len(clean) >= 4 and clean not in self.VOCAB_CORRECTIONS and not clean.isdigit():
                matches = get_close_matches(clean, self.VOCAB_CORRECTIONS, n=1, cutoff=0.78)
                if matches:
                    fixed.append(matches[0])
                    continue
            fixed.append(tok)
        return " ".join(fixed)

    def parse_query(self, query: str) -> Dict[str, Any]:
        corrected = self._correct_typos(query)
        q_lower = corrected.lower().strip()
        filters: Dict[str, Any] = {
            "raw_query": query,
            "normalized_query": corrected,
            "max_price": None,
            "min_price": None,
            "detected_category": None,
            "detected_brand": None,
            "spec_filters": {},
            "use_cases": [],
            "expanded_terms": [],
        }

        range_match = re.search(r"between\s*[₹rs.\s]*([\d,]+)\s*(k)?\s*(?:and|to|-)\s*[₹rs.\s]*([\d,]+)\s*(k)?", q_lower)
        if range_match:
            low = float(range_match.group(1).replace(",", "")) * (1000 if range_match.group(2) else 1)
            high = float(range_match.group(3).replace(",", "")) * (1000 if range_match.group(4) else 1)
            filters["min_price"] = min(low, high)
            filters["max_price"] = max(low, high)
        else:
            under_match = re.search(r"(?:under|below|within|max|budget|upto|up to|ke andar|lopu|<)\s*[₹rs.\s]*([\d,]+)\s*(k)?", q_lower)
            if under_match:
                val = float(under_match.group(1).replace(",", "")) * (1000 if under_match.group(2) else 1)
                filters["max_price"] = val
            else:
                amt_match = re.search(r"(?:₹|rs\.?)\s*([\d,]+)\s*(k)?", q_lower)
                if amt_match:
                    val = float(amt_match.group(1).replace(",", "")) * (1000 if amt_match.group(2) else 1)
                    filters["max_price"] = val

        for cat_slug, kws in self.CATEGORY_KEYWORDS.items():
            if any(kw in q_lower for kw in kws):
                filters["detected_category"] = cat_slug
                break

        for brand in self.KNOWN_BRANDS:
            if re.search(rf"\b{re.escape(brand)}\b", q_lower):
                filters["detected_brand"] = brand
                break

        ram_match = re.search(r"\b(6|8|12|16|24|32)\s*gb\s*(?:ram)?\b", q_lower)
        if ram_match:
            filters["spec_filters"]["ram_gb"] = f"{ram_match.group(1)}GB"
        if "5g" in q_lower:
            filters["spec_filters"]["network"] = "5G"
        if "oled" in q_lower:
            filters["spec_filters"]["panel_type"] = "OLED"

        for uc, expansion in self.USE_CASE_TERMS.items():
            if uc in q_lower:
                filters["use_cases"].append(uc)
                filters["expanded_terms"].append(expansion)

        return filters

    def search(
        self,
        db: Session,
        query: str,
        category: Optional[str] = None,
        brand: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        spec_filters: Optional[Dict[str, str]] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        parsed = self.parse_query(query)
        eff_category = category or parsed["detected_category"]
        eff_brand = brand or parsed["detected_brand"]
        eff_min = min_price if min_price is not None else parsed["min_price"]
        eff_max = max_price if max_price is not None else parsed["max_price"]
        eff_specs = {**(parsed.get("spec_filters") or {}), **(spec_filters or {})}

        q = (
            db.query(Product)
            .join(Brand)
            .join(Category)
            .options(
                joinedload(Product.brand),
                joinedload(Product.category),
                joinedload(Product.specifications),
                joinedload(Product.reviews),
                joinedload(Product.variants).joinedload(ProductVariant.listings).joinedload(ProductListing.platform),
            )
            .filter(Product.is_deleted == False)
        )

        if eff_category:
            q = q.filter(Category.slug == eff_category.lower())
        if eff_brand:
            q = q.filter(Brand.name.ilike(f"%{eff_brand}%"))

        candidates = q.all()
        if not candidates and eff_category:
            # Relax category constraint if narrow category match returned 0
            candidates = (
                db.query(Product)
                .join(Brand)
                .join(Category)
                .options(
                    joinedload(Product.brand),
                    joinedload(Product.category),
                    joinedload(Product.specifications),
                    joinedload(Product.reviews),
                    joinedload(Product.variants).joinedload(ProductVariant.listings).joinedload(ProductListing.platform),
                )
                .filter(Product.is_deleted == False)
                .all()
            )
            eff_category = None

        if not candidates:
            return [], {
                **parsed,
                "total_matches": 0,
                "effective_filters": {
                    "category": eff_category,
                    "brand": eff_brand,
                    "min_price": eff_min,
                    "max_price": eff_max,
                    "spec_filters": eff_specs,
                },
            }

        docs = []
        product_prices: Dict[int, float] = {}
        product_modes: Dict[int, str] = {}
        for p in candidates:
            all_listings = [l for v in p.variants for l in v.listings]
            in_stock = [l for l in all_listings if l.in_stock] or all_listings
            best = min(in_stock, key=lambda l: l.current_price) if in_stock else None
            product_prices[p.id] = best.current_price if best else 0.0
            product_modes[p.id] = best.data_source_mode if best else "demo"

            spec_text = " ".join(f"{s.spec_key} {s.spec_value}" for s in p.specifications)
            variant_text = " ".join(v.variant_name for v in p.variants)
            docs.append(f"{p.name} {p.brand.name} {p.category.name} {p.short_description} {spec_text} {variant_text}")

        expanded_query = f"{parsed['normalized_query']} {' '.join(parsed['expanded_terms'])}".strip()
        sims = tfidf_cosine_scores(docs, expanded_query)

        scored_items = []
        for idx, p in enumerate(candidates):
            best_price = product_prices[p.id]
            if eff_min is not None and best_price < eff_min:
                continue
            if eff_max is not None and best_price > eff_max:
                continue
            if eff_specs:
                spec_blob = " ".join(f"{s.spec_key}:{s.spec_value}" for s in p.specifications).lower() + " " + p.name.lower()
                if not all(str(val).lower().replace("gb", "") in spec_blob for val in eff_specs.values() if val):
                    continue
            sim_score = float(sims[idx])
            name_boost = 0.25 if any(tok in p.name.lower() for tok in parsed["normalized_query"].lower().split() if len(tok) > 2) else 0.0
            scored_items.append((sim_score + name_boost, p, best_price))

        scored_items.sort(key=lambda x: x[0], reverse=True)
        total = len(scored_items)
        page = scored_items[offset : offset + limit]

        results = []
        for relevance, p, best_price in page:
            listings_count = sum(len(v.listings) for v in p.variants)
            mode = product_modes.get(p.id, "demo")
            status_map = {"live": "LIVE VERIFIED", "partner": "PARTNER DATA", "manual": "MANUALLY VERIFIED", "estimated": "ESTIMATED"}
            results.append(
                {
                    "id": p.id,
                    "name": p.name,
                    "slug": p.slug,
                    "model_number": p.model_number,
                    "brand": p.brand.name,
                    "category": p.category.name,
                    "category_slug": p.category.slug,
                    "image_url": p.image_url,
                    "short_description": p.short_description,
                    "lowest_price": best_price,
                    "platforms_count": listings_count,
                    "relevance_score": round(min(1.0, relevance), 3),
                    "data_source_mode": mode,
                    "data_status": status_map.get(mode, "DEMO DATA"),
                }
            )

        return results, {
            **parsed,
            "total_matches": total,
            "effective_filters": {
                "category": eff_category,
                "brand": eff_brand,
                "min_price": eff_min,
                "max_price": eff_max,
                "spec_filters": eff_specs,
            },
        }
