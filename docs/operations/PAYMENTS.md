# Payments (Stripe Checkout)

A student gets a paid package only through Stripe's signed webhook, never because a browser
returned to a success page.

## How it works
1. Signed-in parent opens **Packages and codes**, picks package and student (optional voucher code),
   presses **Pay**. `POST /api/v1/students/{id}/checkout`.
2. The server checks ownership and guardian consent, takes the price from `billing_packages`, applies
   the code's discount or the siblings discount (whichever is bigger, never both; the rule is in
   `billing/siblings.py` and `docs/product/PRICING.md` section 4), stores an **order** (`billing_orders`, `pending`) and asks Stripe for a Checkout
   Session. The browser is sent to Stripe's page. A code that covers the whole price skips Stripe.
3. Stripe calls `POST /api/v1/payments/stripe/webhook`. The signature (`Stripe-Signature`, HMAC-SHA256,
   5-minute tolerance) is verified; each event id is handled once (`billing_stripe_events`).
4. `checkout.session.completed` (paid) with the same amount and currency as the order creates the
   grant (`source = payment`) and counts the voucher. A different amount marks the order `failed` and
   grants nothing.
5. `charge.refunded` (full) or `charge.dispute.created` revokes the grant. A part refund keeps it.
   `checkout.session.expired` closes the order.

Events from other products on the same Stripe account (they lack `metadata.app = examutor`) are ignored.

## Settings (deploy/.env)
| Variable | Meaning |
|---|---|
| `EXAMUTOR_STRIPE_SECRET_KEY` | `sk_test_…` to test, `sk_live_…` or a restricted `rk_live_…` for real money. Empty = payments closed, no Buy button. |
| `EXAMUTOR_STRIPE_WEBHOOK_SECRET` | `whsec_…` of the webhook endpoint for the same mode. |
| `EXAMUTOR_STRIPE_CURRENCY` | Default `usd` (package prices are USD cents). |
| `EXAMUTOR_STRIPE_AUTOMATIC_TAX` | `true` only after Stripe Tax is configured. |

After changing `.env`: `cd /opt/examutor/deploy && sudo docker compose up -d --no-deps api`.

## Going live (Stripe dashboard, live mode)
1. Finish account activation (business details, bank account). Until `charges_enabled` is true, live keys cannot charge.
2. Create the webhook endpoint `https://examutor.com/api/v1/payments/stripe/webhook` with events:
   `checkout.session.completed`, `checkout.session.async_payment_succeeded`,
   `checkout.session.async_payment_failed`, `checkout.session.expired`, `charge.refunded`,
   `charge.dispute.created`. Copy its `whsec_…`.
3. Put the live secret key and that `whsec_…` in `deploy/.env`, restart the api container.
4. Make one real small purchase, then refund it in the dashboard and confirm the package is taken away.
5. Settings, Emails: turn on customer receipts. Decide VAT (Stripe Tax) before the first sale.

## Support
Orders are in `billing_orders` (status `pending|paid|expired|failed|refunded|disputed`). Webhook
results are logged by the api container as `stripe event … -> paid|duplicate|ignored|mismatch|…`.

## Branding (Stripe account: MAIZ AI LTD)
The Stripe account's business name and statement descriptor are `MAIZ AI LTD`; the product line on
Checkout reads `Examutor <package>` (Examutor is the trading name, see `legal_entity`). The account is
shared with Maiz Agents. With Managed Payments on, Stripe controls the seller text and card statement,
so `custom_text` and `statement_descriptor_suffix` are rejected by the API; do not add them. Logo,
colours, business URL and support email are account-wide settings in the Stripe dashboard (Settings,
Branding and Business details).
