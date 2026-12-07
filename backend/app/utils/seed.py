from datetime import datetime, timedelta, timezone
import math
import random
from sqlalchemy.orm import Session

from app.utils.seed_v2 import seed_v2_data
from app.core.security import hash_password
from app.models.models import (
    Brand,
    Category,
    Offer,
    Platform,
    PriceAlert,
    PriceHistory,
    Product,
    ProductListing,
    ProductSpecification,
    ProductVariant,
    ProductVideo,
    Review,
    SaleEvent,
    Seller,
    SystemSetting,
    User,
    UserProfile,
    Wishlist,
)


def seed_database(db: Session) -> None:
    if db.query(Platform).count() > 0:
        seed_extended_catalog(db)
        return

    now = datetime.now(timezone.utc)

    # 1. Users (Admin + Demo Shopper)
    admin = User(
        email="admin@smartbuy.ai",
        full_name="SmartBuy Admin",
        password_hash=hash_password("Admin@1234"),
        role="admin",
        preferred_language="en",
    )
    demo_user = User(
        email="demo@smartbuy.ai",
        full_name="Aarav Sharma",
        password_hash=hash_password("Demo@1234"),
        role="user",
        preferred_language="en",
    )
    db.add_all([admin, demo_user])
    db.flush()

    db.add(UserProfile(user_id=admin.id, persona="admin", preferred_cards=["HDFC", "ICICI"]))
    db.add(
        UserProfile(
            user_id=demo_user.id,
            persona="student",
            preferred_cards=["HDFC", "SBI", "ICICI"],
            preferred_platforms=["amazon_in", "flipkart"],
        )
    )
    db.add(Wishlist(user_id=demo_user.id, name="My SmartBuy Watchlist"))

    # 2. Platforms & Sellers
    platforms_data = [
        ("amazon_in", "Amazon India", "https://www.amazon.in", 91.0, 7),
        ("flipkart", "Flipkart", "https://www.flipkart.com", 88.0, 7),
        ("croma", "Croma", "https://www.croma.com", 90.0, 7),
        ("reliance_digital", "Reliance Digital", "https://www.reliancedigital.in", 89.0, 7),
    ]
    platforms = {}
    sellers = {}
    for code, name, url, rel, ret_days in platforms_data:
        p = Platform(
            code=code,
            name=name,
            base_url=url,
            connector_type="demo_adapter",
            reliability_score=rel,
            default_return_days=ret_days,
            last_sync_at=now,
            health_status="healthy",
        )
        db.add(p)
        db.flush()
        platforms[code] = p

        s = Seller(
            platform_id=p.id,
            name=f"{name} Official Retail",
            rating=4.5 if code != "flipkart" else 4.3,
            total_ratings=18500,
            is_authorized=True,
            fulfillment_type="Platform Fulfilled",
        )
        db.add(s)
        db.flush()
        sellers[code] = s

    # 3. Categories
    cats_data = [
        ("Laptops", "laptops", "Notebooks, ultrabooks, and AI/ML workstations", 4.5, 2200.0, 0.36),
        ("Smartphones", "smartphones", "5G smartphones across budget and flagship tiers", 3.0, 1200.0, 0.34),
        ("Headphones", "headphones", "ANC headphones and TWS earbuds", 3.0, 500.0, 0.25),
        ("Accessories", "accessories", "Mice, keyboards, chargers, and peripherals", 4.0, 200.0, 0.20),
        ("Smartwatches", "smartwatches", "Wearables and fitness trackers", 3.0, 400.0, 0.25),
        ("Tablets", "tablets", "Tablets and 2-in-1s for study and media", 4.0, 800.0, 0.35),
    ]
    cats = {}
    for name, slug, desc, life, maint, res in cats_data:
        c = Category(
            name=name,
            slug=slug,
            description=desc,
            typical_lifespan_years=life,
            avg_annual_maintenance_inr=maint,
            avg_resale_retention_pct=res,
        )
        db.add(c)
        db.flush()
        cats[slug] = c

    # 4. Brands
    brands_data = [
        ("Lenovo", 87.0),
        ("Apple", 94.0),
        ("ASUS", 85.0),
        ("Samsung", 90.0),
        ("OnePlus", 86.0),
        ("iQOO", 82.0),
        ("Sony", 91.0),
        ("Nothing", 81.0),
        ("Logitech", 89.0),
    ]
    brands = {}
    for bname, brel in brands_data:
        b = Brand(name=bname, reliability_score=brel, service_center_coverage="Pan-India")
        db.add(b)
        db.flush()
        brands[bname] = b

    # 5. Products Catalog (Demo India Market Dataset)
    catalog = [
        {
            "name": "Lenovo LOQ 15IAX9 Intel Core i5-12450HX RTX 4050 (16GB/512GB)",
            "slug": "lenovo-loq-15iax9-rtx4050",
            "model_number": "83GS003UIN",
            "gtin": "0197532998124",
            "brand": "Lenovo",
            "category": "laptops",
            "desc": "AI-tuned 15.6-inch FHD 144Hz laptop with RTX 4050 6GB GPU, ideal for CSE-AIML students, PyTorch, and engineering workloads.",
            "image": "https://images.unsplash.com/photo-1593642632559-0c6d3fc62b89?w=600&q=80",
            "power_watts": 135.0,
            "warranty_months": 12,
            "newer_announced": False,
            "variant": ("16GB RAM / 512GB SSD / Luna Grey", "LEN-LOQ-16-512", 95990.0),
            "specs": [
                ("Performance", "Processor", "Intel Core i5-12450HX (8 Cores)"),
                ("Performance", "GPU", "NVIDIA GeForce RTX 4050 6GB GDDR6"),
                ("Memory", "RAM", "16GB DDR5-4800"),
                ("Storage", "SSD", "512GB PCIe Gen4 NVMe"),
                ("Display", "Screen", "15.6\" FHD IPS 144Hz 100% sRGB"),
            ],
            "listings": [
                ("amazon_in", "B0D12LOQ4050", 72990.0, 95990.0, True, 0.0, 0.0, 1, 2, -0.09),
                ("flipkart", "COMG83GS003U", 74490.0, 95990.0, True, 0.0, 99.0, 2, 3, -0.06),
                ("croma", "CR301982", 75990.0, 95990.0, True, 0.0, 0.0, 1, 3, -0.04),
            ],
            "reviews": [
                ("Rohan V.", 5.0, "Great for AIML & CUDA", "Runs PyTorch and TensorFlow smoothly. Thermals stay under 78C on balanced mode.", True, 0),
                ("Sneha K.", 4.0, "Solid 100% sRGB display", "Battery lasts around 4 hours on coding tasks; charger is bulky but performance is top-notch.", True, 3),
                ("Karthik R.", 4.5, "Best under 75k", "Upgraded RAM to 32GB easily. Fan noise is audible under heavy GPU training.", True, 7),
                ("Vikram P.", 3.0, "Average battery backup", "Good GPU performance, though battery drains fast when unplugged.", True, 12),
            ],
        },
        {
            "name": "Apple MacBook Air 13 M3 (16GB/256GB)",
            "slug": "apple-macbook-air-13-m3",
            "model_number": "MC8K4HN/A",
            "gtin": "0195949112233",
            "brand": "Apple",
            "category": "laptops",
            "desc": "Fanless Apple M3 ultrabook with 18-hour battery life, Liquid Retina display, and 16GB unified memory.",
            "image": "https://images.unsplash.com/photo-1517336714731-489689fd1ca8?w=600&q=80",
            "power_watts": 30.0,
            "warranty_months": 12,
            "newer_announced": True,
            "newer_model_name": "MacBook Air M4",
            "variant": ("16GB Unified / 256GB SSD / Midnight", "APL-MBA-M3-16", 114900.0),
            "specs": [
                ("Performance", "Chip", "Apple M3 8-Core CPU / 8-Core GPU"),
                ("Memory", "RAM", "16GB Unified Memory"),
                ("Battery", "Backup", "Up to 18 hours"),
                ("Display", "Screen", "13.6\" Liquid Retina 500 nits"),
            ],
            "listings": [
                ("amazon_in", "B0CX23MBA16", 99990.0, 114900.0, True, 0.0, 0.0, 1, 2, 0.05),
                ("croma", "CR991201", 101900.0, 114900.0, True, 0.0, 0.0, 1, 2, 0.04),
                ("reliance_digital", "RD494352", 102900.0, 114900.0, True, 0.0, 0.0, 2, 4, 0.03),
            ],
            "reviews": [
                ("Ananya M.", 5.0, "Unmatched battery and build", "Easily lasts two full college days without charging. Silent and fast.", True, 1),
                ("Siddharth G.", 4.5, "Great for dev work", "Docker and VS Code run smoothly with 16GB RAM.", True, 5),
                ("Praveen T.", 4.0, "Ports are limited", "Only two Thunderbolt ports, so you will need a USB-C hub.", True, 9),
            ],
        },
        {
            "name": "ASUS Vivobook 16X Core i5-12500H RTX 2050 (16GB/512GB)",
            "slug": "asus-vivobook-16x-rtx2050",
            "model_number": "K3605ZF-MBN542WS",
            "gtin": "4711387123456",
            "brand": "ASUS",
            "category": "laptops",
            "desc": "16-inch creator and student laptop with 120Hz display, RTX 2050 GPU, and lightweight 1.8 kg chassis.",
            "image": "https://images.unsplash.com/photo-1588872657578-7efd1f1555ed?w=600&q=80",
            "power_watts": 90.0,
            "warranty_months": 12,
            "newer_announced": False,
            "variant": ("16GB RAM / 512GB SSD / Indie Black", "ASUS-VB16X-512", 79990.0),
            "specs": [
                ("Performance", "Processor", "Intel Core i5-12500H"),
                ("Performance", "GPU", "NVIDIA RTX 2050 4GB"),
                ("Display", "Screen", "16\" FHD+ 16:10 120Hz"),
            ],
            "listings": [
                ("amazon_in", "B0C9VB16X", 57990.0, 79990.0, True, 0.0, 0.0, 2, 3, -0.07),
                ("flipkart", "COMGVIVO16X", 59490.0, 79990.0, True, 0.0, 49.0, 2, 4, -0.05),
            ],
            "reviews": [
                ("Deepak N.", 4.5, "Great value 16-inch screen", "16:10 aspect ratio is awesome for coding and spreadsheets.", True, 2),
                ("Meera S.", 4.0, "Light for a 16-inch laptop", "Keyboard feels nice. Speakers are average.", True, 6),
            ],
        },
        {
            "name": "Samsung Galaxy S24 5G (8GB/256GB)",
            "slug": "samsung-galaxy-s24-5g",
            "model_number": "SM-S921BZKQINS",
            "gtin": "8806095341122",
            "brand": "Samsung",
            "category": "smartphones",
            "desc": "Compact flagship smartphone with 50MP OIS triple camera, 120Hz LTPO AMOLED, and 7 years of OS updates.",
            "image": "https://images.unsplash.com/photo-1610945415295-d9bbf067e59c?w=600&q=80",
            "power_watts": 25.0,
            "warranty_months": 12,
            "newer_announced": False,
            "variant": ("8GB RAM / 256GB / Onyx Black", "SAM-S24-256", 79999.0),
            "specs": [
                ("Camera", "Rear", "50MP OIS + 12MP Ultrawide + 10MP 3x Telephoto"),
                ("Display", "Screen", "6.2\" Dynamic AMOLED 2X 120Hz"),
                ("Battery", "Capacity", "4000 mAh"),
            ],
            "listings": [
                ("amazon_in", "B0CS5S24", 62999.0, 79999.0, True, 0.0, 0.0, 1, 2, -0.10),
                ("flipkart", "MOBS24256", 63499.0, 79999.0, True, 0.0, 99.0, 1, 2, -0.09),
                ("croma", "CR883210", 64999.0, 79999.0, True, 0.0, 0.0, 1, 3, -0.06),
            ],
            "reviews": [
                ("Arjun D.", 5.0, "Compact flagship perfection", "Camera portraits and 3x telephoto are crisp. Fits comfortably in one hand.", True, 1),
                ("Neha P.", 4.0, "Battery is decent, not huge", "Gets 6 hours SOT; charging is 25W so takes ~75 mins.", True, 4),
            ],
        },
        {
            "name": "OnePlus Nord 4 5G (8GB/256GB)",
            "slug": "oneplus-nord-4-5g",
            "model_number": "CPH2661",
            "gtin": "6921815627788",
            "brand": "OnePlus",
            "category": "smartphones",
            "desc": "Metal unibody 5G smartphone with Snapdragon 7+ Gen 3, 5500mAh battery, and 100W SUPERVOOC charging.",
            "image": "https://images.unsplash.com/photo-1598327105666-5b89351aff97?w=600&q=80",
            "power_watts": 100.0,
            "warranty_months": 12,
            "newer_announced": False,
            "variant": ("8GB RAM / 256GB / Mercurial Silver", "OP-NORD4-256", 32999.0),
            "specs": [
                ("Performance", "Chipset", "Snapdragon 7+ Gen 3"),
                ("Battery", "Capacity", "5500 mAh with 100W Fast Charging"),
                ("Camera", "Main", "50MP Sony LYT-600 OIS"),
            ],
            "listings": [
                ("amazon_in", "B0D8NORD4", 27999.0, 32999.0, True, 0.0, 0.0, 1, 2, -0.08),
                ("reliance_digital", "RD88412", 28999.0, 32999.0, True, 0.0, 0.0, 2, 3, -0.05),
            ],
            "reviews": [
                ("Harsha T.", 5.0, "Metal build + 5500mAh battery", "Charges 0 to 100% in under 30 minutes. Zero lag.", True, 1),
                ("Kiran B.", 4.0, "Good main camera", "Main sensor is sharp in daylight; ultrawide is just okay.", True, 5),
            ],
        },
        {
            "name": "iQOO Z9 5G (8GB/128GB)",
            "slug": "iqoo-z9-5g",
            "model_number": "I2302",
            "gtin": "6932211223344",
            "brand": "iQOO",
            "category": "smartphones",
            "desc": "Budget 5G performer under ₹20,000 with Dimensity 7200, Sony IMX882 OIS camera, and 5000mAh battery.",
            "image": "https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?w=600&q=80",
            "power_watts": 44.0,
            "warranty_months": 12,
            "newer_announced": False,
            "variant": ("8GB RAM / 128GB / Brushed Green", "IQOO-Z9-128", 24999.0),
            "specs": [
                ("Performance", "Chipset", "MediaTek Dimensity 7200"),
                ("Camera", "Main", "50MP Sony IMX882 OIS"),
                ("Battery", "Capacity", "5000 mAh"),
            ],
            "listings": [
                ("amazon_in", "B07WHQIQZ9", 18499.0, 24999.0, True, 0.0, 0.0, 1, 2, -0.09),
                ("flipkart", "MOBIQZ9128", 19999.0, 29999.0, False, 99.0, 49.0, 2, 4, 0.02),  # Inflated unverified MRP test case
            ],
            "reviews": [
                ("Suresh K.", 5.0, "Best camera under 20k", "Sony IMX882 with OIS takes steady night shots.", True, 2),
                ("User1", 5.0, "Nice product", "Good product", False, 1),
                ("User2", 5.0, "Best product", "Nice product", False, 1),
                ("User3", 1.0, "Bloatware", "Too many preinstalled apps.", True, 1),
            ],
        },
        {
            "name": "Sony WH-1000XM5 Wireless ANC Headphones",
            "slug": "sony-wh-1000xm5",
            "model_number": "WH1000XM5/B",
            "gtin": "4548736132566",
            "brand": "Sony",
            "category": "headphones",
            "desc": "Industry-leading active noise cancellation headphones with 30-hour battery life and multipoint Bluetooth.",
            "image": "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=600&q=80",
            "power_watts": 5.0,
            "warranty_months": 12,
            "newer_announced": False,
            "variant": ("Black / Over-Ear ANC", "SONY-XM5-BLK", 34990.0),
            "specs": [
                ("Audio", "ANC", "8-Mic Auto NC Optimizer"),
                ("Battery", "Playback", "30 Hours with ANC"),
            ],
            "listings": [
                ("amazon_in", "B09XS7JWHH", 25990.0, 34990.0, True, 0.0, 0.0, 1, 2, -0.08),
                ("croma", "CR774122", 26990.0, 34990.0, True, 0.0, 0.0, 1, 3, -0.05),
            ],
            "reviews": [
                ("Ritu A.", 5.0, "Silence on flights", "ANC blocks cabin noise remarkably well. Super comfortable.", True, 3),
                ("Manav J.", 4.5, "Great mic quality", "Clear calls even in noisy cafes. Wish it folded flat.", True, 8),
            ],
        },
        {
            "name": "Nothing Ear (a) Wireless ANC Earbuds",
            "slug": "nothing-ear-a",
            "model_number": "B162",
            "gtin": "6974434220987",
            "brand": "Nothing",
            "category": "headphones",
            "desc": "45dB Active Noise Cancellation TWS earbuds with LDAC Hi-Res audio and 42.5-hour total playback.",
            "image": "https://images.unsplash.com/photo-1590658268037-6bf12165a8df?w=600&q=80",
            "power_watts": 3.0,
            "warranty_months": 12,
            "newer_announced": False,
            "variant": ("Yellow / TWS", "NTH-EARA-YLW", 7999.0),
            "specs": [
                ("Audio", "ANC", "45dB Smart ANC"),
                ("Battery", "Case + Buds", "42.5 Hours"),
            ],
            "listings": [
                ("flipkart", "ACCEARA", 5999.0, 7999.0, True, 0.0, 29.0, 1, 2, -0.10),
                ("amazon_in", "B0D2EARA", 6299.0, 7999.0, True, 0.0, 0.0, 1, 2, -0.06),
            ],
            "reviews": [
                ("Tanvi R.", 4.5, "Punchy bass & great ANC", "Best TWS under 6k during sale.", True, 2),
            ],
        },
        {
            "name": "Logitech MX Master 3S Wireless Performance Mouse",
            "slug": "logitech-mx-master-3s",
            "model_number": "910-006561",
            "gtin": "0097855175120",
            "brand": "Logitech",
            "category": "accessories",
            "desc": "8000 DPI ergonomic productivity mouse with MagSpeed electromagnetic scroll wheel and quiet clicks.",
            "image": "https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?w=600&q=80",
            "power_watts": 2.0,
            "warranty_months": 12,
            "newer_announced": False,
            "variant": ("Graphite / USB-C", "LOGI-MX3S-GRP", 10995.0),
            "specs": [
                ("Sensor", "DPI", "8000 DPI Darkfield"),
                ("Connectivity", "Multi-device", "3 devices via Bluetooth / Logi Bolt"),
            ],
            "listings": [
                ("amazon_in", "B09HM94VDS", 8495.0, 10995.0, True, 0.0, 0.0, 1, 2, -0.05),
                ("flipkart", "ACCMX3S", 8799.0, 10995.0, True, 0.0, 0.0, 2, 3, -0.02),
            ],
            "reviews": [
                ("Aditya S.", 5.0, "Developer essential", "Horizontal scroll wheel and quiet clicks are a game changer.", True, 4),
            ],
        },
        {
            "name": "Samsung Galaxy Tab S9 FE (6GB/128GB Wi-Fi)",
            "slug": "samsung-galaxy-tab-s9-fe",
            "model_number": "SM-X510NZAAINU",
            "gtin": "8806095199123",
            "brand": "Samsung",
            "category": "tablets",
            "desc": "10.9-inch 90Hz tablet with S Pen included in box, IP68 water resistance, and 8000mAh battery.",
            "image": "https://images.unsplash.com/photo-1544244015-0df4b3ffc6b0?w=600&q=80",
            "power_watts": 15.0,
            "warranty_months": 12,
            "newer_announced": False,
            "variant": ("6GB / 128GB / Gray + S Pen", "SAM-TABS9FE-128", 44999.0),
            "specs": [
                ("Display", "Screen", "10.9\" 90Hz LCD"),
                ("Accessories", "Stylus", "S Pen Included"),
            ],
            "listings": [
                ("amazon_in", "B0CHZ3TABS9", 31999.0, 44999.0, True, 0.0, 0.0, 1, 2, -0.09),
                ("flipkart", "TABGS9FE", 32999.0, 44999.0, True, 0.0, 49.0, 2, 3, -0.06),
            ],
            "reviews": [
                ("Pooja K.", 4.5, "Best note-taking tablet", "S Pen latency is minimal. Great for PDFs and lectures.", True, 3),
            ],
        },
    ]

    rng = random.Random(42)
    first_product_id = None

    for item in catalog:
        prod = Product(
            name=item["name"],
            slug=item["slug"],
            model_number=item["model_number"],
            gtin=item["gtin"],
            brand_id=brands[item["brand"]].id,
            category_id=cats[item["category"]].id,
            short_description=item["desc"],
            image_url=item["image"],
            image_source="Unsplash / Demo Catalog",
            power_watts=item["power_watts"],
            warranty_months=item["warranty_months"],
            newer_model_announced=item["newer_announced"],
            newer_model_name=item.get("newer_model_name"),
        )
        db.add(prod)
        db.flush()
        if first_product_id is None:
            first_product_id = prod.id

        for grp, k, v in item["specs"]:
            db.add(ProductSpecification(product_id=prod.id, spec_group=grp, spec_key=k, spec_value=v))

        vname, sku, vmrp = item["variant"]
        variant = ProductVariant(product_id=prod.id, variant_name=vname, sku=sku, verified_mrp=vmrp, is_default=True)
        db.add(variant)
        db.flush()

        for plat_code, ext_id, cur_price, mrp, mrp_ver, del_chg, plat_fee, dmin, dmax, drift in item["listings"]:
            plat = platforms[plat_code]
            listing = ProductListing(
                variant_id=variant.id,
                platform_id=plat.id,
                seller_id=sellers[plat_code].id,
                external_id=ext_id,
                product_url=f"{plat.base_url}/dp/{ext_id}",
                current_price=cur_price,
                mrp=mrp,
                mrp_verified=mrp_ver,
                delivery_charge=del_chg,
                platform_fee=plat_fee,
                delivery_days_min=dmin,
                delivery_days_max=dmax,
                in_stock=True,
                return_policy_days=plat.default_return_days,
                data_source_mode="demo",
                last_checked_at=now,
            )
            db.add(listing)
            db.flush()

            # 120-day realistic price history
            base_avg = cur_price / (1.0 + drift)
            for day_back in range(120, 0, -2):
                dt = now - timedelta(days=day_back)
                wave = math.sin(day_back / 11.0) * 0.045 + rng.uniform(-0.02, 0.025)
                hist_price = round(base_avg * (1.0 + wave), -1)
                db.add(PriceHistory(listing_id=listing.id, price=hist_price, mrp=mrp, recorded_at=dt, source="demo_historical"))
            db.add(PriceHistory(listing_id=listing.id, price=cur_price, mrp=mrp, recorded_at=now, source="demo_historical"))

            # Offers per listing
            if plat_code in ("amazon_in", "flipkart"):
                bank = "HDFC" if plat_code == "amazon_in" else "ICICI"
                db.add(
                    Offer(
                        listing_id=listing.id,
                        title=f"{bank} Credit Card Instant 10% Discount (up to ₹2,000)",
                        offer_type="bank_discount",
                        bank_name=bank,
                        discount_type="percentage",
                        discount_value=10.0,
                        max_discount=2000.0,
                        min_order_value=5000.0,
                        stacking_group="bank",
                        is_verified=True,
                        terms_summary=f"Valid on {bank} Credit Cards. Cannot combine with other bank offers.",
                    )
                )
                db.add(
                    Offer(
                        listing_id=listing.id,
                        title="SBI Card ₹1,250 Flat Instant Discount",
                        offer_type="bank_discount",
                        bank_name="SBI",
                        discount_type="flat",
                        discount_value=1250.0,
                        min_order_value=15000.0,
                        stacking_group="bank",
                        is_verified=True,
                        terms_summary="Valid on SBI Credit Cards.",
                    )
                )
                db.add(
                    Offer(
                        listing_id=listing.id,
                        title="SmartBuy Partner Coupon ₹500 Off",
                        offer_type="coupon",
                        discount_type="flat",
                        discount_value=500.0,
                        min_order_value=4000.0,
                        stacking_group="coupon",
                        is_verified=True,
                        terms_summary="Stackable with eligible bank card discounts.",
                    )
                )

        for author, rating, title, body, verified, days_ago in item["reviews"]:
            db.add(
                Review(
                    product_id=prod.id,
                    platform_code="amazon_in",
                    author_alias=author,
                    rating=rating,
                    title=title,
                    body=body,
                    verified_purchase=verified,
                    helpful_votes=rng.randint(2, 48),
                    reviewed_at=now - timedelta(days=days_ago),
                )
            )

    # 6. Indian Sale Events Calendar
    sale_events = [
        SaleEvent(
            name="Amazon Great Indian Festival",
            platform_code="amazon_in",
            typical_month="October",
            is_date_verified=False,
            focus_categories=["laptops", "smartphones", "headphones"],
            historical_trend_note="Historically offers 10-18% bank + deal discounts on laptops and smartphones.",
        ),
        SaleEvent(
            name="Flipkart Big Billion Days",
            platform_code="flipkart",
            typical_month="October",
            is_date_verified=False,
            focus_categories=["smartphones", "laptops", "tablets"],
            historical_trend_note="Historically strong discounts on Android smartphones and student laptops.",
        ),
        SaleEvent(
            name="Republic Day Sale",
            platform_code="amazon_in",
            typical_month="January",
            is_date_verified=False,
            focus_categories=["laptops", "smartphones", "accessories"],
            historical_trend_note="Mid-tier electronics typically see 8-12% reductions.",
        ),
        SaleEvent(
            name="Independence Day / Freedom Sale",
            platform_code="flipkart",
            typical_month="August",
            is_date_verified=False,
            focus_categories=["smartphones", "headphones", "smartwatches"],
            historical_trend_note="Audio and mid-range smartphones often hit seasonal lows.",
        ),
        SaleEvent(
            name="Diwali Festive Tech Sale",
            platform_code="croma",
            typical_month="November",
            is_date_verified=False,
            focus_categories=["laptops", "smartphones", "tablets"],
            historical_trend_note="Offline + online Croma & Reliance Digital bank cashback events.",
        ),
    ]
    db.add_all(sale_events)

    # Sample alert for demo user
    if first_product_id:
        db.add(
            PriceAlert(
                user_id=demo_user.id,
                product_id=first_product_id,
                condition_type="below_target",
                target_price=70000.0,
                channels=["in_app"],
                is_active=True,
            )
        )

    db.commit()
    seed_extended_catalog(db)


