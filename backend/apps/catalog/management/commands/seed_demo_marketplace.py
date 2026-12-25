"""Scale seeder: uv run python manage.py seed_demo_marketplace --products 1000 --orders 120."""

import random
import time
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandParser

from apps.accounts.application.dto import RegisterCustomerCommand
from apps.accounts.container import AccountsContainer
from apps.accounts.domain.value_objects import UserRole
from apps.cart.application.dto import UpsertCartItemCommand
from apps.cart.container import CartContainer
from apps.catalog.application.dto import CreateCategoryCommand
from apps.catalog.container import CatalogContainer
from apps.catalog.domain.repositories import BulkProductSpec, NewSkuSpec
from apps.catalog.domain.value_objects import ProductStatus
from apps.orders.application.dto import AdvanceFulfillmentCommand, PlaceOrderCommand
from apps.orders.container import OrdersContainer
from apps.orders.domain.value_objects import FulfillmentStatus
from apps.payments.application.dto import (
    ProcessMockPaymentCommand,
    RefundOrderPaymentCommand,
)
from apps.payments.container import PaymentsContainer
from apps.payments.domain.value_objects import MockPaymentOutcome
from apps.vendors.application.dto import ApplyForVendorCommand, ReviewVendorStoreCommand
from apps.vendors.container import VendorsContainer
from apps.vendors.domain.value_objects import VendorReviewAction

DEMO_PASSWORD = "Password123!"

CATEGORY_DEFS: tuple[tuple[str, str], ...] = (
    ("Audio & Hi-Fi", "Planar headphones, IEMs, studio monitors, and desktop DAC/amps"),
    ("Mechanical Keyboards", "Custom hot-swap boards, switches, and PBT keycap sets"),
    ("Monitors & Displays", "4K OLED, ultrawide productivity, and portable USB-C displays"),
    ("Ergonomic Desk Gear", "Standing desk frames, monitor arms, and task lighting"),
    ("Cameras & Optics", "Mirrorless bodies, prime lenses, and capture cards"),
    ("Smart Home & IoT", "Matter hubs, air quality sensors, and smart dimmers"),
    ("Gaming Peripherals", "Lightweight wireless mice, glass pads, and controllers"),
    ("Creator Microphones", "XLR dynamic mics, audio interfaces, and boom arms"),
)

APPROVED_STORES: tuple[tuple[str, str], ...] = (
    ("Bangkok Audio Lab", "Audiophile headphones, planar drivers, and balanced DACs"),
    ("Chiang Mai Desk Craft", "Solid walnut desk setups and custom mechanical keyboards"),
    ("Siam Display Studio", "Calibrated OLED and high-refresh creator monitors"),
    ("Sukhumvit Camera House", "Mirrorless optics, cinema rigs, and studio lighting"),
    ("Silom Ergo Workspace", "Ergonomic arms, split keyboards, and posture gear"),
    ("Phuket Smart Living", "Home automation hubs, Matter sensors, and Wi-Fi 7 mesh"),
    ("Thonglor Esports Gear", "Tournament-grade ultralight mice and Hall-effect boards"),
    ("Ari Podcast Supply", "Broadcast microphones, preamps, and acoustic panels"),
    ("Rama IX Tech Depot", "Thunderbolt docks, NVMe enclosures, and GaN chargers"),
    ("Nimman Creator Co", "Portable field recorders and travel creator accessories"),
)

PENDING_STORES: tuple[tuple[str, str], ...] = (
    ("Pattaya VR Arcade Supply", "VR headsets, haptic straps, and optical cables"),
    ("Khon Kaen Maker Foundry", "3D-printed macro pads and custom rotary encoders"),
)

ADJECTIVES = (
    "Studio",
    "Pro",
    "Ultra",
    "Precision",
    "Reference",
    "Artisan",
    "Compact",
    "Flagship",
    "Carbon",
    " Titanium",
)
NOUNS_BY_CAT = (
    ("Planar Headphones", "Balanced DAC", "Tube Preamp", "In-Ear Monitor"),
    ("75% Keyboard", "65% Alu Board", "Tactile Switch Pack", "PBT Keycap Set"),
    ("27-inch OLED Monitor", "34-inch Ultrawide", "16-inch Portable OLED", "5K Creator Display"),
    ("Dual Monitor Arm", "LED Desk Bar", "Walnut Wrist Rest", " standing Desk Controller"),
    ("35mm Prime Lens", "4K HDMI Capture", "V-Mount Battery", "Key Light Air"),
    ("Matter Thread Hub", "CO2 Air Monitor", "Smart Presence Sensor", "Zigbee Dimmer"),
    ("49g Wireless Mouse", "Tempered Glass Pad", "8K Polling Dongle", "Hall-Effect Gamepad"),
    ("XLR Dynamic Mic", "USB-C Audio Interface", "Low-Profile Boom Arm", "Cloudlifter Preamp"),
)
COLORS = ("Matte Black", "Space Silver", "Midnight Navy", "Arctic White", " Champagne Gold")
EDITIONS = ("Standard", "Pro Bundle", "Creator Kit")


