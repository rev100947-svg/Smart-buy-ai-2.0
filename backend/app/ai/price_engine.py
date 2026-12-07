from datetime import datetime, timedelta, timezone
import math
from typing import Any, Dict, List, Optional

from app.ai.math_utils import fit_ridge_2d, mean, std
from app.models.models import Offer, PriceHistory, ProductListing, SaleEvent


class PriceAnalysisService:
    """Computes historical price statistics & Buy or Wait Advisor verdicts."""

    def analyze_history(
        self,
        current_price: float,
        history_rows: List[PriceHistory],
        upcoming_sales: Optional[List[SaleEvent]] = None,
        newer_model_announced: bool = False,
        newer_model_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not history_rows or len(history_rows) < 5:
            return {
                "verdict": "INSUFFICIENT DATA",
                "confidence": 0.25,
                "current_price": current_price,
                "stats": {},
                "evidence": [
                    "Fewer than 5 historical price points are available for this listing.",
                    "Recommendation cannot be reliably computed without sufficient history.",
                ],
                "disclaimer": "SmartBuy AI never fabricates historical prices or guarantees future price movements.",
            }

        now = datetime.now(timezone.utc)
        sorted_rows = sorted(history_rows, key=lambda r: r.recorded_at)

        def window_stats(days: int) -> Dict[str, Any]:
            cutoff = now - timedelta(days=days)
            pts = [
                r.price
                for r in sorted_rows
                if (r.recorded_at.replace(tzinfo=timezone.utc) if r.recorded_at.tzinfo is None else r.recorded_at) >= cutoff
            ]
            if not pts:
                pts = [r.price for r in sorted_rows]
            return {
                "count": len(pts),
                "min": round(float(min(pts)), 2),
                "max": round(float(max(pts)), 2),
                "avg": round(float(mean(pts)), 2),
                "std": round(float(std(pts)), 2),
            }

        s7 = window_stats(7)
        s30 = window_stats(30)
        s90 = window_stats(90)
        s180 = window_stats(180)
        s365 = window_stats(365)

        avg90 = s90["avg"]
        min365 = s365["min"]
        cv = (s90["std"] / avg90) if avg90 > 0 else 0.0
        pct_vs_90d = ((current_price - avg90) / avg90) * 100.0 if avg90 > 0 else 0.0

        evidence: List[str] = []
        if pct_vs_90d <= -8.0:
            evidence.append(f"Current price ₹{current_price:,.0f} is {abs(pct_vs_90d):.1f}% below the 90-day average (₹{avg90:,.0f}).")
        elif pct_vs_90d >= 6.0:
            evidence.append(f"Current price ₹{current_price:,.0f} is {pct_vs_90d:.1f}% above the 90-day average (₹{avg90:,.0f}).")
        else:
            evidence.append(f"Current price ₹{current_price:,.0f} is within 6% of the 90-day average (₹{avg90:,.0f}).")

        if current_price <= min365 * 1.02:
            evidence.append(f"Price is at or within 2% of the 365-day historical minimum (₹{min365:,.0f}).")

        if cv > 0.09:
            evidence.append(f"High price volatility detected (coefficient of variation {cv:.2f}).")

        if newer_model_announced:
            evidence.append(
                f"A successor model ({newer_model_name or 'newer generation'}) is announced, which historically puts downward pressure on older stock."
            )

        near_sale = None
        if upcoming_sales:
            for ev in upcoming_sales:
                if ev.is_date_verified and ev.verified_start_date:
                    start = ev.verified_start_date.replace(tzinfo=timezone.utc) if ev.verified_start_date.tzinfo is None else ev.verified_start_date
                    days_away = (start - now).days
                    if 0 <= days_away <= 21:
                        near_sale = (ev.name, days_away)
                        evidence.append(f"Verified sale event '{ev.name}' starts in {days_away} days.")
                        break

        # Deterministic decision logic
        if current_price <= min365 * 1.02 and pct_vs_90d <= -4.0:
            verdict = "BUY NOW"
            confidence = 0.86
        elif pct_vs_90d <= -7.0 and not near_sale:
            verdict = "BUY NOW"
            confidence = 0.79
        elif pct_vs_90d >= 6.0 or (near_sale and current_price > min365 * 1.06) or (newer_model_announced and pct_vs_90d > -5.0):
            verdict = "WAIT"
            confidence = 0.74
        elif -3.0 <= pct_vs_90d <= 3.0 and cv <= 0.11:
            verdict = "NEUTRAL"
            confidence = 0.65
        elif cv > 0.11:
            verdict = "PRICE UNCERTAIN"
            confidence = 0.55
        else:
            verdict = "NEUTRAL"
            confidence = 0.64

        potential_savings = round(max(0.0, current_price - min365), 2) if verdict == "WAIT" else 0.0

        return {
            "verdict": verdict,
            "confidence": round(confidence, 2),
            "current_price": current_price,
            "pct_vs_90d_avg": round(pct_vs_90d, 2),
            "potential_savings_estimate_inr": potential_savings,
            "volatility_cv": round(cv, 3),
            "stats": {"7d": s7, "30d": s30, "90d": s90, "180d": s180, "365d": s365},
            "evidence": evidence,
            "disclaimer": "Based on observed historical data; future price decreases or increases are never guaranteed.",
        }


class PriceForecastService:
    """Statistical & Ridge-regression time-series forecasting with baseline MAE validation."""

    MODEL_VERSION = "ts-ewma-ridge-v1.0"

    def forecast(self, history_rows: List[PriceHistory], horizon_days: int = 14) -> Dict[str, Any]:
        if not history_rows or len(history_rows) < 14:
            return {
                "status": "insufficient_data",
                "forecast_days": horizon_days,
                "drop_probability": 0.0,
                "trend": "uncertain",
                "confidence": 0.2,
                "model_version": self.MODEL_VERSION,
                "note": "At least 14 historical price points are required for time-series forecasting.",
            }

        sorted_rows = sorted(history_rows, key=lambda r: r.recorded_at)
        prices = [float(r.price) for r in sorted_rows]
        n = len(prices)

        # Evaluate 7-day naive baseline vs Ridge on rolling window
        split = max(7, int(n * 0.8))
        train_p, test_p = prices[:split], prices[split:]

        baseline_mae = mean([abs(tp - train_p[-1]) for tp in test_p]) if test_p else 0.0

        # Ridge regression on time index + 7-day rolling mean feature
        X = []
        for i in range(n):
            win = prices[max(0, i - 6) : i + 1]
            X.append([float(i), mean(win)])

        b0, w0 = fit_ridge_2d(X[:split], train_p, alpha=10.0)
        if test_p:
            ridge_test_pred = [b0 + w0[0] * r[0] + w0[1] * r[1] for r in X[split:]]
            model_mae = mean([abs(tp - rp) for tp, rp in zip(test_p, ridge_test_pred)])
        else:
            model_mae = baseline_mae

        # Refit on full series for forward forecast
        b_full, w_full = fit_ridge_2d(X, prices, alpha=10.0)
        last_ma7 = mean(prices[-7:])
        future_preds = [b_full + w_full[0] * (n + i) + w_full[1] * last_ma7 for i in range(1, horizon_days + 1)]

        # EWMA smoothing blend
        alpha = 0.25
        ewma = prices[0]
        for p in prices[1:]:
            ewma = alpha * p + (1 - alpha) * ewma

        point_est = 0.6 * mean(future_preds) + 0.4 * ewma
        std_err = max(std(prices[-30:]), model_mae, prices[-1] * 0.015)

        predicted_low = round(max(100.0, point_est - 1.28 * std_err), 2)
        predicted_high = round(point_est + 1.28 * std_err, 2)

        current_price = prices[-1]
        z_drop = (current_price - point_est) / std_err if std_err > 0 else 0.0
        # Logistic squash to [0.05, 0.92]
        drop_prob = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, 1.5 * z_drop))))
        drop_prob = round(min(0.92, max(0.05, drop_prob)), 2)

        slope = point_est - current_price
        if abs(slope) < current_price * 0.015:
            trend = "stable"
        elif slope < 0:
            trend = "downward"
        else:
            trend = "upward"

        beats_baseline = model_mae <= baseline_mae * 1.05
        confidence = 0.72 if beats_baseline and n >= 30 else 0.52

        return {
            "status": "ready",
            "forecast_days": horizon_days,
            "current_price": round(current_price, 2),
            "expected_price": round(point_est, 2),
            "predicted_low": predicted_low,
            "predicted_high": predicted_high,
            "drop_probability": drop_prob,
            "trend": trend,
            "confidence": round(confidence, 2),
            "baseline_naive_mae": round(baseline_mae, 2),
            "model_mae": round(model_mae, 2),
            "beats_baseline": beats_baseline,
            "model_version": self.MODEL_VERSION,
        }


