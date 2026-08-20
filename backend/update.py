import sqlite3
conn = sqlite3.connect('eldercare.db')
conn.execute("UPDATE patients SET caregiver_phone='+918890117153', caregiver_name='Mam' WHERE id=3")
conn.commit()
conn.close()
print('Done!')
```
import sqlite3
conn = sqlite3.connect('eldercare.db')
conn.execute("UPDATE patients SET caregiver_phone='+918890117153', caregiver_name='Mam' WHERE id=3")
conn.commit()
conn.close()
print('Done!')



