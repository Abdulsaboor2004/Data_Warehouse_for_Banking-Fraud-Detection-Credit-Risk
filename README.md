# Banking Fraud Detection & Credit Risk Warehouse
**A runnable SQLite mini-warehouse.** Python 3.9+ only. No dependencies, Kafka or Spark. This public repository contains the implementation, reports and presentation. The classroom ZIP contains the prepared data and database; the public repository deliberately does not redistribute the BankCorp source extract because its redistribution license was not established.

## Run (Windows or Linux)
Open a terminal in this project directory. If you have the classroom ZIP, copy its `data/` directory here. Otherwise obtain the source CSVs from the linked BankCorp mirror (subject to its terms) and reproduce the sample:

```sh
python download_source.py
python extract_sample.py raw
```

Then run:
```sh
python warehouse.py all
python test_warehouse.py
```
On Windows, `py warehouse.py all` also works. The build creates a ready-to-query `banking.sqlite`. Verified aggregate output CSV/JSON from the classroom run are included. `all` rebuilds the database atomically, validates it and exports reports. It replaces the generated database, not the source CSVs. Open the database using DB Browser for SQLite or VS Code. Run selected statements in `sql/olap_queries.sql` in the SQL editor.

## Data and scope
BankCorp is a public **synthetic** relational banking dataset, not records from an operating bank. Source CSVs were obtained from the public mirror documented in DATA_CREDITS.md. For this project, 100 customers were selected deterministically (seed 42) from eligible customers with a pre-2025 account, card activity in 2025 on or after card issue, and a 2025 loan payment on or after loan start. The sample is deliberately selected for overlapping histories, so its rates are not population estimates. No names, phone numbers, emails or dates of birth were copied. Transaction dates span 2025; the loan-status snapshot is undated and therefore not a 2025 default incidence rate.

The source card/account link has widespread customer ownership mismatches. Card events identify their source card customer; branch attribution uses that customer's lowest-ID account opened by 2025-01-01. This is **home-branch attribution, not observed transaction branch**. Loan payments and status use the loan's source branch. Risk profiles are simulated snapshots using the undated source credit score and deterministic July changes. Branch operating costs, card fee income and fraud loss realization are modeled, not sourced. Currency is unspecified in the source; reports use CU (currency units).

## Warehouse design
- Fact_Transactions: one card transaction; date, home branch, SCD2 customer version, merchant category.
- Fact_Loan_Payments: one source repayment record; date, loan branch, loan, SCD2 customer version.
- Fact_Loan_Status: one selected loan, source status; default flag = Defaulted or Written Off. Denominator is distinct loans, not installments.
- Fact_Branch_Financials: one active branch-month; sampled portfolio interest income + modeled fees − modeled operating costs − modeled realized fraud losses.
- Shared dimensions: Dim_Date, Dim_Branch, Dim_Customer_Risk_Profile. Other dimensions: Dim_Category, Dim_Loan.
- SCD Type 2: natural customer ID, surrogate risk_key, valid_from inclusive, valid_to exclusive, is_current. Unchanged score is not duplicated. A fact joins the version effective on its event date.
- All values stored in integer hundredths of CU, avoiding floating-point rounding during aggregation. Loan payments normalize rounded principal + interest to the exact total.
- Roll-up, drill-down, slice, dice, pivot, monthly aggregation view, separate fact grain and conformed dimensions.

## Business results
See output/summary.csv and output/results.json. Default prevalence = defaulted/written-off loans / all sampled loan statuses. Fraud rate = labeled fraud transactions / all sampled transactions. Neither is a predictive model. Branch financial contribution is a modeled sample result, NOT complete bank branch profit or an audited accounting statement. It excludes funding costs, tax, other revenue and other customers. Never sum transaction principal as revenue.

## Files
`data/`: generated locally by extract_sample.py or copied from your classroom ZIP. Not tracked in this public repository.
`download_source.py`: optional helper to obtain the seven upstream files (about 173 MB).
`extract_sample.py`: reproduces the extract if original CSVs are available; no download necessary.
`sql/schema.sql`: star/constellation DDL and views.
`warehouse.py`: ETL + validations + report export.
`test_warehouse.py`: end-to-end test suite.
`docs/`: PowerPoint, two-page report, execution/viva manual.