class DealDetectionService:
    """True Deal Authenticity Engine (0-100 score)."""

    def evaluate(
        self,
        listing: ProductListing,
        history_rows: List[PriceHistory],
    ) -> Dict[str, Any]:
        score = 85.0
        findings: List[Dict[str, str]] = []
        prices = [r.price for r in history_rows] if history_rows else []
        avg_90 = float(mean(prices[-90:])) if prices else listing.current_price
        max_90 = float(max(prices[-90:])) if prices else (listing.mrp or listing.current_price)

        # 1. Inflated reference price / MRP check
        if listing.mrp and listing.mrp > 0:
            advertised_disc = ((listing.mrp - listing.current_price) / listing.mrp) * 100.0
            if not listing.mrp_verified:
                score -= 15
                findings.append({"status": "unverified", "detail": "MRP is not manufacturer-verified; discount percentage may be inflated."})
            elif listing.mrp > max_90 * 1.25 and advertised_disc > 45:
                score -= 22
                findings.append({"status": "warning", "detail": f"Advertised MRP (₹{listing.mrp:,.0f}) is >25% above recent 90-day peak selling price (₹{max_90:,.0f})."})
            else:
                findings.append({"status": "verified", "detail": f"MRP (₹{listing.mrp:,.0f}) is consistent with historical market pricing."})

        # 2. Price vs 90-day average
        if prices:
            pct_diff = ((listing.current_price - avg_90) / avg_90) * 100.0
            if pct_diff > 5.0:
                score -= 20
                findings.append({"status": "warning", "detail": f"Current price is {pct_diff:.1f}% higher than 90-day average (₹{avg_90:,.0f})."})
            elif pct_diff <= -5.0:
                score += 10
                findings.append({"status": "verified", "detail": f"Genuine price drop: {abs(pct_diff):.1f}% below 90-day average (₹{avg_90:,.0f})."})
            else:
                findings.append({"status": "estimated", "detail": f"Price is near the 90-day average (₹{avg_90:,.0f})."})

        # 3. Hidden delivery or platform fees
        extra_fees = (listing.delivery_charge or 0.0) + (listing.platform_fee or 0.0)
        if extra_fees > 0:
            score -= min(12, extra_fees / 50.0)
            findings.append({"status": "verified", "detail": f"Additional ₹{extra_fees:,.0f} in delivery/platform fees apply at checkout."})

        # 4. Unverified or expired offers
        now = datetime.now(timezone.utc)
        for o in (listing.offers or []):
            exp = o.expires_at.replace(tzinfo=timezone.utc) if (o.expires_at and o.expires_at.tzinfo is None) else o.expires_at
            if exp and exp < now:
                score -= 10
                findings.append({"status": "warning", "detail": f"Offer '{o.title}' appears expired."})
            elif not o.is_verified:
                score -= 6
                findings.append({"status": "unverified", "detail": f"Promotional claim '{o.title}' is unverified."})

        clamped = round(max(0.0, min(100.0, score)), 1)
        label = "Genuine Deal" if clamped >= 75 else ("Fair / Needs Caution" if clamped >= 50 else "Misleading / Inflated")
        return {
            "authenticity_score": clamped,
            "label": label,
            "findings": findings,
        }


