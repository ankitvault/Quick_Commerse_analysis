# Final Business Analytics & Recommendations Report

**Project**: Quick Commerce Business Analytics — Sales, Profitability, Customer Behaviour and Delivery Performance  
**Dataset Scope**: Synthetic 50,000-order dataset (`2026-01-01` to `2026-10-31`) processed through Python (`clean_data.py`, `normalize_tables.py`), loaded into Microsoft SQL Server (`QuickCommerceDB`), queried via SQL feature views (`vw_FactOrders`, `vw_FactOrderItems`, `vw_CustomerFeatures`, `vw_ProductFeatures`), and modeled in Power BI (`Quick_Commerce_Analytics.pbip`).  
**Financial Policy**: Revenue = Net merchandise sales after allocated discounts on `Delivered` orders (`45,243` orders), excluding delivery, surge, packaging fees, and taxes.

---

## Executive KPI Summary (Verified Across SQL & Python)
- **Delivered Net Revenue**: ₹6,310,964.95 (`45,243` Delivered orders; `4,757` Cancelled = `9.51%` cancellation rate)
- **Delivered Profit & Margin**: ₹1,278,511.95 (`20.26%` profit margin; Cost = ₹5,032,453.00)
- **Average Order Value (Net)**: ₹139.49 (`₹179.43` total billed incl. fees/taxes) | **Avg Profit / Order**: ₹28.26
- **Total Discount Given (Delivered)**: ₹397,081.05 (`5.92%` of ₹6,708,046.00 gross merchandise sales across `24,247` discounted orders)
- **Customer Repeat Rate**: `90.53%` (`10,993` repeat buyers out of `12,143` active delivered customers)
- **Delivery SLA**: `45.61%` On Time (`20,635`) vs. `54.39%` Delayed (`24,608`); Avg `15.80` min actual vs. `14.85` min promised (`1.85` min avg delay)

---

## 5 Core Evidence-Based Business Findings & Recommendations

### Finding 1 — Heavy Promo Campaigns (`WELCOME50`, `FESTIVE20`) & Promo-Only Customers Severely Compress Margin
1. **Business Question**: Which discount campaigns and customer promo cohorts drive profitable growth versus margin erosion?
2. **Data Used**: `dbo.discounts`, `dbo.vw_FactOrders`, `dbo.vw_FactOrderItems` (`45,243` Delivered orders).
3. **Analytical Method**: Campaign-level aggregation (`Q10`, `Q11`) and customer promo-dependency cohort segmentation (`A6`) in SQL Server + Chart 11 (`11_discount_campaign_impact.png`).
4. **Actual Numerical Finding**:
   - `NONE` (no-coupon) orders (`29,866` delivered orders) generate ₹4,138,014.61 revenue at **24.40% profit margin** (₹1,009,809.61 profit).
   - `WELCOME50` (`6,206` orders) burns **₹175,100.59** in discounts (`18.95%` effective discount) and drops profit margin to **7.54%** (₹56,460.41 profit), pulling the `New` customer segment down to **15.98% margin** vs. **21.74%** (`Premium`) and **21.57%** (`Regular`).
   - `FESTIVE20` (`579` orders) yields only **7.79% margin**.
   - In cohort query `A6`, `100% (Promo Only)` customers (`2,080` buyers) deliver **14.92% margin** (₹20.19 profit/order) vs. **25.30% margin** (₹34.90 profit/order) for `0% (Pure Full-Price)` buyers (`1,561` customers).
5. **Business Impact**: Deep flat discounts on low-basket orders (`₹139.49` AOV) subsidize low-margin staples and train repeat buyers to wait for coupons.
6. **Recommended Action**:
   - Raise minimum order value (MOV) thresholds on `WELCOME50` (e.g., to ₹249+) and restrict `WELCOME50` strictly to a customer's **first** delivered order (currently used across `6,206` delivered orders even though only `3,106` active customers are in `New`).
   - Shift `FESTIVE20` from flat across-the-board discounts to tiered basket promos or category-bundled offers pairing high-margin `Fruits & Vegetables` (`34.34%`) with staples.
7. **Suggested KPI**: `Promo-Adjusted Profit Margin %` by campaign and `Repeat Full-Price Order Conversion %` for `New` cohort.
   - *Estimated Financial Impact (Model Estimate, not measured)*: Lifting `WELCOME50` + `FESTIVE20` realized margin by +5 percentage points via MOV gating and first-order-only enforcement would add ~₹49,000 in incremental profit over a 10-month window on current order volume.

