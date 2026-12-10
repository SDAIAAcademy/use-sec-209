---
course: "الذكاء الاصطناعي في التصنيع والصناعة"
code: "USE-SEC-209"
version: "2027.1.0"
lab: "1.3"
language: "ar"
view: "trainee"
source: "https://sdaiaacademy.github.io/use-sec-209/labs/D1_3_label_part2.html"
---

# المختبر 1.3 · وسم N121 إلى N200 والمقارنة بمفتشَين

تسِم 80 صورة، ثم تقارن وسوم مفتشَين في المصنع على الصور المئتين: الاتفاق الكلي، والاتفاق على العيوب، والفئة التي يختلفان فيها.

اليوم 1 · الجلسة 3: اختلاف المفتشين

### ستخرج من هذا المختبر بـ

- وسوم الصور N121 إلى N200.
- نسبة اتفاق المفتشَين A وB على الصور المئتين، ونسبة اتفاقهما على العيوب وحدها، والفئة التي يتركز فيها خلافهما.
- قاعدة مقترحة للفصل في الخلاف.

## ما تحتاجه

[**sheets/sheet_3_N101-N150.jpg**ورقة الصور 3 (من N121)](https://sdaiaacademy.github.io/use-sec-209/labs/files/inspection/sheets/sheet_3_N101-N150.jpg) [**sheets/sheet_4_N151-N200.jpg**ورقة الصور 4](https://sdaiaacademy.github.io/use-sec-209/labs/files/inspection/sheets/sheet_4_N151-N200.jpg) [**inspection/labels_template.csv**جدولك من المختبر 1.2، أو نسخة فارغة](https://sdaiaacademy.github.io/use-sec-209/labs/files/inspection/labels_template.csv) [**inspection/inspector_a_labels.csv**وسوم المفتش A للصور المئتين](https://sdaiaacademy.github.io/use-sec-209/labs/files/inspection/inspector_a_labels.csv) [**inspection/inspector_b_labels.csv**وسوم المفتش B للصور المئتين](https://sdaiaacademy.github.io/use-sec-209/labs/files/inspection/inspector_b_labels.csv)

المفتشان A وB اصطناعيان: وسومهما مولّدة من الوسوم المرجعية بأخطاء مزروعة. لا يحتاج المختبر نتيجة المختبر 1.2: من لم يكمله يبدأ بنسخة فارغة.

> **دون ذكاء اصطناعي** في وسم الصور. في الحساب تستطيع أن تسأل مساعدًا عن صيغة.

## الخطوات

### 1 · سِم الصور N121 إلى N200 9 د

كما في المختبر 1.2: الوسم، ونوع العيب، و`y` للتردد.

### 2 · احسب اتفاق المفتشين A وB كليًّا وعلى العيوب 6 د

انسخ عمود `label` من الملفين جنبًا إلى جنب (الصفوف بترتيب الصور نفسه).

```
# ملف: A in B:C, B in D:E
same       =SUMPRODUCT(--(B2:B201=D2:D201))
either     =SUMPRODUCT(--((B2:B201="defect")+(D2:D201="defect")>0))
both       =COUNTIFS(B2:B201, "defect", D2:D201, "defect")
agreement           = same / 200
defect agreement    = both / either
```

### 3 · عُدّ الخلافات بحسب الفئة 3 د

في كل صف اختلفا فيه، الفئة هي ما كتبه من قال `defect`. صفِّ الصفوف المختلفة وعُدّها بحسب الفئة.

### 4 · قارن وسومك بوسوم A وB على صورك 2 د

على الصور N121 إلى N200: كم صورة خالفت فيها A؟ وكم خالفت B؟ إلى أيهما أنت أقرب؟

### ✱ تمرين إضافي

اكتب قاعدة فصل في الخلاف من سطرين: من يحكم، وعلى أي دليل.

## أسئلة تحقق

1. ما نسبة اتفاق A وB على الصور المئتين؟ وما نسبة اتفاقهما على العيوب وحدها؟
2. لماذا تبدو النسبة الأولى أعلى من الثانية؟
3. في أي فئة يتركز الخلاف؟ وماذا يعني ذلك لنموذج يُدرَّب على وسوم B؟
