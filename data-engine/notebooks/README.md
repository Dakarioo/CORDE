# Exploration

Ce dossier reste vide pendant la phase 01 : tous les indicateurs sont calculés dans `src/corde/analytics`, où ils sont testés.

Pour explorer Gold depuis un notebook ou un script :

```python
from corde.analytics.gold import connect
from corde.config import Settings

gold = connect(Settings.load().gold_path, read_only=True)
gold.sql("SELECT driver_id, median_ms FROM mart_race_pace ORDER BY median_ms").fetchall()
```

Les méthodes `.pl()` et `.df()` de DuckDB demandent pyarrow ou pandas, qui ne sont pas installés.
