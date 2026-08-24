# دليل نشر Habit & Task Tracker على استضافة دائمة (مجانية) — Render.com

المشروع جاهز 100% للنشر (تم اختباره فعليًا). اتبع الخطوات دي بالظبط وهتاخد لينك دائم زي:
`https://habit-tracker-xxxx.onrender.com`

---

## الخطوة 1: فك الضغط وارفعه على GitHub
1. فك ضغط ملف `habit_task_tracker.zip`.
2. اعمل حساب مجاني على https://github.com (لو مش عندك).
3. اعمل Repository جديد (اسمه مثلاً `habit-tracker`) → اختار **Public** أو **Private**.
4. ارفع كل ملفات المشروع (اسحب المجلد كامل في صفحة "Add file → Upload files" على GitHub)، أو لو بتستخدم Git من الترمينال:
   ```bash
   cd task_tracker
   git init
   git add .
   git commit -m "Initial commit"
   git branch -M main
   git remote add origin https://github.com/USERNAME/habit-tracker.git
   git push -u origin main
   ```

## الخطوة 2: اعمل حساب على Render
1. روح على https://render.com واعمل حساب (تقدر تدخل بحساب GitHub مباشرة).
2. من الداشبورد اضغط **New +** → **Web Service**.
3. اربط حساب GitHub بتاعك واختار الـ Repository اللي رفعته.

## الخطوة 3: إعدادات النشر
Render هيكتشف تلقائيًا إنه مشروع Python، لكن تأكد من الإعدادات دي:
- **Name**: أي اسم تحبه (هيبقى جزء من اللينك)
- **Region**: اختار الأقرب ليك
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `gunicorn app:app`
- **Instance Type**: اختار **Free**

## الخطوة 4: متغير SECRET_KEY (مهم للأمان)
في تبويب **Environment** بالمشروع على Render، ضيف متغير:
- Key: `SECRET_KEY`
- Value: أي نص عشوائي طويل (مثلاً: `k29Jd82hsKa93Ls7Zq1XmPq`)

## الخطوة 5: اضغط Deploy
اضغط **Create Web Service**. Render هيبني وينشر الموقع تلقائيًا (بياخد 2-3 دقايق).
بعد ما يخلص هتلاقي لينك دائم زي:
```
https://habit-tracker-xxxx.onrender.com
```
هو ده اللي تبعته لأصحابك — شغال 24 ساعة ومن أي جهاز.

---

## ملاحظات مهمة
- **الخطة المجانية على Render**: السيرفر "بينام" لو محدش استخدمه لمدة 15 دقيقة، وأول طلب بعد كده بياخد ~30 ثانية يفتح. لو عايز الموقع يفضل شغال طول الوقت بدون تأخير، هتحتاج خطة مدفوعة (7$/شهر) أو تستخدم بديل زي Railway / Fly.io.
- **قاعدة البيانات (SQLite)**: في الخطة المجانية من Render، أي ملف بيتخزن بيتمسح لو السيرفر اتعاد تشغيله (Redeploy). لو عايز البيانات تفضل محفوظة بشكل دائم مع نمو عدد المستخدمين، قولّي وهرفعلك نفس المشروع لكن بقاعدة بيانات PostgreSQL (مجانية على Render برضه) بدل SQLite.
- بدائل استضافة مجانية تانية لنفس المشروع: **Railway.app**، **PythonAnywhere**، **Fly.io** — نفس الخطوات تقريبًا.

## تشغيل المشروع محليًا للتجربة قبل الرفع
```bash
cd task_tracker
pip install -r requirements.txt
python app.py
```
افتح المتصفح على: `http://localhost:5000`
