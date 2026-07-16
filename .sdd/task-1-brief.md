### Task 1: Model Extension

**Files:**
- Modify: `backend/emergencies/models.py`

**Interfaces:**
- Produces: `Incidente` model with `fuente_url` and `fuente_tipo`.

- [ ] **Step 1: Add fields to Incidente model**

```python
# In backend/emergencies/models.py
class Incidente(models.Model):
    # ... existing fields ...
    fuente_url = models.URLField(max_length=500, null=True, blank=True, db_index=True)
    fuente_tipo = models.CharField(max_length=50, null=True, blank=True)
```

- [ ] **Step 2: Create and apply migration**

Run: `sudo docker compose run --rm web python manage.py makemigrations emergencies`
Run: `sudo docker compose run --rm web python manage.py migrate`

- [ ] **Step 3: Verify fields in shell**

Run: `sudo docker compose run --rm web python manage.py shell -c "from emergencies.models import Incidente; print(Incidente._meta.get_field('fuente_url'))"`
Expected: Field object printed.

- [ ] **Step 4: Commit**

```bash
git add backend/emergencies/models.py
git commit -m "feat: add source tracking to Incidente model"
```