def seed_extended_catalog(db: Session) -> None:
    """Idempotently ensure all 12 categories, extended products, videos, and default scoring weights exist."""
    now = datetime.now(timezone.utc)
    rng = random.Random(101)

    if not db.query(SystemSetting).filter(SystemSetting.key == "smartbuy_weights").first():
        db.add(
            SystemSetting(
                key="smartbuy_weights",
                value_json={
                    "price_competitiveness": 0.30,
                    "review_trust": 0.25,
                    "delivery_speed": 0.15,
                    "seller_reliability": 0.15,
                    "warranty_returns": 0.15,
                },
            )
        )

    extra_cats = [
        ("Televisions", "televisions", "4K OLED, QLED, and Smart TVs", 6.0, 2500.0, 0.30),
        ("Cameras", "cameras", "Mirrorless, DSLR, and action cameras", 6.0, 1800.0, 0.45),
        ("Monitors", "monitors", "Gaming, 4K creator, and ultrawide monitors", 5.0, 800.0, 0.32),
        ("Home Appliances", "home-appliances", "Washing machines, ACs, refrigerators, and purifiers", 8.0, 2800.0, 0.28),
        ("Gaming Products", "gaming", "Consoles, controllers, and gaming gear", 5.0, 1000.0, 0.40),
        ("Networking Devices", "networking", "Wi-Fi 6/6E routers and mesh systems", 5.0, 300.0, 0.22),
    ]
    for name, slug, desc, life, maint, res in extra_cats:
        if not db.query(Category).filter(Category.slug == slug).first():
            db.add(
                Category(
                    name=name,
                    slug=slug,
                    description=desc,
                    typical_lifespan_years=life,
                    avg_annual_maintenance_inr=maint,
                    avg_resale_retention_pct=res,
                )
            )
    db.flush()

    for bname, brel in [("LG", 89.0), ("TP-Link", 84.0)]:
        if not db.query(Brand).filter(Brand.name == bname).first():
            db.add(Brand(name=bname, reliability_score=brel, service_center_coverage="Pan-India"))
    db.flush()

    platforms = {p.code: p for p in db.query(Platform).all()}
    sellers = {s.platform_id: s for s in db.query(Seller).all()}

    extra_products = [
        {
            "name": "LG C4 55-inch 4K Evo Smart OLED TV",
            "slug": "lg-c4-55-oled-tv",
            "model_number": "OLED55C46LA",
            "gtin": "8806098991100",
            "brand": "LG",
            "category": "televisions",
            "desc": "55-inch 144Hz 4K OLED Evo panel with Dolby Vision, webOS 24, and 4x HDMI 2.1 ports.",
            "image": "https://images.unsplash.com/photo-1593359677879-a4bb92f829d1?w=600&q=80",
            "power_watts": 150.0,
            "variant": ("55-inch / 4K OLED Evo", "LG-C4-55", 169990.0),
            "specs": [("Display", "Panel", "4K OLED Evo 144Hz"), ("Audio", "Speakers", "40W Dolby Atmos")],
            "listings": [("amazon_in", "B0D2LGC455", 124990.0, 169990.0, -0.08), ("croma", "CR55C4LG", 126990.0, 169990.0, -0.05)],
        },
        {
            "name": "Sony Alpha ILCE-6400L 24.2MP Mirrorless Camera (16-50mm Lens)",
            "slug": "sony-alpha-a6400-camera",
            "model_number": "ILCE-6400L",
            "gtin": "4548736092211",
            "brand": "Sony",
            "category": "cameras",
            "desc": "APS-C 24.2MP mirrorless camera with Real-Time Eye AF, 4K HDR video, and 180-degree flip screen.",
            "image": "https://images.unsplash.com/photo-1516035069371-29a1b244cc32?w=600&q=80",
            "power_watts": 12.0,
            "variant": ("Body + 16-50mm Kit Lens", "SONY-A6400L", 85990.0),
            "specs": [("Sensor", "Resolution", "24.2MP Exmor CMOS"), ("Autofocus", "Points", "425-point Fast Hybrid AF")],
            "listings": [("amazon_in", "B07MWDP1VD", 74990.0, 85990.0, -0.06), ("reliance_digital", "RD6400L", 76490.0, 85990.0, -0.04)],
        },
        {
            "name": "LG UltraGear 27GS75Q 27-inch QHD 180Hz IPS Gaming Monitor",
            "slug": "lg-ultragear-27gs75q-monitor",
            "model_number": "27GS75Q-B",
            "gtin": "8806096123450",
            "brand": "LG",
            "category": "monitors",
            "desc": "27-inch 2560x1440 QHD 1ms GtG IPS monitor with 180Hz refresh rate and NVIDIA G-Sync compatibility.",
            "image": "https://images.unsplash.com/photo-1527443224154-c4a3942d3acf?w=600&q=80",
            "power_watts": 35.0,
            "variant": ("27-inch QHD 180Hz", "LG-27GS75Q", 29999.0),
            "specs": [("Display", "Resolution", "2560x1440 QHD IPS"), ("Refresh", "Rate", "180Hz / 1ms GtG")],
            "listings": [("amazon_in", "B0D4LG27Q", 20499.0, 29999.0, -0.09), ("flipkart", "MON27GS75Q", 21499.0, 29999.0, -0.05)],
        },
        {
            "name": "LG 7 Kg 5-Star AI Direct Drive Front Load Washing Machine",
            "slug": "lg-7kg-ai-dd-washer",
            "model_number": "FHM1207SDM",
            "gtin": "8806091774411",
            "brand": "LG",
            "category": "home-appliances",
            "desc": "7 Kg 5-Star inverter front-load washer with Steam hygiene and AI fabric protection.",
            "image": "https://images.unsplash.com/photo-1626806787461-102c1bfaaea1?w=600&q=80",
            "power_watts": 450.0,
            "variant": ("7 Kg / Middle Black", "LG-FHM1207", 43990.0),
            "specs": [("Capacity", "Load", "7 Kg Front Load"), ("Efficiency", "Rating", "5 Star Inverter Direct Drive")],
            "listings": [("amazon_in", "B091LGFHM", 28990.0, 43990.0, -0.08), ("croma", "CR7KGLG", 29490.0, 43990.0, -0.06)],
        },
        {
            "name": "Sony PlayStation 5 Slim Console (1TB Disc Edition)",
            "slug": "sony-ps5-slim-disc",
            "model_number": "CFI-2008A01",
            "gtin": "0711719577126",
            "brand": "Sony",
            "category": "gaming",
            "desc": "PS5 Slim 1TB Ultra-High Speed SSD console with DualSense wireless controller and 4K 120fps support.",
            "image": "https://images.unsplash.com/photo-1606813907291-d86efa9b94db?w=600&q=80",
            "power_watts": 200.0,
            "variant": ("1TB SSD / Disc Edition", "SONY-PS5-SLIM", 54990.0),
            "specs": [("Storage", "SSD", "1TB Custom NVMe"), ("Output", "Video", "4K up to 120Hz")],
            "listings": [("amazon_in", "B0CY5PS5", 49990.0, 54990.0, -0.07), ("flipkart", "GAMPS5SLIM", 50990.0, 54990.0, -0.05)],
        },
        {
            "name": "TP-Link Archer AX53 AX3000 Dual-Band Wi-Fi 6 Router",
            "slug": "tplink-archer-ax53-wifi6",
            "model_number": "Archer AX53",
            "gtin": "4897098687550",
            "brand": "TP-Link",
            "category": "networking",
            "desc": "Gigabit Wi-Fi 6 router delivering up to 3 Gbps speeds with OFDMA, MU-MIMO, and HomeShield security.",
            "image": "https://images.unsplash.com/photo-1544197150-b99a580bb7a8?w=600&q=80",
            "power_watts": 12.0,
            "variant": ("AX3000 Dual-Band", "TPL-AX53", 6999.0),
            "specs": [("Speed", "Wi-Fi 6", "2402 Mbps (5GHz) + 574 Mbps (2.4GHz)"), ("Ports", "Ethernet", "1x Gigabit WAN + 4x Gigabit LAN")],
            "listings": [("amazon_in", "B09B3AX53", 3999.0, 6999.0, -0.08), ("flipkart", "NETAX53", 4199.0, 6999.0, -0.05)],
        },
        {
            "name": "Apple Watch Series 10 GPS 46mm Aluminium",
            "slug": "apple-watch-series-10-46mm",
            "model_number": "MWWQ3HN/A",
            "gtin": "0195949556611",
            "brand": "Apple",
            "category": "smartwatches",
            "desc": "Thinnest Apple Watch with wide-angle OLED display, sleep apnea notifications, and fast 30-minute charging.",
            "image": "https://images.unsplash.com/photo-1546868871-7041f2a55e12?w=600&q=80",
            "power_watts": 5.0,
            "variant": ("46mm GPS / Jet Black", "APL-AWS10-46", 49900.0),
            "specs": [("Display", "OLED", "Wide-angle Always-On Retina"), ("Health", "Sensors", "ECG + Blood Oxygen + Temp")],
            "listings": [("amazon_in", "B0DGJAW10", 45900.0, 49900.0, -0.05), ("croma", "CR46AWS10", 46900.0, 49900.0, -0.03)],
        },
    ]

    for item in extra_products:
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
        for grp, k, v in item["specs"]:
            db.add(ProductSpecification(product_id=prod.id, spec_group=grp, spec_key=k, spec_value=v))
        vname, sku, vmrp = item["variant"]
        var = ProductVariant(product_id=prod.id, variant_name=vname, sku=sku, verified_mrp=vmrp, is_default=True)
        db.add(var)
        db.flush()
        for pcode, ext_id, cur_p, mrp, drift in item["listings"]:
            plat = platforms.get(pcode)
            if not plat:
                continue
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
            for day_back in range(90, 0, -2):
                dt = now - timedelta(days=day_back)
                wave = math.sin(day_back / 10.0) * 0.04 + rng.uniform(-0.02, 0.02)
                db.add(PriceHistory(listing_id=listing.id, price=round(base_avg * (1.0 + wave), -1), mrp=mrp, recorded_at=dt, source="demo_historical"))
            db.add(PriceHistory(listing_id=listing.id, price=cur_p, mrp=mrp, recorded_at=now, source="demo_historical"))
        db.add(Review(product_id=prod.id, platform_code="amazon_in", author_alias="Verified Buyer", rating=4.5, title="Solid performance", body="Works well as advertised with genuine Indian warranty.", verified_purchase=True, helpful_votes=12, reviewed_at=now - timedelta(days=4)))

    db.flush()

    if db.query(ProductVideo).count() == 0:
        prods = db.query(Product).limit(8).all()
        video_templates = [
            ("In-Depth Review & Benchmarks", "TechWiser India", "expert_review", "14:22"),
            ("Unboxing & First Impressions (India Retail Unit)", "Beebom", "unboxing", "09:45"),
            ("60-Day Long-Term Usage & Buying Guide", "Gyan Therapy", "long_term", "11:18"),
        ]
        for prod in prods:
            for vtitle, creator, vtype, dur in video_templates[:2]:
                q = prod.name.split("(")[0].strip().replace(" ", "+")
                db.add(
                    ProductVideo(
                        product_id=prod.id,
                        title=f"{prod.name.split('(')[0].strip()} — {vtitle}",
                        creator=creator,
                        source="YouTube",
                        video_type=vtype,
                        video_url=f"https://www.youtube.com/results?search_query={q}+{vtype.replace('_', '+')}",
                        duration=dur,
                        language="en",
                        is_verified_source=True,
                    )
                )

    db.commit()
    seed_v2_data(db)
