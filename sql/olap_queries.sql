-- All monetary units are source currency units (CU), not USD or PKR.
-- Roll-up: quarter-level aggregation
SELECT year,quarter,COUNT(*) tx,SUM(fraud_flag) frauds FROM Fact_Transactions JOIN Dim_Date USING(date_key) GROUP BY year,quarter;
-- Drill-down: month-level detail
SELECT year,quarter,month,COUNT(*) tx,SUM(fraud_flag) frauds FROM Fact_Transactions JOIN Dim_Date USING(date_key) GROUP BY year,quarter,month;
-- Slice: only high-risk transactions (historical risk simulation)
SELECT category,COUNT(*) tx,SUM(fraud_flag) frauds FROM Fact_Transactions JOIN Dim_Customer_Risk_Profile USING(risk_key) JOIN Dim_Category USING(category_key) WHERE risk_band='HIGH' GROUP BY category;
-- Dice: Q3/Q4, high or medium risk
SELECT quarter,risk_band,COUNT(*) tx FROM Fact_Transactions JOIN Dim_Date USING(date_key) JOIN Dim_Customer_Risk_Profile USING(risk_key) WHERE quarter IN(3,4) AND risk_band IN('HIGH','MEDIUM') GROUP BY quarter,risk_band;
-- Pivot: risk bands as columns
SELECT month,SUM(risk_band='LOW') low_count,SUM(risk_band='MEDIUM') medium_count,SUM(risk_band='HIGH') high_count FROM Fact_Transactions JOIN Dim_Date USING(date_key) JOIN Dim_Customer_Risk_Profile USING(risk_key) GROUP BY month;
-- Monthly aggregate view
SELECT * FROM V_Monthly_Aggregate ORDER BY month;
-- Fraud, default snapshot, branch contribution (separate fact grains)
SELECT * FROM V_Fraud_By_Branch ORDER BY frauds DESC;
SELECT * FROM V_Default_By_Branch ORDER BY loans DESC;
SELECT * FROM V_Branch_Profit ORDER BY profit_cu DESC;
-- SCD2: source customer ID with multiple historical versions
SELECT * FROM Dim_Customer_Risk_Profile WHERE customer_id=(SELECT customer_id FROM Dim_Customer_Risk_Profile GROUP BY customer_id HAVING COUNT(*)>1 LIMIT 1) ORDER BY valid_from;
