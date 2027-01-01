"""Reproduce the deterministic 100-customer extract from downloaded BankCorp CSVs.
Usage: python extract_sample.py /path/to/original/Data
No names, email addresses, phone numbers or DOB are copied.
"""
import csv,sys,collections,random
from pathlib import Path
from decimal import Decimal,ROUND_HALF_UP
from datetime import date
RAW=Path(sys.argv[1]) if len(sys.argv)>1 else Path('raw')
OUT=Path(__file__).parent/'data'
OUT.mkdir(exist_ok=True)
def rows(name):
 with (RAW/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:yield from csv.DictReader(f)
def write(name,fields,data):
 with (OUT/(name+'.csv')).open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fields);w.writeheader();w.writerows(({k:r[k] for k in fields} for r in data))
def cents(x):return int((Decimal(str(x))*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
def inperiod(d):return '2025-01-01'<=d<='2025-12-31'
customers={r['customer_id']:r for r in rows('customers')}
home={}
for r in rows('accounts'):
 c=r['customer_id']
 if r['open_date']<='2025-01-01' and (c not in home or int(r['account_id'])<int(home[c]['account_id'])):home[c]=r
cards={r['card_id']:r for r in rows('cards') if r['customer_id'] in home}
loans={r['loan_id']:r for r in rows('loans') if r['customer_id'] in home and r['start_date']<='2025-12-31'}
pays=collections.defaultdict(list)
for r in rows('loan_payments'):
 l=loans.get(r['loan_id'])
 if l and inperiod(r['payment_date']) and r['payment_date']>=l['start_date']:
  pays[l['customer_id']].append(r)
tx=collections.defaultdict(list)
for r in rows('card_transactions'):
 c=cards.get(r['card_id'])
 if c and inperiod(r['txn_date']) and r['txn_date']>=c['issue_date'] and c['customer_id'] in pays:
  tx[c['customer_id']].append(r)
eligible=sorted(set(pays)&set(tx),key=int)
rng=random.Random(42); sample=sorted(rng.sample(eligible,100),key=int)
selected=set(sample)
print('Eligible',len(eligible),'selected',len(sample))
# Source credit score has no observation date; use it as a reference only.
write('customers',['customer_id','occupation','annual_income','credit_score','home_branch_id'],[
 {**customers[c],'home_branch_id':home[c]['branch_id']} for c in sample])
# Generate clearly labeled risk snapshots for historical illustration, not observed score history.
risk=[]
for c in sample:
 score=int(customers[c]['credit_score'])
 for dt,delta in [('2025-01-01',0),('2025-07-01',(-85 if int(c)%3==0 else 75 if int(c)%3==1 else 0))]:
  risk.append(dict(customer_id=c,effective_date=dt,credit_score=max(300,min(850,score+delta)),provenance='SIMULATED_FROM_UNDATED_SOURCE_SCORE'))
write('risk_snapshots',['customer_id','effective_date','credit_score','provenance'],risk)
txrows=[]
for c in sample:
 for r in tx[c]:
  txrows.append(dict(**r,customer_id=c,branch_id=home[c]['branch_id'],amount_cents=cents(r['amount'])))
write('transactions',['card_txn_id','customer_id','branch_id','txn_date','merchant_category','amount_cents','is_fraud'],txrows)
# Include all selected customers' loans as source snapshot; payment analysis uses 2025 only.
loanrows=[r for r in loans.values() if r['customer_id'] in selected]
write('loans',['loan_id','customer_id','branch_id','loan_type','loan_amount','start_date','status'],loanrows)
payrows=[r for c in sample for r in pays[c]]
for r in payrows:
 for col in ['amount_paid','principal_component','interest_component']:r[col+'_cents']=cents(r[col])
 # Normalize amount to exact rounded component total; original differences are rounding only.
 r['amount_paid_cents']=r['principal_component_cents']+r['interest_component_cents']
write('loan_payments',['payment_id','loan_id','payment_date','amount_paid_cents','principal_component_cents','interest_component_cents','late_payment_flag'],payrows)
branch_ids=set(r['branch_id'] for r in loanrows+txrows)
write('branches',['branch_id','branch_name','city','state'],[r for r in rows('branches') if r['branch_id'] in branch_ids])
# Profit contribution for the sampled portfolio only, not complete branch statements.
# Direct costs: explicit simulated amounts per active branch-month. No source operating costs exist.
activity=collections.Counter((r['branch_id'],r['txn_date'][:7]) for r in txrows)
for r in payrows:activity[(loans[r['loan_id']]['branch_id'],r['payment_date'][:7])]+=1
write('branch_costs',['branch_id','month','operating_cost_cents','provenance'],[
 dict(branch_id=b,month=m,operating_cost_cents=5000+250*n+int(b)%13*100,provenance='SIMULATED_COST_MODEL') for (b,m),n in sorted(activity.items())])
print('Transactions',len(txrows),'Payments',len(payrows),'Loans',len(loanrows),'Branches',len(branch_ids),'Active branch-months',len(activity))
