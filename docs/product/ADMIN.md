# Admin: packages, prices and voucher codes

Status: built 2026-11-05 (Atif asked for an owner admin like Mock Test Room's, "user friendly").
No payment provider is connected yet.

## Who can open it

Accounts with the `admin` role. Give it on the server with
`deploy/account.sh make-admin <email>` (recorded in the audit log), then sign out and in again.
The **Admin** link appears in the account menu. Every Admin call checks the role on the server.

## Tabs

| Tab | What you can do |
| --- | --- |
| Overview | Revenue (zero until payments are on), value given with codes, students and how many have a package, live codes |
| Voucher codes | Create a code (your own or random), percent or USD off, start and end dates, total uses, which packages it works on, a note. Edit, duplicate, switch off, delete (only if never used) |
| Packages and prices | Name, card label, price in USD, length in days, the line under the price, the lines students read, what it unlocks, on sale or not, highlighted card. Add a plan or an add-on |
| Students | Search accounts by email, see each student's packages, give a package by hand or take one back |
| Codes used | Every code used: when, by which account, for which student and package, and the discount |

## Rules the server keeps

- Prices, discounts, dates and access are decided by `app/modules/billing` (invariant 1), on the
  server's clock (invariant 5).
- Today a code can only be used if it makes the package free; it unlocks the package at once. A
  part-price code is checked and shown, and waits for checkout.
- One use per code per student; using it again returns the same result (invariant 6). Codes are
  used only for students the account owns (invariant 7).
- Editing a package changes new grants only: a student keeps the end date and features they got.
- A used code keeps its discount (duplicate it to change it) and is kept for the record.
- What a package unlocks: `study_plan:sprint|prep|mastery`, `ai_tutor`, `graphing_calculator`,
  `extra_mocks` (`billing.service.FEATURES`). `app.core.entitlements` reads these grants as well as
  the `*_access` settings. `extra_mocks` is not enforced anywhere yet, and the mock pack and the
  graphing calculator add-on start switched off.

## Packages at launch

Seeded by migration 0013 from docs/product/PRICING.md, approved by Atif 2026-11-05 without the
founding offer (he gives vouchers and codes instead): Free starter; Sprint USD 39 / 45 days;
Prep USD 99 / 120 days (highlighted); Mastery USD 159 / 240 days; AI tutor USD 9 for a month, or
12 / 29 / 49 with a plan.

## Siblings discount

Admin, Packages tab, first card. One number: the percent that the second and every later student
of a family gets off a study plan or an AI tutor package (30 at launch; 0 switches it off and
removes the question from the public Packages page within a minute). The server takes it off at
payment by itself; nobody types a code. The rule is in docs/product/PRICING.md section 4. Every
change is written to the audit log (`billing.siblings_discount_set`).