---

### Finding 2 — Systemic ETA Tightness Causes 54.39% Late Deliveries and a 1.04-Star Rating Drop
1. **Business Question**: How widespread are delivery delays across cities and hours, and how strongly do they impact customer satisfaction?
2. **Data Used**: `dbo.vw_FactOrders` (`45,243` Delivered orders with `delivery_minutes`, `promised_delivery_minutes`, `delay_minutes`, `delivery_rating`).
3. **Analytical Method**: City-wise SLA breakdown (`Q19`), hourly demand vs. delay rate (`Q20`), dark-store bottleneck ranking (`A5`), and Pearson correlation (`13_correlation_heatmap.png`).
4. **Actual Numerical Finding**:
   - Across all 8 cities, **54.39%** (`24,608`) of delivered orders missed promised ETA (`45.61%` On Time; avg actual `15.80` min vs. `14.85` min promised).
   - Peak evening hours (`18:00`–`21:00`) hit **57.05% delay rate** (reaching **59.6%** at hour `19:00` with `4,630` orders) vs. `52.84%` in off-peak `00:00`–`06:00`.
   - Dark stores with `>= 150` orders show acute hotspots: `DS-MUM-42` (`63.77%` delay rate), `DS-MUM-05` (`63.21%`), `DS-HYD-18` (`62.56%`).
   - `delay_minutes` strongly correlates negatively with `delivery_rating` (**`r = -0.735`**): On-Time orders average **4.73★** vs. **3.69★** for Delayed orders (a **1.04-star collapse**).
5. **Business Impact**: Over half of customers experience a "late" delivery despite a modest 1.85-minute average delay, severely damaging brand trust and rider ratings.
6. **Recommended Action**:
   - Re-calibrate dynamic ETA promises by +2 minutes during `18:00`–`21:00` peak slots and pre-position gig riders at the top 15 congested dark stores (`DS-MUM-42`, `DS-MUM-05`, `DS-HYD-18`, `DS-BLR-15`).
   - Implement picker-packing batching 15 minutes ahead of the `19:00` surge window.
7. **Suggested KPI**: `On-Time Delivery Rate %` (target `>= 80%`), `Peak-Hour Delay Rate % (18:00–21:00)`, and `Average Delivery Rating`.
   - *Estimated Financial Impact (Model Estimate, not measured)*: Reducing cancellations by even 1.5 percentage points (from `9.51%` to `8.0%`) through reliable ETAs and peak rider capacity recovers ~`755` orders (~₹105,300 net revenue and ~₹21,300 profit at current AOV/margin).

---

### Finding 3 — High-Revenue Staples Carry Thin Margins While Fresh Produce Drives Highest Profitability
1. **Business Question**: Are top-revenue categories and SKUs also the highest-margin profit engines?
2. **Data Used**: `dbo.vw_FactOrderItems`, `dbo.vw_ProductFeatures` (`50` SKUs across `10` categories).
3. **Analytical Method**: Category revenue vs. margin ranking (`Q6`, `Q9`) and SKU Top/Bottom margin analysis (`Q7`, `Q8`, `A2`, Charts `03` & `04`).
4. **Actual Numerical Finding**:
   - `Dairy, Bread & Eggs` generates the highest revenue (**₹1,298,826.23**, `20.58%` share), and `Atta, Rice & Dal` ranks #2 (**₹912,975.52**, `14.47%`), yet staple SKUs carry thin realized margins: `Fortune Sunlite Refined Sunflower Oil 1L` (**9.59%**), `Aashirvaad Shudh Chakki Atta 5kg` (**11.33%**), `Daawat Rozana Basmati Rice 5kg` (**13.28%**), `Amul Butter 500g` (**13.45%**).
   - Meanwhile, `Fruits & Vegetables` leads category margin at **34.34%** (₹241,510.96 profit on ₹703,294.96 revenue), with hero SKUs `Shimla Apple 4 pcs` (**₹48,680.08** profit, `30.51%` margin) and `Fresh Banana Robusta 6 pcs` (**₹44,612.12** profit, `34.61%` margin).
5. **Business Impact**: Basket growth in staples alone scales top-line GMV without proportional bottom-line profit unless paired with high-margin fresh or impulse add-ons.
6. **Recommended Action**:
   - Add checkout cross-sell carousels ("Frequently paired with Fresh Produce / Snacks") when a cart contains low-margin staples (`Atta, Rice & Dal`).
   - Exclude `<14%` margin staples from percentage coupon eligibility (`SAVE15`, `FESTIVE20`, `SUPER25`).
