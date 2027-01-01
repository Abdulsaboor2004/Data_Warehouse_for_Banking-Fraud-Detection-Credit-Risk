"""Rebuildable, standard-library-only data warehouse. Python 3.9+."""
import argparse,csv,sqlite3,json
from pathlib import Path
from datetime import date,timedelta
from collections import defaultdict
from decimal import Decimal,ROUND_HALF_UP
ROOT=Path(__file__).resolve().parent
DEFAULT=ROOT/'banking.sqlite'
def read(n):
 with (ROOT/'data'/f'{n}.csv').open(newline='',encoding='utf-8') as f:yield from csv.DictReader(f)
def key(d):return int(d.replace('-',''))
def band(s):return 'HIGH' if s<580 else 'MEDIUM' if s<670 else 'LOW'
def money(s):return int((Decimal(s)*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
def build(db):
 # Build on a temporary file and atomically replace only after checks pass.
 tmp=db.with_suffix('.building.sqlite')
 if tmp.exists():tmp.unlink()
 c=sqlite3.connect(tmp);c.execute('PRAGMA foreign_keys=ON')
 try:
  c.executescript((ROOT/'sql/schema.sql').read_text())
  with c:
   dates=[date(2025,1,1)+timedelta(days=i) for i in range(365)]
   c.executemany('INSERT INTO Dim_Date VALUES(?,?,?,?,?,?)',[(key(d.isoformat()),d.isoformat(),d.year,(d.month-1)//3+1,d.month,d.day) for d in dates])
   c.executemany('INSERT INTO Dim_Branch VALUES(?,?,?,?)',[(int(r['branch_id']),r['branch_name'],r['city'],r['state']) for r in read('branches')])
   customers={int(r['customer_id']):r for r in read('customers')}
   snapshots=defaultdict(list)
   for r in read('risk_snapshots'):snapshots[int(r['customer_id'])].append(r)
   for cid,items in sorted(snapshots.items()):
    old=None
    for r in sorted(items,key=lambda x:x['effective_date']):
     score=int(r['credit_score']);dt=r['effective_date']
     if old and old[1]==score:continue
     if old:c.execute('UPDATE Dim_Customer_Risk_Profile SET valid_to=?,is_current=0 WHERE risk_key=?',(dt,old[0]))
     p=customers[cid]
     cur=c.execute('INSERT INTO Dim_Customer_Risk_Profile(customer_id,occupation,annual_income,credit_score,risk_band,valid_from,valid_to,is_current,provenance) VALUES(?,?,?,?,?,?,NULL,1,?)',(cid,p['occupation'],float(p['annual_income']),score,band(score),dt,r['provenance']))
     old=cur.lastrowid,score
   def risk(cid,dt):
    result=c.execute('SELECT risk_key FROM Dim_Customer_Risk_Profile WHERE customer_id=? AND valid_from<=? AND (valid_to IS NULL OR valid_to>?)',(cid,dt,dt)).fetchall()
    if len(result)!=1:raise ValueError(f'Invalid risk lookup {cid} {dt}: {result}')
    return result[0][0]
   tx=list(read('transactions'))
   cats={v:i+1 for i,v in enumerate(sorted({x['merchant_category'] for x in tx}))}
   c.executemany('INSERT INTO Dim_Category VALUES(?,?)',[(i,v) for v,i in cats.items()])
   for r in tx:
    cid=int(r['customer_id']);dt=r['txn_date']
    c.execute('INSERT INTO Fact_Transactions VALUES(?,?,?,?,?,?,?,?)',(int(r['card_txn_id']),key(dt),int(r['branch_id']),risk(cid,dt),cats[r['merchant_category']],int(r['amount_cents']),int(r['is_fraud']),'BANKCORP_CARD_TXN_HOME_BRANCH_ATTRIBUTION'))
   loans={int(r['loan_id']):r for r in read('loans')}
   for lid,r in loans.items():
    c.execute('INSERT INTO Dim_Loan VALUES(?,?,?,?,?,?)',(lid,lid,int(r['customer_id']),r['loan_type'],money(r['loan_amount']),r['start_date']))
    c.execute('INSERT INTO Fact_Loan_Status VALUES(?,?,?,?,?)',(lid,int(r['branch_id']),r['status'],int(r['status'] in ('Defaulted','Written Off')),'BANKCORP_UNDATED_STATUS'))
   for r in read('loan_payments'):
    lid=int(r['loan_id']);l=loans[lid];dt=r['payment_date']
    c.execute('INSERT INTO Fact_Loan_Payments VALUES(?,?,?,?,?,?,?,?,?,?)',(int(r['payment_id']),key(dt),int(l['branch_id']),risk(int(l['customer_id']),dt),lid,int(r['amount_paid_cents']),int(r['principal_component_cents']),int(r['interest_component_cents']),int(r['late_payment_flag']),'BANKCORP_PAYMENT_ROUNDED'))
   # Aggregate each fact separately by branch and month, preventing fact-to-fact fanout.
   t={(b,m):(vol,loss) for b,m,vol,loss in c.execute("SELECT branch_key,substr(full_date,1,7),SUM(CASE WHEN fraud_flag=0 THEN amount_cents ELSE 0 END),SUM(CASE WHEN fraud_flag=1 THEN amount_cents ELSE 0 END) FROM Fact_Transactions JOIN Dim_Date USING(date_key) GROUP BY 1,2")}
   p={(b,m):i for b,m,i in c.execute("SELECT branch_key,substr(full_date,1,7),SUM(interest_cents) FROM Fact_Loan_Payments JOIN Dim_Date USING(date_key) GROUP BY 1,2")}
   for r in read('branch_costs'):
    b=int(r['branch_id']);m=r['month'];cost=int(r['operating_cost_cents'])
    vol,loss=t.get((b,m),(0,0));interest=p.get((b,m),0);fee=(vol*12+500)//1000
    c.execute('INSERT INTO Fact_Branch_Financials VALUES(?,?,?,?,?,?,?,?)',(b,key(m+'-01'),interest,fee,cost,loss,interest+fee-cost-loss,'MIXED_SOURCE_INTEREST_SIMULATED_FEE_COST_LOSS'))
  check(c)
 finally:c.close()
 tmp.replace(db)
def check(c):
 assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
 assert not c.execute('PRAGMA foreign_key_check').fetchall()
 n=lambda q:c.execute(q).fetchone()[0]
 assert n('SELECT COUNT(DISTINCT customer_id) FROM Dim_Customer_Risk_Profile')==100
 assert n('SELECT COUNT(*) FROM Dim_Customer_Risk_Profile WHERE is_current=1')==100
 assert n('SELECT COUNT(*) FROM Dim_Customer_Risk_Profile')>100
 assert n('SELECT COUNT(*) FROM Dim_Customer_Risk_Profile a JOIN Dim_Customer_Risk_Profile b ON a.customer_id=b.customer_id AND a.risk_key<b.risk_key WHERE a.valid_from<COALESCE(b.valid_to,"9999") AND b.valid_from<COALESCE(a.valid_to,"9999")')==0
 for f,src in [('Fact_Transactions','transactions'),('Fact_Loan_Payments','loan_payments'),('Fact_Loan_Status','loans'),('Fact_Branch_Financials','branch_costs')]:
  assert n(f'SELECT COUNT(*) FROM {f}')==sum(1 for _ in read(src))>0
 for f in ['Fact_Transactions','Fact_Loan_Payments']:
  assert n(f'SELECT COUNT(*) FROM {f} f JOIN Dim_Date d USING(date_key) JOIN Dim_Customer_Risk_Profile r USING(risk_key) WHERE d.full_date<r.valid_from OR (r.valid_to IS NOT NULL AND d.full_date>=r.valid_to)')==0
 assert n('SELECT SUM(interest_cents) FROM Fact_Loan_Payments')==n('SELECT SUM(interest_income_cents) FROM Fact_Branch_Financials')
 assert n('SELECT SUM(amount_cents) FROM Fact_Transactions WHERE fraud_flag=1')==n('SELECT SUM(simulated_fraud_loss_cents) FROM Fact_Branch_Financials')
 assert n('SELECT SUM(profit_cents-interest_income_cents-simulated_fee_income_cents+simulated_operating_cost_cents+simulated_fraud_loss_cents) FROM Fact_Branch_Financials')==0
 assert n('SELECT COUNT(*) FROM Fact_Loan_Status WHERE default_flag=1')>0
 print('PASS: source counts, SQLite integrity, foreign keys, SCD2 intervals, profit and fraud reconciliation.')
def report(c):
 def records(q):
  cur=c.execute(q);return [dict(zip([x[0] for x in cur.description],r)) for r in cur.fetchall()]
 metrics={}
 for title,q in [('summary','''SELECT (SELECT COUNT(DISTINCT customer_id) FROM Dim_Customer_Risk_Profile) customers,(SELECT COUNT(*) FROM Fact_Transactions) transactions,(SELECT SUM(fraud_flag) FROM Fact_Transactions) frauds,(SELECT COUNT(*) FROM Fact_Loan_Payments) payments,(SELECT SUM(late_flag) FROM Fact_Loan_Payments) late_payments,(SELECT COUNT(*) FROM Fact_Loan_Status) loans,(SELECT SUM(default_flag) FROM Fact_Loan_Status) defaults,(SELECT COUNT(*) FROM Dim_Customer_Risk_Profile) risk_versions,(SELECT COUNT(*) FROM Fact_Branch_Financials) branch_months,(SELECT COUNT(*) FROM Dim_Branch) branches,(SELECT SUM(profit_cents)/100.0 FROM Fact_Branch_Financials) sample_profit_cu'''),('fraud_by_category','SELECT category,COUNT(*) transactions,SUM(fraud_flag) frauds,ROUND(100.0*SUM(fraud_flag)/COUNT(*),2) fraud_pct FROM Fact_Transactions JOIN Dim_Category USING(category_key) GROUP BY category ORDER BY frauds DESC'),('default_by_branch','SELECT * FROM V_Default_By_Branch ORDER BY loans DESC,branch_name'),('profit_by_branch','SELECT * FROM V_Branch_Profit ORDER BY profit_cu DESC'),('monthly','SELECT * FROM V_Monthly_Aggregate ORDER BY year,month')]:
  vals=records(q);metrics[title]=vals[0] if title=='summary' else vals
  print('\n'+title.upper());print(json.dumps(vals if title=='summary' else vals[:10],indent=2))
 out=ROOT/'output';out.mkdir(exist_ok=True)
 (out/'results.json').write_text(json.dumps(metrics,indent=2),encoding='utf-8')
 for title,rows in metrics.items():
  if isinstance(rows,dict):rows=[rows]
  with (out/(title+'.csv')).open('w',newline='',encoding='utf-8') as f:
   w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
 p=argparse.ArgumentParser();p.add_argument('command',choices=['build','check','report','all'],default='all',nargs='?');p.add_argument('--db',type=Path,default=DEFAULT);a=p.parse_args()
 if a.command in ('build','all'):build(a.db)
 with sqlite3.connect(a.db) as c:
  if a.command in ('check','all'):check(c)
  if a.command in ('report','all'):report(c)
if __name__=='__main__':main()
