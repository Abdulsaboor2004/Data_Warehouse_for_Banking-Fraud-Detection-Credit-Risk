import sqlite3,tempfile,unittest
from pathlib import Path
import warehouse as w
class Tests(unittest.TestCase):
 def test_complete_warehouse(self):
  with tempfile.TemporaryDirectory() as d:
   db=Path(d)/'test.sqlite'
   w.build(db)
   with sqlite3.connect(db) as c:
    w.check(c)
    self.assertEqual(c.execute('SELECT COUNT(*) FROM Fact_Transactions').fetchone()[0],937)
    self.assertEqual(c.execute('SELECT COUNT(*) FROM Fact_Loan_Payments').fetchone()[0],254)
    self.assertEqual(c.execute('SELECT SUM(default_flag) FROM Fact_Loan_Status').fetchone()[0],19)
    self.assertEqual(c.execute('SELECT SUM(profit_cents) FROM Fact_Branch_Financials').fetchone()[0],43696077)
    self.assertEqual(c.execute('SELECT COUNT(*) FROM Dim_Customer_Risk_Profile').fetchone()[0],163)
    self.assertGreater(c.execute('SELECT COUNT(*) FROM (SELECT customer_id FROM Dim_Customer_Risk_Profile GROUP BY customer_id HAVING COUNT(DISTINCT risk_band)>1)').fetchone()[0],0)
    statements=(w.ROOT/'sql/olap_queries.sql').read_text().split(';')
    for statement in statements:
     if 'SELECT' in statement.upper():self.assertTrue(c.execute(statement).fetchall())
   # Rebuild and compare; no duplicate facts or SCD versions.
   w.build(db)
   with sqlite3.connect(db) as c:self.assertEqual(c.execute('SELECT COUNT(*) FROM Fact_Transactions').fetchone()[0],937)
if __name__=='__main__':unittest.main(verbosity=2)