7. **Suggested KPI**: `Blended Basket Gross Margin %` and `Cross-Category Attach Rate % (Staples + Fresh/Snacks)`.
   - *Estimated Financial Impact (Model Estimate, not measured)*: Excluding low-margin staples from `12%–20%` promos and lifting fresh/snack attach by 5% on staple orders can raise blended category margin by +1.0 to +1.5 percentage points (~₹63,000–₹94,000 incremental profit).

---

### Finding 4 — Revenue Is Concentrated in Top 3 Metro Cities While Tier-2 Markets Remain Under-Penetrated
1. **Business Question**: How concentrated is revenue geographically, and where are expansion or AOV opportunities?
2. **Data Used**: `dbo.vw_FactOrders` across all 8 cities (`45,243` Delivered orders).
3. **Analytical Method**: City-wise revenue share & AOV comparison (`Q4`, `A3`, Chart `02`).
4. **Actual Numerical Finding**:
   - Top 3 metros (`Bengaluru` ₹1,512,878.09 / `23.97%`, `Mumbai` ₹1,390,858.88 / `22.04%`, `Delhi NCR` ₹1,278,940.61 / `20.27%`) contribute **66.28%** (₹4,182,677.58) of total delivered revenue.
   - `Ahmedabad` (`1,324` orders, ₹177,870.03, `2.82%` share) and `Kolkata` (`2,286` orders) lag far behind in volume, even though AOV is remarkably uniform across all 8 cities (`₹137.63` in Hyderabad to `₹140.53` in Delhi NCR).
5. **Business Impact**: Over-reliance on 3 saturated metro markets exposes growth to metro rider congestion (`Mumbai` `45.15%` On-Time), while lower-density cities show identical basket spending potential (`~₹139` AOV).
6. **Recommended Action**:
   - Allocate targeted awareness & local store-opening marketing in `Ahmedabad`, `Kolkata`, and `Pune` where per-order basket economics already match metro tiers.
   - Introduce localized minimum-fee-waiver thresholds (e.g., free delivery above ₹199) to lift AOV across all cities from `₹139.49` toward `₹175+`.
7. **Suggested KPI**: `Non-Top-3 City Revenue Share %` and `City AOV (Net)`.

---

### Finding 5 — Strong 90.53% Repeat Rate Masking a 56-Day Reorder Gap & 9.51% Cancellation Leakage
1. **Business Question**: How frequently do repeat customers reorder, and where is order leakage occurring?
2. **Data Used**: `dbo.vw_CustomerFeatures`, `dbo.vw_FactOrders`, `dbo.payments`.
3. **Analytical Method**: Repeat rate & purchase frequency (`Q14`, `Q16`), `LAG(order_date)` inter-order interval (`A4`), and order/payment status audit (`Q2`, `Q13`).
4. **Actual Numerical Finding**:
   - `90.53%` (`10,993` of `12,143`) of active delivered customers placed 2+ delivered orders (`3.73` orders/active customer, ₹519.72 revenue/customer), **but** average gap between consecutive delivered orders is **56.17–56.89 days** across all segments (`A4`).
   - `4,757` orders (**9.51%**) were `Cancelled`, alongside `2,660` failed payments (`5.32%` of all `50,000` orders, including `1,550` UPI failures).
   - `UPI` accounts for **61.90%** (`30,951` orders) across all customer segments (`61.9%–62.2%`), while `COD` is only `10.12%`.
5. **Business Impact**: A 56-day reorder cycle means quick-commerce is being used sporadically rather than as a weekly household habit; combined with `9.51%` cancellations, substantial demand leaks every month.
6. **Recommended Action**:
   - Launch automated 7-day & 14-day replenishment reminders for high-frequency categories (`Dairy, Bread & Eggs` and `Fruits & Vegetables`) to compress the 56-day reorder interval.
   - Add instant one-tap UPI retry / fallback to Wallet/COD on payment gateway failure to recover failed prepaid checkouts.
7. **Suggested KPI**: `Median Days Between Delivered Orders`, `UPI Checkout Success Rate %`, and `Order Cancellation Rate %`.
   - *Estimated Financial Impact (Model Estimate, not measured)*: Compressing average reorder intervals by 20% for active repeat customers (`10,993`) or recovering 30% of failed prepaid checkouts could unlock significant recurring GMV without additional acquisition spend.