class OfferStackingService:
    """Calculates actual final payable price using only compatible, eligible offers."""

    def calculate(
        self,
        listing: ProductListing,
        user_cards: List[str],
        memberships: List[str],
        has_exchange: bool = False,
        exchange_value: float = 0.0,
        coupon_code: Optional[str] = None,
    ) -> Dict[str, Any]:
        base_price = listing.current_price
        fees = (listing.delivery_charge or 0.0) + (listing.platform_fee or 0.0)
        now = datetime.now(timezone.utc)
        cards_upper = {c.strip().upper() for c in user_cards}
        members_lower = {m.strip().lower() for m in memberships}

        # Group eligible offers by stacking_group (at most 1 per mutually exclusive group)
        best_by_group: Dict[str, Dict[str, Any]] = {}
        skipped_offers: List[Dict[str, str]] = []

        for offer in (listing.offers or []):
            exp = offer.expires_at.replace(tzinfo=timezone.utc) if (offer.expires_at and offer.expires_at.tzinfo is None) else offer.expires_at
            if exp and exp < now:
                skipped_offers.append({"title": offer.title, "reason": "Offer expired"})
                continue
            if base_price < offer.min_order_value:
                skipped_offers.append({"title": offer.title, "reason": f"Requires minimum order ₹{offer.min_order_value:,.0f}"})
                continue
            if offer.offer_type == "bank_discount" and offer.bank_name:
                if offer.bank_name.upper() not in cards_upper:
                    skipped_offers.append({"title": offer.title, "reason": f"Requires {offer.bank_name} card"})
                    continue
            if offer.offer_type == "membership":
                req = (offer.terms_summary or "").lower()
                if members_lower and not any(m in req for m in members_lower):
                    skipped_offers.append({"title": offer.title, "reason": "Membership eligibility not met"})
                    continue
            if offer.offer_type == "exchange" and not has_exchange:
                skipped_offers.append({"title": offer.title, "reason": "Exchange option not selected"})
                continue

            if offer.discount_type == "percentage":
                disc = base_price * (offer.discount_value / 100.0)
                if offer.max_discount:
                    disc = min(disc, offer.max_discount)
            else:
                disc = offer.discount_value

            grp = offer.stacking_group or offer.offer_type
            prev = best_by_group.get(grp)
            if not prev or disc > prev["discount_amount"]:
                if prev:
                    skipped_offers.append({"title": prev["title"], "reason": f"Replaced by higher-value offer in '{grp}' group"})
                best_by_group[grp] = {
                    "offer_id": offer.id,
                    "title": offer.title,
                    "offer_type": offer.offer_type,
                    "stacking_group": grp,
                    "discount_amount": round(disc, 2),
                    "is_verified": offer.is_verified,
                }
            else:
                skipped_offers.append({"title": offer.title, "reason": f"Cannot stack with another '{grp}' offer"})

        applied = list(best_by_group.values())
        offer_savings = sum(a["discount_amount"] for a in applied)
        exch_deduction = min(exchange_value, max(0.0, base_price - offer_savings)) if has_exchange else 0.0

        final_payable = max(0.0, round(base_price - offer_savings - exch_deduction + fees, 2))
        total_savings = round(base_price + fees - final_payable, 2)

        return {
            "listing_id": listing.id,
            "original_price": round(base_price, 2),
            "delivery_and_fees": round(fees, 2),
            "applied_offers": applied,
            "exchange_value_applied": round(exch_deduction, 2),
            "total_savings": total_savings,
            "final_payable_price": final_payable,
            "skipped_offers": skipped_offers,
            "explanation": (
                f"Applied {len(applied)} compatible offer(s) saving ₹{offer_savings:,.0f}"
                + (f" plus ₹{exch_deduction:,.0f} exchange" if exch_deduction > 0 else "")
                + f". Final payable: ₹{final_payable:,.0f}."
            ),
        }