class Command(BaseCommand):
    """Seeds a realistic 1,000-product multi-vendor marketplace dataset."""

    help = "Populate PostgreSQL 18 with 1,000 products, ~2,500 JSONB SKUs, and 120 orders."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--products",
            type=int,
            default=1000,
            help="Total products to seed (default: 1000).",
        )
        parser.add_argument(
            "--orders",
            type=int,
            default=120,
            help="Total multi-vendor orders to seed (default: 120).",
        )
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Flush existing marketplace data before seeding.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        target_products = max(10, int(options["products"]))
        target_orders = max(4, int(options["orders"]))
        do_reset = bool(options["reset"])

        existing_counts = CatalogContainer.get_platform_catalog_counts_query().execute()
        existing_total = (
            existing_counts.active_products
            + existing_counts.draft_products
            + existing_counts.archived_products
        )
        if existing_total >= target_products and not do_reset:
            self.stdout.write(
                self.style.WARNING(
                    f"Database already has {existing_total} products. "
                    "Pass --reset to wipe and re-seed."
                )
            )
            return

        t0 = time.perf_counter()
        if do_reset or existing_total > 0:
            call_command("flush", "--no-input")
            cache.clear()

        rng = random.Random(20261223)

        # 1. Create Admin, Staff, 10 Approved Sellers, 2 Pending Applicants, and 4 Buyers
        register_uc = AccountsContainer.register_customer_use_case()

        admin_session = register_uc.execute(
            RegisterCustomerCommand(
                email="admin@marketplace.local",
                full_name="Platform Admin",
                password=DEMO_PASSWORD,
                email_verified=True,
            )
        )
        AccountsContainer.assign_platform_role(
            user_id=admin_session.user.id,
            role=UserRole.ADMIN,
        )

        staff_session = register_uc.execute(
            RegisterCustomerCommand(
                email="staff@marketplace.local",
                full_name="Support Moderator",
                password=DEMO_PASSWORD,
                email_verified=True,
            )
        )
        AccountsContainer.assign_platform_role(
            user_id=staff_session.user.id,
            role=UserRole.STAFF,
        )

        apply_vendor_uc = VendorsContainer.apply_for_vendor_use_case()
        review_vendor_uc = VendorsContainer.review_vendor_store_use_case()

        approved_store_ids: list[UUID] = []
        owner_by_store: dict[UUID, UUID] = {}

        for idx, (store_name, desc) in enumerate(APPROVED_STORES, start=1):
            seller_sess = register_uc.execute(
                RegisterCustomerCommand(
                    email=f"seller{idx}@marketplace.local",
                    full_name=f"Seller {idx} ({store_name})",
                    password=DEMO_PASSWORD,
                    email_verified=True,
                )
            )
            applied = apply_vendor_uc.execute(
                ApplyForVendorCommand(
                    owner_user_id=seller_sess.user.id,
                    store_name=store_name,
                    slug=None,
                    description=desc,
                )
            )
            approved = review_vendor_uc.execute(
                ReviewVendorStoreCommand(
                    store_id=applied.id,
                    action=VendorReviewAction.APPROVE,
                )
            )
            approved_store_ids.append(approved.id)
            owner_by_store[approved.id] = seller_sess.user.id

        for idx, (store_name, desc) in enumerate(PENDING_STORES, start=1):
            pending_sess = register_uc.execute(
                RegisterCustomerCommand(
                    email=f"pending{idx}@marketplace.local",
                    full_name=f"Applicant {idx}",
                    password=DEMO_PASSWORD,
                    email_verified=True,
                )
            )
            apply_vendor_uc.execute(
                ApplyForVendorCommand(
                    owner_user_id=pending_sess.user.id,
                    store_name=store_name,
                    slug=None,
                    description=desc,
                )
            )

        buyer_ids: list[UUID] = []
        for idx in range(1, 5):
            b_sess = register_uc.execute(
                RegisterCustomerCommand(
                    email=f"buyer{idx}@marketplace.local",
                    full_name=f"Nattapong Buyer {idx}",
                    password=DEMO_PASSWORD,
                    email_verified=True,
                )
            )
            buyer_ids.append(b_sess.user.id)

        # 2. Seed 8 Categories
        create_cat_uc = CatalogContainer.create_category_use_case()
        category_ids: list[UUID] = []
        for cat_name, cat_desc in CATEGORY_DEFS:
            cat = create_cat_uc.execute(
                CreateCategoryCommand(name=cat_name, slug=None, description=cat_desc)
            )
            category_ids.append(cat.id)

        # 3. Build & Bulk-Seed 1,000 Products + ~2,500 JSONB SKUs + Initial Stock
        product_specs: list[BulkProductSpec] = []
        initial_qty_by_code: dict[str, int] = {}

        for p_idx in range(1, target_products + 1):
            cat_pos = (p_idx - 1) % len(category_ids)
            cat_id = category_ids[cat_pos]
            store_id = approved_store_ids[(p_idx - 1) % len(approved_store_ids)]
            adj = ADJECTIVES[(p_idx - 1) % len(ADJECTIVES)].strip()
            noun_pool = NOUNS_BY_CAT[cat_pos]
            noun = noun_pool[(p_idx // len(category_ids)) % len(noun_pool)].strip()

            prod_name = f"{adj} {noun} Series {p_idx:04d}"
            noun_slug = noun.lower().replace(" ", "-").replace("%", "pct")
            prod_slug = f"{adj.lower()}-{noun_slug}-{p_idx:04d}"

            # 96% active, 2.5% draft, 1.5% archived
            if p_idx % 67 == 0:
                p_status = ProductStatus.ARCHIVED
            elif p_idx % 40 == 0:
                p_status = ProductStatus.DRAFT
            else:
                p_status = ProductStatus.ACTIVE

            variant_count = 2 if p_idx % 2 == 0 else 3
            base_baht = rng.randint(49, 1890) * 10  # 490 .. 18,900 THB
            sku_specs: list[NewSkuSpec] = []

            for v_idx in range(variant_count):
                sku_code = f"DVM-{p_idx:04d}-V{v_idx + 1}"
                price_satang = (base_baht + v_idx * 350) * 100
                attrs = {
                    "color": COLORS[(p_idx + v_idx) % len(COLORS)],
                    "edition": EDITIONS[v_idx % len(EDITIONS)],
                }
                sku_specs.append(
                    NewSkuSpec(
                        sku_code=sku_code,
                        price_satang=price_satang,
                        attributes=attrs,
                    )
                )
                # Stock distribution: ~4% sold out (0), ~8% low stock (1..3), 88% healthy
                if p_status == ProductStatus.ACTIVE and (p_idx + v_idx) % 25 == 0:
                    qty = 0
                elif p_status == ProductStatus.ACTIVE and (p_idx + v_idx) % 12 == 0:
                    qty = rng.randint(1, 3)
                else:
                    qty = rng.randint(30, 90)
                initial_qty_by_code[sku_code] = qty

            product_specs.append(
                BulkProductSpec(
                    store_id=store_id,
                    category_id=cat_id,
                    name=prod_name,
                    slug=prod_slug,
                    description=(
                        f"{prod_name} engineered for daily studio & desk workflows. "
                        "Includes PG18 JSONB variant metadata and verified seller warranty."
                    ),
                    status=p_status,
                    skus=tuple(sku_specs),
                )
            )

        batch_res = CatalogContainer.bulk_seed_products_use_case().execute(
            product_specs=tuple(product_specs),
            initial_qty_by_sku_code=initial_qty_by_code,
            owner_by_store_id=owner_by_store,
        )

        # Collect abundant active SKUs (qty >= 40) per store for multi-vendor order generation
        high_stock_codes = {code for code, q in initial_qty_by_code.items() if q >= 40}
        # Pick first 25 abundant SKUs per store via active catalog search
        abundant_skus_by_store: dict[UUID, list[UUID]] = {}
        for sid, sku_ids in batch_res.sku_ids_by_store.items():
            # Sample candidate SKUs per store to verify active & high-stock eligibility
            abundant_skus_by_store[sid] = list(sku_ids[:80])

        sellable_lookup = CatalogContainer.get_active_checkout_skus_query().execute(
            {sid for ids in abundant_skus_by_store.values() for sid in ids}
        )
        valid_skus_per_store: dict[UUID, list[UUID]] = {}
        for sku_id, snap in sellable_lookup.items():
            if snap.available_qty >= 35 and snap.sku_code in high_stock_codes:
                valid_skus_per_store.setdefault(snap.store_id, []).append(sku_id)

        # 4. Seed 120 Multi-Vendor Orders through real Use Cases!
        upsert_cart_uc = CartContainer.upsert_cart_item_use_case()
        place_order_uc = OrdersContainer.place_order_use_case()
        cancel_order_uc = OrdersContainer.cancel_unpaid_order_use_case()
        fulfill_uc = OrdersContainer.advance_sub_order_fulfillment_use_case()
        pay_uc = PaymentsContainer.process_mock_payment_use_case()
        refund_uc = PaymentsContainer.refund_order_payment_use_case()

        overdue_order_ids: list[UUID] = []
        stores_with_skus = [s for s in approved_store_ids if valid_skus_per_store.get(s)]

        for o_idx in range(1, target_orders + 1):
            buyer_id = buyer_ids[(o_idx - 1) % len(buyer_ids)]
            # Pick 2 distinct vendor stores so every order demonstrates Multi-Vendor Splitting
            s_a = stores_with_skus[(o_idx - 1) % len(stores_with_skus)]
            s_b = stores_with_skus[o_idx % len(stores_with_skus)]
            sku_a = rng.choice(valid_skus_per_store[s_a])
            sku_b = rng.choice(valid_skus_per_store[s_b])

            upsert_cart_uc.execute(
                UpsertCartItemCommand(user_id=buyer_id, sku_id=sku_a, quantity=1)
            )
            upsert_cart_uc.execute(
                UpsertCartItemCommand(user_id=buyer_id, sku_id=sku_b, quantity=1)
            )

            placed = place_order_uc.execute(
                PlaceOrderCommand(
                    buyer_user_id=buyer_id,
                    recipient_name=f"Nattapong Buyer {(o_idx - 1) % 4 + 1}",
                    phone="0891234567",
                    address_line=f"{100 + o_idx} Sukhumvit Road, Khlong Toei",
                    province="Bangkok",
                    postal_code="10110",
                    idempotency_key=f"seed-chk-{o_idx:05d}",
                )
            )

            # Bucket 1 (1..85): Paid orders across processing, packed, shipped & delivered
            if o_idx <= int(target_orders * 0.70):
                pay_uc.execute(
                    ProcessMockPaymentCommand(
                        buyer_user_id=buyer_id,
                        order_id=placed.id,
                        idempotency_key=f"seed-pay-ok-{o_idx:05d}",
                        simulate_outcome=MockPaymentOutcome.SUCCEED,
                    )
                )
                mode = o_idx % 4
                for sub in placed.sub_orders:
                    seller_actor = owner_by_store[sub.store_id]
                    if mode >= 1:
                        fulfill_uc.execute(
                            AdvanceFulfillmentCommand(
                                actor_user_id=seller_actor,
                                sub_order_id=sub.id,
                                target_status=FulfillmentStatus.PACKED,
                            )
                        )
                    if mode >= 2:
                        fulfill_uc.execute(
                            AdvanceFulfillmentCommand(
                                actor_user_id=seller_actor,
                                sub_order_id=sub.id,
                                target_status=FulfillmentStatus.SHIPPED,
                                tracking_number=f"TH-KERRY-{o_idx:04d}-{str(sub.id)[:4].upper()}",
                            )
                        )
                    if mode == 3:
                        fulfill_uc.execute(
                            AdvanceFulfillmentCommand(
                                actor_user_id=seller_actor,
                                sub_order_id=sub.id,
                                target_status=FulfillmentStatus.DELIVERED,
                            )
                        )
            # Bucket 2 (next ~10%): Active pending payment (some with 1 declined card attempt)
            elif o_idx <= int(target_orders * 0.82):
                if o_idx % 2 == 0:
                    pay_uc.execute(
                        ProcessMockPaymentCommand(
                            buyer_user_id=buyer_id,
                            order_id=placed.id,
                            idempotency_key=f"seed-pay-fail-{o_idx:05d}",
                            simulate_outcome=MockPaymentOutcome.FAIL,
                        )
                    )
            # Bucket 3 (next ~8%): Overdue unpaid reservations (for Admin/Celery expiry sweep!)
            elif o_idx <= int(target_orders * 0.90):
                overdue_order_ids.append(placed.id)
            # Bucket 4 (next ~5%): Paid then Refunded (restocked!)
            elif o_idx <= int(target_orders * 0.95):
                pay_uc.execute(
                    ProcessMockPaymentCommand(
                        buyer_user_id=buyer_id,
                        order_id=placed.id,
                        idempotency_key=f"seed-pay-ref-{o_idx:05d}",
                        simulate_outcome=MockPaymentOutcome.SUCCEED,
                    )
                )
                refund_uc.execute(
                    RefundOrderPaymentCommand(
                        actor_user_id=buyer_id,
                        order_id=placed.id,
                        enforce_buyer_ownership=True,
                    )
                )
            # Bucket 5 (remaining ~5%): Buyer cancelled while unpaid
            else:
                cancel_order_uc.execute(buyer_user_id=buyer_id, order_id=placed.id)

        if overdue_order_ids:
            OrdersContainer.backdate_orders_expiry(
                order_ids=tuple(overdue_order_ids),
                expires_at=datetime.now(UTC) - timedelta(minutes=25),
            )

        elapsed = time.perf_counter() - t0
        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {batch_res.products_created} products, "
                f"{batch_res.skus_created} JSONB SKUs, "
                f"12 vendor stores, 8 categories, and {target_orders} multi-vendor orders "
                f"({len(overdue_order_ids)} overdue reservations) in {elapsed:.2f}s!"
            )
        )
