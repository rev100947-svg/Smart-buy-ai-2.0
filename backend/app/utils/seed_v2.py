from datetime import datetime, timedelta, timezone
import math
import random
from sqlalchemy.orm import Session

from app.models.models import (
    AIModeConfig,
    Brand,
    Category,
    CategorySpecSchema,
    LanguageConfig,
    Platform,
    PlatformFeedback,
    PriceHistory,
    Product,
    ProductIdentifier,
    ProductImage,
    ProductListing,
    ProductMatch,
    ProductSpecification,
    ProductVariant,
    ProductVideo,
    Review,
    Seller,
    ServiceCenter,
    SupportContact,
    SupportPolicy,
    User,
)


def seed_v2_data(db: Session) -> None:
    """Idempotent seed for Version 2.0 tables: 12 languages, 9 AI modes, expanded taxonomy,
    category spec schemas, V2 products with barcodes/variants, support directory, and videos."""
    now = datetime.now(timezone.utc)
    rng = random.Random(2026)

    # 1. 12 Languages (minimum required by V2 spec, including RTL Urdu)
    if db.query(LanguageConfig).count() == 0:
        langs = [
            ("en", "English", "English", False, 100),
            ("hi", "Hindi", "हिन्दी", False, 100),
            ("te", "Telugu", "తెలుగు", False, 100),
            ("ta", "Tamil", "தமிழ்", False, 95),
            ("kn", "Kannada", "ಕನ್ನಡ", False, 95),
            ("ml", "Malayalam", "മലയാളം", False, 95),
            ("mr", "Marathi", "मराठी", False, 95),
            ("bn", "Bengali", "বাংলা", False, 95),
            ("gu", "Gujarati", "ગુજરાતી", False, 95),
            ("pa", "Punjabi", "ਪੰਜਾਬੀ", False, 95),
            ("or", "Odia", "ଓଡ଼ିଆ", False, 90),
            ("ur", "Urdu", "اردو", True, 90),
        ]
        for code, name, native, rtl, cov in langs:
            db.add(LanguageConfig(code=code, name=name, native_name=native, is_rtl=rtl, is_active=True, coverage_pct=cov))
        db.flush()

    # 2. 9 AI Modes
    if db.query(AIModeConfig).count() == 0:
        modes = [
            ("quick", "Quick Mode", "Short answer with top 1-3 picks and one-line reasons.", "Concise bullet summary with top verified picks under stated constraints.", "bullets", ["product_search", "price_comparison"]),
            ("expert", "Expert Mode", "In-depth specification analysis, trade-offs, benchmarks, and longevity.", "Detailed technical analysis citing verified specs, thermals, repairability, and trade-offs.", "detailed_report", ["product_search", "specs", "tco", "review_intelligence"]),
            ("budget", "Budget Mode", "Maximizes value under a stated INR budget with cheaper alternatives.", "Cost-minimizing breakdown highlighting highest value per rupee and alternatives.", "value_comparison", ["product_search", "budget_optimizer", "offer_stacker"]),
            ("compare", "Compare Mode", "Structured side-by-side analysis with verdict per use case.", "Structured comparison matrix evaluating competing models objectively.", "comparison_matrix", ["product_comparison", "smartbuy_score"]),
            ("deal_hunter", "Deal Hunter Mode", "Focuses on offers, price history, Buy/Wait, and sale calendar.", "Analyze historical lows, pre-sale inflation checks, bank stacking, and upcoming sales.", "deal_audit", ["buy_wait", "deal_authenticity", "offer_stacker", "sale_calendar"]),
            ("explain_new", "Explain Like I'm New", "Simple, jargon-free explanations of specs and trade-offs.", "Plain-language educational guide explaining RAM, OLED, ANC, ISP, and wattage clearly.", "plain_guide", ["product_search", "specs"]),
            ("voice", "Voice Mode", "Hands-free conversational replies tuned for speech output.", "Short 2-3 sentence spoken answers with clear action confirmation prompts.", "spoken_brief", ["voice_router", "product_search"]),
            ("camera", "Camera Mode", "Visual and barcode recognition intelligence for real-world items.", "Identify physical products by barcode, label OCR, or camera match with confidence levels.", "scan_candidates", ["vision_scan", "product_search"]),
            ("gift", "Gift Mode", "Recommends thoughtful gifts by recipient, occasion, and budget.", "Curated gift options organized by recipient profile, warranty ease, and INR budget.", "gift_shortlist", ["product_search", "review_intelligence"]),
        ]
        for slug, name, desc, prompt, fmt, tools in modes:
            db.add(AIModeConfig(slug=slug, name=name, description=desc, system_prompt=prompt, response_format=fmt, enabled_tools=tools, is_active=True))
        db.flush()

    # 3. Additional Categories (Taxonomy Tree)
    new_categories = [
        ("Smart Home", "smart-home", "Smart bulbs, CCTV cameras, video doorbells, smart plugs, and locks.", 5.0, 400.0, 0.25),
        ("Mobility & Auto", "mobility-auto", "Electric scooters, dash cams, helmets, tyre inflators, and car gear.", 6.0, 2500.0, 0.45),
        ("Personal Care", "personal-care", "Trimmers, hair dryers, electric toothbrushes, and health monitors.", 4.0, 300.0, 0.20),
        ("Fashion & Lifestyle", "fashion-lifestyle", "Footwear, analog watches, backpacks, sunglasses, and apparel.", 3.0, 300.0, 0.15),
        ("Fitness & Sports", "fitness-sports", "Treadmills, cycles, dumbbells, yoga mats, and fitness gear.", 6.0, 1000.0, 0.35),
        ("Furniture & Study", "furniture-study", "Ergonomic office chairs, study desks, mattresses, and lamps.", 8.0, 500.0, 0.30),
    ]
    for cname, cslug, cdesc, life, maint, res in new_categories:
        if not db.query(Category).filter(Category.slug == cslug).first():
            db.add(
                Category(
                    name=cname,
                    slug=cslug,
                    description=cdesc,
                    typical_lifespan_years=life,
                    avg_annual_maintenance_inr=maint,
                    avg_resale_retention_pct=res,
                )
            )
    db.flush()

    # Set parent relationships cleanly on electronics children if parent exists or leave top-level groups clear
    cat_by_slug = {c.slug: c for c in db.query(Category).all()}

    # 4. Category Specification Schemas (Schema-driven Dynamic Filters)
    if db.query(CategorySpecSchema).count() == 0:
        schema_specs = {
            "smartphones": [
                ("ram_gb", "RAM", "select", "GB", ["6GB", "8GB", "12GB", "16GB"], 1),
                ("storage_gb", "Storage", "select", "GB", ["128GB", "256GB", "512GB"], 2),
                ("network", "5G Support", "select", "", ["5G", "4G"], 3),
                ("refresh_rate", "Refresh Rate", "select", "Hz", ["60Hz", "120Hz", "144Hz"], 4),
                ("battery_mah", "Battery", "select", "mAh", ["4000mAh+", "5000mAh+", "5500mAh+"], 5),
                ("os", "OS", "select", "", ["Android", "iOS"], 6),
            ],
            "laptops": [
                ("ram_gb", "RAM", "select", "GB", ["8GB", "16GB", "24GB", "32GB"], 1),
                ("ssd_gb", "SSD Storage", "select", "GB", ["256GB", "512GB", "1TB"], 2),
                ("purpose", "Purpose", "select", "", ["Programming", "Gaming", "Student", "Office", "Design"], 3),
                ("gpu", "Graphics", "select", "", ["RTX 4050", "RTX 2050", "Apple Silicon", "Integrated"], 4),
                ("screen_size", "Screen Size", "select", "inch", ["13.6", "14", "15.6", "16"], 5),
            ],
            "televisions": [
                ("panel_type", "Panel Type", "select", "", ["OLED", "QLED", "4K LED"], 1),
                ("screen_size", "Screen Size", "select", "inch", ["43", "55", "65"], 2),
                ("refresh_rate", "Refresh Rate", "select", "Hz", ["60Hz", "120Hz"], 3),
                ("smart_os", "Smart OS", "select", "", ["webOS", "Google TV", "Tizen"], 4),
            ],
            "headphones": [
                ("audio_type", "Audio Type", "select", "", ["Over-Ear", "TWS", "Neckband"], 1),
                ("anc", "ANC Support", "select", "", ["Active Noise Cancellation", "Standard"], 2),
                ("connectivity", "Wired/Wireless", "select", "", ["Wireless", "Wired"], 3),
            ],
            "home-appliances": [
                ("star_rating", "Energy Star", "select", "Star", ["3 Star", "5 Star"], 1),
                ("inverter", "Inverter Tech", "select", "", ["Dual Inverter", "Digital Inverter", "Standard"], 2),
                ("appliance_type", "Type", "select", "", ["AC", "Washing Machine", "Refrigerator", "Air Purifier", "Microwave"], 3),
            ],
            "fashion-lifestyle": [
                ("size", "Size", "select", "UK", ["UK 8", "UK 9", "UK 10", "Free Size"], 1),
                ("gender", "Category", "select", "", ["Unisex", "Men", "Women"], 2),
                ("material", "Material", "select", "", ["Mesh", "Leather", "Canvas"], 3),
            ],
            "smart-home": [
                ("connectivity", "Connectivity", "select", "", ["Wi-Fi", "Bluetooth", "Zigbee"], 1),
                ("ecosystem", "Voice Assistant", "select", "", ["Alexa", "Google Home"], 2),
            ],
            "mobility-auto": [
                ("range_km", "Range", "select", "km", ["100km+", "150km+"], 1),
                ("type", "Type", "select", "", ["Electric Scooter", "Dash Cam", "Helmet"], 2),
            ],
        }
        for cslug, fields in schema_specs.items():
            cat = cat_by_slug.get(cslug)
            if not cat:
                continue
            for key, lbl, ftype, unit, opts, order in fields:
                db.add(
                    CategorySpecSchema(
                        category_id=cat.id,
                        field_key=key,
                        label=lbl,
                        field_type=ftype,
                        unit=unit,
                        options_json=opts,
                        is_filterable=True,
                        sort_order=order,
                    )
                )
        db.flush()

    # 5. Additional Platforms (Config-driven V2 targets + Brands)
    extra_platforms = [
        ("tata_cliq", "Tata CLiQ", "https://www.tatacliq.com", 87.0, 7),
        ("vijay_sales", "Vijay Sales", "https://www.vijaysales.com", 86.0, 7),
        ("myntra", "Myntra", "https://www.myntra.com", 88.0, 14),
        ("jiomart", "JioMart", "https://www.jiomart.com", 82.0, 7),
    ]
    for code, name, url, rel, ret_days in extra_platforms:
        if not db.query(Platform).filter(Platform.code == code).first():
            p = Platform(code=code, name=name, base_url=url, connector_type="config_adapter", is_active=True, reliability_score=rel, default_return_days=ret_days, health_status="demo_fallback", last_sync_at=now)
            db.add(p)
            db.flush()
            db.add(Seller(platform_id=p.id, name=f"{name} Official", rating=4.4, total_ratings=1800, is_authorized=True, fulfillment_type=f"{name} Verified"))
    db.flush()

    extra_brands = [
        ("Nike", 88.0, "Pan-India Retail & Online"),
        ("Adidas", 87.0, "Pan-India Retail & Online"),
        ("Philips", 86.0, "Pan-India Service Network"),
        ("TP-Link", 84.0, "Major Metro Service Centers"),
        ("Ather", 89.0, "Pan-India EV Experience Centers"),
        ("Qubo", 81.0, "Pan-India Hero Group Support"),
        ("Wakefit", 85.0, "Pan-India Warranty Support"),
        ("Decathlon", 90.0, "100+ Experience Stores"),
        ("Daikin", 89.0, "Pan-India AC Service Network"),
        ("Xiaomi", 83.0, "Pan-India Mi Service Centers"),
        ("POCO", 80.0, "Pan-India Service Centers"),
        ("Dell", 88.0, "Pan-India Onsite ProSupport"),
    ]
    for bname, brel, bcov in extra_brands:
        if not db.query(Brand).filter(Brand.name == bname).first():
            db.add(Brand(name=bname, reliability_score=brel, service_center_coverage=bcov))
    db.flush()

    platforms = {p.code: p for p in db.query(Platform).all()}
    sellers = {s.platform_id: s for s in db.query(Seller).all()}

    # 6. Expanded V2 Products across new & existing categories (DEMO DATA)
    v2_products = [
        {
            "name": "Xiaomi 14 Civi 5G (8GB/256GB, Cruise Blue)",
            "slug": "xiaomi-14-civi-5g",
            "model_number": "24053PY09I",
            "gtin": "8901234560011",
            "brand": "Xiaomi",
            "category": "smartphones",
            "desc": "Leica triple camera flagship killer with Snapdragon 8s Gen 3, 1.5K 120Hz AMOLED, and 67W turbo charge.",
            "image": "https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?w=600&q=80",
            "power_watts": 67.0,
            "variants": [("8GB/256GB / Cruise Blue", "XM-14CIVI-256", 42999.0, {"ram_gb": "8GB", "storage_gb": "256GB"}), ("12GB/512GB / Matcha Green", "XM-14CIVI-512", 47999.0, {"ram_gb": "12GB", "storage_gb": "512GB"})],
            "specs": [("Performance", "RAM", "8GB"), ("Storage", "Storage", "256GB"), ("Display", "Refresh Rate", "120Hz"), ("Connectivity", "5G Support", "5G"), ("Platform", "OS", "Android")],
            "listings": [("amazon_in", "B0XM14CIVI", 39999.0, 42999.0, -0.07), ("flipkart", "MOBXM14CIVI", 40499.0, 42999.0, -0.05), ("tata_cliq", "TCLQ14CIVI", 41200.0, 42999.0, -0.04)],
        },
        {
            "name": "Dell Inspiron 14 Plus Core Ultra 7 (16GB/1TB SSD)",
            "slug": "dell-inspiron-14-plus-ultra7",
            "model_number": "INSP7440",
            "gtin": "8901234560028",
            "brand": "Dell",
            "category": "laptops",
            "desc": "Intel Core Ultra 7 155H creator and coding ultrabook with 2.2K antiglare display and 1TB NVMe SSD.",
            "image": "https://images.unsplash.com/photo-1496181133206-80ce9b88a853?w=600&q=80",
            "power_watts": 65.0,
            "variants": [("16GB / 1TB SSD / Ice Blue", "DELL-7440-1TB", 94990.0, {"ram_gb": "16GB", "ssd_gb": "1TB"})],
            "specs": [("Performance", "RAM", "16GB"), ("Storage", "SSD Storage", "1TB"), ("Usage", "Purpose", "Programming"), ("Graphics", "GPU", "Integrated"), ("Display", "Screen Size", "14")],
            "listings": [("amazon_in", "B0DELL7440", 86990.0, 94990.0, -0.08), ("croma", "CRDELL7440", 88990.0, 94990.0, -0.06), ("vijay_sales", "VSDELL7440", 89490.0, 94990.0, -0.05)],
        },
        {
            "name": "Daikin 1.5 Ton 5 Star Inverter Split AC (MTKM50U)",
            "slug": "daikin-1-5-ton-5star-ac",
            "model_number": "MTKM50U",
            "gtin": "8901234560035",
            "brand": "Daikin",
            "category": "home-appliances",
            "desc": "PM 2.5 filter, Dew Clean technology, and Copper condenser coil engineered for Indian summers up to 54°C.",
            "image": "https://images.unsplash.com/photo-1585338107529-13afc5f02586?w=600&q=80",
            "power_watts": 1350.0,
            "variants": [("1.5 Ton 5 Star / White", "DK-MTKM50U", 49990.0, {"capacity": "1.5 Ton", "star": "5 Star"})],
            "specs": [("Efficiency", "Energy Star", "5 Star"), ("Cooling", "Inverter Tech", "Dual Inverter"), ("Category", "Type", "AC")],
            "listings": [("amazon_in", "B0DAIKIN50", 43490.0, 49990.0, -0.10), ("flipkart", "ACDAIKIN50", 44290.0, 49990.0, -0.08), ("reliance_digital", "RDDAIKIN50", 44990.0, 49990.0, -0.06)],
        },
        {
            "name": "Qubo Smart 360 Wi-Fi CCTV Camera Pro (2K QHD)",
            "slug": "qubo-smart-360-cctv-2k",
            "model_number": "HCA05",
            "gtin": "8901234560042",
            "brand": "Qubo",
            "category": "smart-home",
            "desc": "Made in India 2K QHD smart home security camera with AI person detection, night vision, and Alexa/Google support.",
            "image": "https://images.unsplash.com/photo-1557324232-b8917d3c3dcb?w=600&q=80",
            "power_watts": 5.0,
            "variants": [("2K QHD / White", "QUBO-360-2K", 3990.0, {"resolution": "2K"})],
            "specs": [("Smart Home", "Connectivity", "Wi-Fi"), ("Assistant", "Voice Assistant", "Alexa")],
            "listings": [("amazon_in", "B0QUBO360", 2490.0, 3990.0, -0.12), ("flipkart", "CAMQUBO360", 2690.0, 3990.0, -0.09)],
        },
        {
            "name": "Qubo Dashcam Pro 3K Dual Channel GPS",
            "slug": "qubo-dashcam-pro-3k",
            "model_number": "DC-3K-DUAL",
            "gtin": "8901234560059",
            "brand": "Qubo",
            "category": "mobility-auto",
            "desc": "Sony STARVIS sensor front & rear dash cam with built-in GPS logger and emergency G-sensor recording.",
            "image": "https://images.unsplash.com/photo-1549317661-bd82c81f1a33?w=600&q=80",
            "power_watts": 6.0,
            "variants": [("3K Dual + GPS", "QUBO-DC3K", 12990.0, {"channels": "Dual"})],
            "specs": [("Auto", "Type", "Dash Cam"), ("Optics", "Sensor", "Sony STARVIS 3K")],
            "listings": [("amazon_in", "B0QUBODC3K", 8990.0, 12990.0, -0.11), ("croma", "CRQUBODC3K", 9490.0, 12990.0, -0.07)],
        },
        {
            "name": "Philips Beard Trimmer Series 7000 Vacuum (BT7501)",
            "slug": "philips-trimmer-series-7000",
            "model_number": "BT7501/15",
            "gtin": "8901234560066",
            "brand": "Philips",
            "category": "personal-care",
            "desc": "Integrated vacuum system captures up to 90% of cut hair with 20 lock-in length settings and titanium blades.",
            "image": "https://images.unsplash.com/photo-1621607512214-68297480165e?w=600&q=80",
            "power_watts": 5.0,
            "variants": [("Series 7000 Black", "PH-BT7501", 3995.0, {"runtime_min": 80})],
            "specs": [("Grooming", "Blades", "Self-Sharpening Titanium"), ("Battery", "Runtime", "80 mins")],
            "listings": [("amazon_in", "B0PHBT7501", 2899.0, 3995.0, -0.10), ("flipkart", "TRMPH7501", 2999.0, 3995.0, -0.08)],
        },
        {
            "name": "Nike Downshifter 13 Running Shoes (India Fit)",
            "slug": "nike-downshifter-13-running",
            "model_number": "FD6454-001",
            "gtin": "8901234560073",
            "brand": "Nike",
            "category": "fashion-lifestyle",
            "desc": "Breathable mesh upper with updated supportive midfoot fit band and durable rubber traction outsole.",
            "image": "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=600&q=80",
            "power_watts": 0.0,
            "variants": [("UK 9 / Black-White", "NIKE-DS13-UK9", 4295.0, {"size": "UK 9"}), ("UK 10 / Black-White", "NIKE-DS13-UK10", 4295.0, {"size": "UK 10"})],
            "specs": [("Apparel", "Size", "UK 9"), ("Audience", "Category", "Men"), ("Build", "Material", "Mesh")],
            "listings": [("myntra", "MYN-NKDS13", 3295.0, 4295.0, -0.11), ("amazon_in", "B0NKDS13", 3495.0, 4295.0, -0.08), ("flipkart", "SHONKDS13", 3549.0, 4295.0, -0.07)],
        },
        {
            "name": "Decathlon Domyos Adjustable Cast Iron Dumbbell Kit 20kg",
            "slug": "decathlon-domyos-dumbbell-20kg",
            "model_number": "DOMYOS-20KG",
            "gtin": "8901234560080",
            "brand": "Decathlon",
            "category": "fitness-sports",
            "desc": "Expandable home gym weight training dumbbell kit with knurled steel bars, disc collars, and carry case.",
            "image": "https://images.unsplash.com/photo-1517836357463-d25dfeac3438?w=600&q=80",
            "power_watts": 0.0,
            "variants": [("20kg Set", "DEC-DB20", 4999.0, {"weight": "20kg"})],
            "specs": [("Weight", "Total Kit", "20 kg"), ("Grip", "Handle", "Knurled Steel")],
            "listings": [("amazon_in", "B0DECDB20", 4499.0, 4999.0, -0.05), ("jiomart", "JMDECDB20", 4699.0, 4999.0, -0.03)],
        },
        {
            "name": "Wakefit ErgoPro Mesh Ergonomic Office Chair",
            "slug": "wakefit-ergopro-office-chair",
            "model_number": "WKCH-ERGOPRO",
            "gtin": "8901234560097",
            "brand": "Wakefit",
            "category": "furniture-study",
            "desc": "Breathable Korean mesh ergonomic chair with adjustable lumbar support, 2D armrests, and synchro-tilt lock.",
            "image": "https://images.unsplash.com/photo-1580480055273-228ff5388ef8?w=600&q=80",
            "power_watts": 0.0,
            "variants": [("High Back Black", "WK-ERGO-HB", 11999.0, {"back": "High Back"})],
            "specs": [("Support", "Lumbar", "Adjustable"), ("Warranty", "Manufacturer", "3 Years")],
            "listings": [("amazon_in", "B0WKERGOPRO", 7499.0, 11999.0, -0.09), ("flipkart", "CHRWKERGO", 7699.0, 11999.0, -0.07)],
        },
        {
            "name": "POCO X6 Pro 5G (12GB/512GB, Spectre Black)",
            "slug": "poco-x6-pro-5g",
            "model_number": "2311DRK48I",
            "gtin": "8901234560103",
            "brand": "POCO",
            "category": "smartphones",
            "desc": "Dimensity 8300-Ultra powerhouse with 1.5K 120Hz Flow AMOLED, 512GB UFS 4.0 storage, and 67W fast charging.",
            "image": "https://images.unsplash.com/photo-1598327105666-5b89351aff97?w=600&q=80",
            "power_watts": 67.0,
            "variants": [("12GB/512GB / Black", "POCO-X6P-512", 29999.0, {"ram_gb": "12GB", "storage_gb": "512GB"})],
            "specs": [("Performance", "RAM", "12GB"), ("Storage", "Storage", "512GB"), ("Display", "Refresh Rate", "120Hz"), ("Connectivity", "5G Support", "5G"), ("Platform", "OS", "Android")],
            "listings": [("flipkart", "MOBPOCOX6P", 24999.0, 29999.0, -0.09), ("amazon_in", "B0POCOX6P", 26499.0, 29999.0, -0.05)],
        },
        {
            "name": "Ather 450X 3.7kWh Pro Pack Smart Electric Scooter (Deposit Voucher)",
            "slug": "ather-450x-3-7kwh-ev",
            "model_number": "ATH-450X-37",
            "gtin": "8901234560110",
            "brand": "Ather",
            "category": "mobility-auto",
            "desc": "India flagship smart electric scooter booking voucher with Google Maps navigation, 150km IDC range, and fast Warp mode.",
            "image": "https://images.unsplash.com/photo-1558981403-c5f9899a28bc?w=600&q=80",
            "power_watts": 6400.0,
            "variants": [("3.7 kWh Pro Pack", "ATH-450X-PRO", 159990.0, {"range": "150km+"})],
            "specs": [("EV", "Type", "Electric Scooter"), ("Range", "Range", "150km+")],
            "listings": [("flipkart", "EVATH450X", 154990.0, 159990.0, -0.03), ("amazon_in", "B0ATH450X", 156500.0, 159990.0, -0.02)],
        },
        {
            "name": "Philips Air Purifier Series 2000 (AC2958/63 HEPA)",
            "slug": "philips-air-purifier-ac2958",
            "model_number": "AC2958/63",
            "gtin": "8901234560127",
            "brand": "Philips",
            "category": "home-appliances",
            "desc": "Removes 99.97% aerosols, dust, and PM2.5 allergens up to 390 sq ft with Vitashield Intelligent Purification.",
            "image": "https://images.unsplash.com/photo-1585771724684-38269d6639fd?w=600&q=80",
            "power_watts": 46.0,
            "variants": [("390 sq ft / White", "PH-AC2958", 21995.0, {"coverage": "390 sqft"})],
            "specs": [("Category", "Type", "Air Purifier"), ("Efficiency", "Energy Star", "5 Star")],
            "listings": [("amazon_in", "B0PHAC2958", 16499.0, 21995.0, -0.10), ("croma", "CRPH2958", 17499.0, 21995.0, -0.06)],
        },
    ]

    for item in v2_products:
        if db.query(Product).filter(Product.slug == item["slug"]).first():
            continue
        brand = db.query(Brand).filter(Brand.name == item["brand"]).first()
        cat = db.query(Category).filter(Category.slug == item["category"]).first()
        if not brand or not cat:
            continue
        prod = Product(
            name=item["name"],
            slug=item["slug"],
            model_number=item["model_number"],
            gtin=item["gtin"],
            brand_id=brand.id,
            category_id=cat.id,
            short_description=item["desc"],
            image_url=item["image"],
            image_source="Unsplash / Demo Catalog",
            power_watts=item["power_watts"],
            warranty_months=12,
        )
        db.add(prod)
        db.flush()
        db.add(ProductImage(product_id=prod.id, image_url=item["image"], image_type="primary", tags_json=[item["brand"].lower(), item["category"], item["model_number"].lower()], source="Demo Catalog"))
        for grp, k, v in item["specs"]:
            db.add(ProductSpecification(product_id=prod.id, spec_group=grp, spec_key=k, spec_value=v))
        for idx, (vname, sku, vmrp, attrs) in enumerate(item["variants"]):
            var = ProductVariant(product_id=prod.id, variant_name=vname, sku=sku, attributes=attrs, verified_mrp=vmrp, is_default=(idx == 0))
            db.add(var)
            db.flush()
            if idx == 0:
                for pcode, ext_id, cur_p, mrp, drift in item["listings"]:
                    plat = platforms.get(pcode)
                    if not plat:
                        continue
                    db.add(ProductIdentifier(product_id=prod.id, variant_id=var.id, gtin=item["gtin"], ean=item["gtin"], model_number=item["model_number"], asin=ext_id if pcode == "amazon_in" else None, platform_code=pcode, platform_sku=ext_id))
                    listing = ProductListing(
                        variant_id=var.id,
                        platform_id=plat.id,
                        seller_id=sellers[plat.id].id if plat.id in sellers else None,
                        external_id=ext_id,
                        product_url=f"{plat.base_url}/dp/{ext_id}",
                        current_price=cur_p,
                        mrp=mrp,
                        mrp_verified=True,
                        data_source_mode="demo",
                        last_checked_at=now,
                    )
                    db.add(listing)
                    db.flush()
                    base_avg = cur_p / (1.0 + drift)
                    for day_back in range(45, 0, -3):
                        dt = now - timedelta(days=day_back)
                        wave = math.sin(day_back / 8.0) * 0.04 + rng.uniform(-0.02, 0.02)
                        db.add(PriceHistory(listing_id=listing.id, price=round(base_avg * (1.0 + wave), -1), mrp=mrp, recorded_at=dt, source="demo_historical"))
                    db.add(PriceHistory(listing_id=listing.id, price=cur_p, mrp=mrp, recorded_at=now, source="demo_historical"))
        db.add(Review(product_id=prod.id, platform_code="amazon_in", source_type="platform", author_alias="Verified Customer", rating=4.5, title="Great value for Indian conditions", body="Tested daily usage, delivery and packaging were smooth. Service support in metro cities is reliable.", verified_purchase=True, helpful_votes=14, reviewed_at=now - timedelta(days=3)))
        db.add(Review(product_id=prod.id, platform_code="smartbuy", source_type="smartbuy_user", author_alias="SmartBuy Member", rating=4.2, title="Verified offer stack saving", body="Used SBI card discount via SmartBuy comparison table and saved extra ₹1,500 compared to retail store quote.", verified_purchase=False, verified_interest=True, helpful_votes=9, reviewed_at=now - timedelta(days=1)))
        db.add(Review(product_id=prod.id, platform_code="tech_editorial", source_type="editorial", author_alias="SmartBuy Lab Note", rating=4.4, title="Editorial durability summary", body="Well-balanced specifications at current price point; check seasonal sale calendar before non-urgent upgrade.", verified_purchase=False, source_url=f"https://www.amazon.in", helpful_votes=6, reviewed_at=now - timedelta(days=5)))

    db.flush()

    # Ensure every existing product has at least one ProductIdentifier for Barcode/GTIN scans
    if db.query(ProductIdentifier).count() == 0:
        for p in db.query(Product).all():
            first_v = p.variants[0] if p.variants else None
            db.add(ProductIdentifier(product_id=p.id, variant_id=first_v.id if first_v else None, gtin=p.gtin or f"8900000{p.id:06d}", ean=p.gtin or f"8900000{p.id:06d}", model_number=p.model_number))
        db.flush()

    # 7. Seed multi-language regional video links + YouTube metadata where missing
    if db.query(ProductVideo).filter(ProductVideo.language != "en").count() == 0:
        sample_prods = db.query(Product).limit(5).all()
        for sp in sample_prods:
            q = sp.name.split("(")[0].strip().replace(" ", "+")
            db.add(
                ProductVideo(
                    product_id=sp.id,
                    title=f"{sp.name.split('(')[0].strip()} — Hindi Buying Guide & Hands-On",
                    creator="Technical Guruji (Link)",
                    source="YouTube",
                    video_type="buying_guide",
                    video_url=f"https://www.youtube.com/results?search_query={q}+hindi+review",
                    duration="10:15",
                    language="hi",
                    is_verified_source=True,
                    view_count=185000,
                    published_at="2026-09-12",
                )
            )
            db.add(
                ProductVideo(
                    product_id=sp.id,
                    title=f"{sp.name.split('(')[0].strip()} — Telugu Detailed Review",
                    creator="Prasad Tech in Telugu (Link)",
                    source="YouTube",
                    video_type="comparison",
                    video_url=f"https://www.youtube.com/results?search_query={q}+telugu+review",
                    duration="12:04",
                    language="te",
                    is_verified_source=True,
                    view_count=94000,
                    published_at="2026-10-03",
                )
            )
        db.flush()

    # 8. Seed Verified Customer Care & After-Sales Directory (Strictly obeying Section 6.6.1)
    if db.query(SupportContact).count() == 0:
        contacts = [
            ("national_helpline", "National Consumer Helpline (India Govt)", "nch-india", "toll_free", "1915", "Mon-Sat 8:00 AM - 8:00 PM", "https://consumerhelpline.gov.in/", "MANUALLY VERIFIED"),
            ("national_helpline", "National Consumer Helpline (India Govt)", "nch-india", "website", "https://consumerhelpline.gov.in/", "24x7 Online Grievance Portal", "https://consumerhelpline.gov.in/", "MANUALLY VERIFIED"),
            ("platform", "Amazon India", "amazon_in", "website", "https://www.amazon.in/gp/help/customer/display.html", "24x7 Customer Service", "https://www.amazon.in/gp/help/customer/display.html", "MANUALLY VERIFIED"),
            ("platform", "Amazon India", "amazon_in", "grievance", "https://www.amazon.in/gp/help/customer/display.html?nodeId=200127470", "Grievance Officer Desk", "https://www.amazon.in/gp/help/customer/display.html?nodeId=200127470", "MANUALLY VERIFIED"),
            ("platform", "Flipkart", "flipkart", "website", "https://www.flipkart.com/helpcentre", "24x7 Help Centre", "https://www.flipkart.com/helpcentre", "MANUALLY VERIFIED"),
            ("platform", "Flipkart", "flipkart", "grievance", "https://www.flipkart.com/pages/grievance-redressal-mechanism", "Grievance Redressal Portal", "https://www.flipkart.com/pages/grievance-redressal-mechanism", "MANUALLY VERIFIED"),
            ("platform", "Croma", "croma", "website", "https://www.croma.com/lp-contact-us", "9 AM - 9 PM IST", "https://www.croma.com/lp-contact-us", "MANUALLY VERIFIED"),
            ("platform", "Reliance Digital", "reliance_digital", "website", "https://www.reliancedigital.in/content/contactus", "9 AM - 9 PM IST", "https://www.reliancedigital.in/content/contactus", "MANUALLY VERIFIED"),
            ("brand", "Apple India", "apple", "website", "https://support.apple.com/en-in", "Mon-Sun 9 AM - 9 PM", "https://support.apple.com/en-in", "MANUALLY VERIFIED"),
            ("brand", "Samsung India", "samsung", "website", "https://www.samsung.com/in/support/", "24x7 Support Portal", "https://www.samsung.com/in/support/", "MANUALLY VERIFIED"),
            ("brand", "Lenovo India", "lenovo", "website", "https://support.lenovo.com/in/en", "Mon-Sat 10 AM - 7 PM", "https://support.lenovo.com/in/en", "MANUALLY VERIFIED"),
            ("brand", "Sony India", "sony", "website", "https://www.sony.co.in/electronics/support", "Mon-Sun 9 AM - 8 PM", "https://www.sony.co.in/electronics/support", "MANUALLY VERIFIED"),
            ("brand", "ASUS India", "asus", "website", "https://www.asus.com/in/support/", "Mon-Sat 9 AM - 6 PM", "https://www.asus.com/in/support/", "MANUALLY VERIFIED"),
            ("brand", "OnePlus India", "oneplus", "website", "https://service.oneplus.com/in", "Mon-Sun 9 AM - 9 PM", "https://service.oneplus.com/in", "MANUALLY VERIFIED"),
        ]
        for etype, ename, eslug, ctype, val, hrs, src, dstat in contacts:
            db.add(SupportContact(entity_type=etype, entity_name=ename, entity_slug=eslug, channel_type=ctype, value=val, working_hours=hrs, source_url=src, data_status=dstat, last_verified_at=now))

        policies = [
            ("amazon_in", "Amazon India", "https://www.amazon.in/gp/help/customer/display.html", "Typically 7-day replacement for electronics on verified defects.", "Open Your Orders -> Select Item -> Replace or Return within window with unboxing video/invoice.", "Cancel before dispatch from Your Orders for instant refund to original payment method.", "Grievance Officer (Amazon Seller Services)", "https://www.amazon.in/gp/help/customer/display.html?nodeId=200127470", "https://www.amazon.in/gp/help/customer/display.html"),
            ("flipkart", "Flipkart", "https://www.flipkart.com/helpcentre", "7-day brand service-center replacement policy applies to most smartphones and laptops; Open-Box Delivery verification applies.", "My Orders -> Need Help -> Return/Replace with technician visit verification.", "Instant cancellation supported prior to hub dispatch via My Orders.", "Grievance Officer (Flipkart Internet)", "https://www.flipkart.com/pages/grievance-redressal-mechanism", "https://www.flipkart.com/helpcentre"),
            ("samsung", "Samsung India", "https://www.samsung.com/in/support/warranty/", "1-year standard manufacturer warranty on India retail units with valid GST invoice.", "Visit authorized Samsung Service Centre with GST tax invoice and device serial/IMEI.", "Online orders can be cancelled prior to shipment from Samsung Shop My Orders.", "Samsung India Customer Care Desk", "https://www.samsung.com/in/support/email-the-ceo/", "https://www.samsung.com/in/support/"),
            ("apple", "Apple India", "https://checkcoverage.apple.com/in/en/", "1-year Apple Limited Warranty valid across Apple Authorized Service Providers in India.", "Book Genius Bar or AASP appointment via support.apple.com/en-in with serial number.", "Cancel unshipped Apple Store Online orders via order status page.", "Apple India Grievance Desk", "https://www.apple.com/in/contact/", "https://support.apple.com/en-in"),
        ]
        for slug, name, wurl, ret, rep, can, goff, gurl, surl in policies:
            db.add(SupportPolicy(entity_slug=slug, entity_name=name, warranty_check_url=wurl, return_policy_summary=ret, replacement_steps=rep, cancellation_steps=can, grievance_officer_name=goff, grievance_url=gurl, nch_url="https://consumerhelpline.gov.in/", source_url=surl, data_status="MANUALLY VERIFIED", last_verified_at=now))

        centers = [
            ("Samsung", "Hyderabad", "Telangana", "Madhapur / Punjagutta Official Locator Area", "https://www.samsung.com/in/support/service-center/", "https://www.samsung.com/in/support/service-center/"),
            ("Apple", "Bengaluru", "Karnataka", "Apple Hebbal / Authorized AASP Locator", "https://locate.apple.com/in/en/", "https://locate.apple.com/in/en/"),
            ("Lenovo", "Mumbai", "Maharashtra", "Official Lenovo India Service Locator", "https://support.lenovo.com/in/en/service-provider", "https://support.lenovo.com/in/en/service-provider"),
            ("Sony", "New Delhi", "Delhi", "Connaught Place / Official Sony Service Locator", "https://web.sony-asia.com/in/locale-selector/", "https://www.sony.co.in/electronics/support"),
        ]
        for bname, city, st, addr, lurl, surl in centers:
            db.add(ServiceCenter(brand_name=bname, city=city, state=st, address=addr, locator_url=lurl, source_url=surl, data_status="MANUALLY VERIFIED", last_verified_at=now))
        db.flush()

    # 9. Seed sample ProductMatch & PlatformFeedback for admin review queues
    if db.query(ProductMatch).count() == 0:
        prods = db.query(Product).order_by(Product.id).limit(4).all()
        if len(prods) >= 2:
            db.add(ProductMatch(source_product_id=prods[0].id, candidate_product_id=prods[1].id, matched_on="category_spec_similarity", confidence=0.62, status="pending"))
    if db.query(PlatformFeedback).count() == 0:
        demo_u = db.query(User).filter(User.email == "demo@smartbuy.ai").first()
        db.add(PlatformFeedback(user_id=demo_u.id if demo_u else None, ticket_code="SB-2026-0001", feedback_type="product_suggestion", rating=5, subject="Add more ergonomic study lamps", message="Please add LED study lamps with CRI>90 to Furniture & Study category.", status="in_review"))

    db.commit()
