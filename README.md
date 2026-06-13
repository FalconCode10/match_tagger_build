# ⚽ Match Tagger — Windows EXE Build

## طريقة بناء الـ .exe على GitHub Actions (مجاناً)

### الخطوات:

1. **ارفع المجلد ده على GitHub** كـ repo جديد (يمكن يكون private):
   - `match_tagger.py`
   - `.github/workflows/build.yml`

2. **بعد الرفع** — GitHub هيشغّل الـ workflow تلقائياً.

3. **روح على:**
   ```
   GitHub Repo → Actions → Build Windows EXE → أحدث run → Artifacts
   ```

4. **حمّل `MatchTagger-Windows.zip`** — جوّاه الـ `MatchTagger.exe` الجاهز.

---

## تشغيل الـ workflow يدوياً:
- روح على **Actions** → اختار **Build Windows EXE** → اضغط **Run workflow**

---

## ملاحظات:
- الـ EXE بيشتغل على أي Windows بدون بايثون.
- حجم الـ EXE تقريباً 50-80 MB (بسبب MoviePy + Python مضمنين).
- وقت البناء: ~3-5 دقايق.
