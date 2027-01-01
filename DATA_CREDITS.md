# Data credits and assumptions

**Primary dataset:** BankCorp Synthetic Banking Dataset, public mirror maintained by shuyaolou, Banking_data_analysis, Data directory: https://github.com/shuyaolou/Banking_data_analysis/tree/main/Data ; dataset description: https://github.com/shuyaolou/Banking_data_analysis/blob/main/Data/README.md. The mirror describes a synthetic relational dataset with customers, branches, accounts, loans, loan payments, cards and fraud-labeled card transactions. Accessed 2027-01-01. Original generator/author and license were not established from the data README. The offline classroom package contains a small, de-identified educational extract. This public repository does not include the source rows or derived database, pending confirmation of redistribution rights. The extraction script reproduces the sample locally from the cited upstream source. Kaggle's Comprehensive Banking Dataset (https://www.kaggle.com/datasets/muhammadroshaanriaz/comprehensive-banking-dataset) was also considered, but its download endpoint returned 403. No Kaggle records are claimed in the delivered extract.

## Lineage
- customers.csv: source IDs, occupation, annual income, undated credit score; derived home branch from customer's lowest ID account open by 2025-01-01. No PII copied.
- branches.csv: source branch metadata.
- loans.csv: all source loans started by 2025-12-31 for sampled customers; source status has no as-of date.
- transactions.csv: source card transactions in 2025 on/after card issue (card customer join); branch attributed to customer home branch. Source card/account mismatch makes direct card-to-account branch join unreliable. Fraud flag and amount originate from source. Source dates/labels are synthetic.
- loan_payments.csv: source 2025 payments on/after loan start, with source payment ID, principal/interest, late flag. Convert currency to hundredths; amount_paid normalized to rounded component sum.
- risk_snapshots.csv: deterministic simulated histories, reference January source credit score (undated) and July score changes of -85/+75/0 by ID remainder, capped 300–850. Risk bands are project-defined: below 580 HIGH, 580–669 MEDIUM, 670+ LOW. Both snapshot dates are simulated. Not a real credit score history or trained model.
- branch_costs.csv: simulated costs on each active branch-month: 50 CU + 2.5 CU per payment/transaction + 1 CU × (branch_id modulo 13).
- branch financials: interest from source repayment component, fee assumed 1.2% of nonfraud transaction value, loss assumes 100% of fraud-labelled amount. Subtract operating costs; no source ledger, cost of funds, taxes, recovery or full bank portfolio.

The default measure is source snapshot prevalence of Defaulted/Written Off statuses, denominator all selected loans. The snapshot is undated. A loan payment is not a loan status observation. The selected 100 customers are intentionally activity-qualified, so results are not estimates of the full BankCorp population.

Course concepts: supplied course materials on Data Warehouse introduction, Star Schema, Dimension Tables, Star Schema Implementation, Snowflake Schema, Multidimensional Cubes and Factless/Aggregation.
