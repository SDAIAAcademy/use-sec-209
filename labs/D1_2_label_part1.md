---
course: "الذكاء الاصطناعي في التصنيع والصناعة"
code: "USE-SEC-209"
version: "2027.1.0"
lab: "1.2"
language: "ar"
view: "trainee"
source: "https://sdaiaacademy.github.io/use-sec-209/labs/D1_2_label_part1.html"
---

# المختبر 1.2 · وسم الصور N001 إلى N120

تسِم 120 صورة اصطناعية لصواميل الخط N: سليمة أو معيبة ونوع العيب، بدليل وسم المصنع ودون ذكاء اصطناعي، وتعلّم ما ترددت فيه.

اليوم 1 · الجلسة 2: وسم صور الفحص

### ستخرج من هذا المختبر بـ

- وسوم 120 صورة في `labels_template.csv`: سليمة أو معيبة، ونوع العيب، وعلامة التردد.
- عدد ما وسمته معيبًا ومترددًا، ومتوسط ثوانيك لكل صورة.

## ما تحتاجه

[**inspection/labelling_guide.txt**دليل الوسم: الأنواع الأربعة وقواعد التردد](https://sdaiaacademy.github.io/use-sec-209/labs/files/inspection/labelling_guide.txt) [**inspection/sheets/guide_G1-G8.jpg**أمثلة الدليل: صورتان لكل نوع عيب، ليستا من الصور المئتين (وهي منفردة في guide/)](https://sdaiaacademy.github.io/use-sec-209/labs/files/inspection/sheets/guide_G1-G8.jpg) [**sheets/sheet_1_N001-N050.jpg**ورقة الصور 1](https://sdaiaacademy.github.io/use-sec-209/labs/files/inspection/sheets/sheet_1_N001-N050.jpg) [**sheets/sheet_2_N051-N100.jpg**ورقة الصور 2](https://sdaiaacademy.github.io/use-sec-209/labs/files/inspection/sheets/sheet_2_N051-N100.jpg) [**sheets/sheet_3_N101-N150.jpg**ورقة الصور 3 (حتى N120)](https://sdaiaacademy.github.io/use-sec-209/labs/files/inspection/sheets/sheet_3_N101-N150.jpg) [**inspection/images/N001.jpg**الصور منفردة بحجم 256 نقطة، لمن يكبّر صورة: غيّر الرقم في العنوان (N001 إلى N200)](https://sdaiaacademy.github.io/use-sec-209/labs/files/inspection/images/N001.jpg) [**inspection/labels_template.csv**جدول الوسم الفارغ](https://sdaiaacademy.github.io/use-sec-209/labs/files/inspection/labels_template.csv)

الصور اصطناعية رسمها المقرر نفسه ببذرة ثابتة، فيها عيوب مزروعة بدرجات مختلفة من الوضوح، وتنوب عن صواميل الخط N. التفاصيل في `files/inspection/README.txt`.

> **دون ذكاء اصطناعي.** الوسم حكم المفتش. لا ترفع صورة إلى مساعد ولا تسأله عنها: الوسوم التي ستُقاس عليها النماذج لاحقًا يجب أن تكون حكمك أنت.

## الطريقتان

**ورقة الصور وجدول البيانات (لا تثبيت):** افتح ورقة الصور على نصف الشاشة، و**labels_template.csv** على النصف الآخر. في عمود `label` اكتب `ok` أو `defect`، وفي `defect_type` أحد `bent` و`color` و`flip` و`scratch`، وفي `unsure` اكتب `y` إن ترددت.

**أداة وسم (Label Studio أو CVAT):** أنشئ مشروع تصنيف صور بخمس فئات (`ok` والأنواع الأربعة)، وارفع مجلد `images/`، ثم صدّر الوسوم ملف CSV وانسخها إلى الجدول. الإعداد يأخذ دقائق: استعملها إن كانت جاهزة على جهازك.

## الخطوات

### 1 · اقرأ دليل الوسم وانظر أمثلة الأنواع الأربعة 4 د

انظر الصور الثماني في ورقة أمثلة الدليل **guide_G1-G8.jpg**، واقرأ القاعدة 1: لمعة الضوء ليست عيبًا. شغّل مؤقت هاتفك قبل الخطوة التالية.

### 2 · سِم الصور N001 إلى N060 9 د

صورة واحدة كل ثماني ثوانٍ تقريبًا. لا تعد إلى صورة وسمتها. ما ترددت فيه أكثر من خمس ثوانٍ: الوسم الأقرب و`y`.

### 3 · سِم الصور N061 إلى N120 9 د

الإيقاع نفسه. لاحظ متى يبدأ التعب: هل يزيد ترددك في آخر الصفوف؟

### 4 · عُدّ المعيبة والمترددة واحسب ثوانيك لكل صورة 3 د

```
# ملف: labels_template.csv
defects   =COUNTIF(B2:B121, "defect")
unsure    =COUNTIF(D2:D121, "y")
seconds   = total seconds / 120
```

اكتب الأرقام الثلاثة. احفظ الملف باسمك: يعود في المختبر 1.3.

### ✱ تمرين إضافي

افتح الصور العشر الأولى في أداة وسم (Label Studio أو CVAT) وقارن الوقت بورقة الصور.

## أسئلة تحقق

1. كم صورة وسمتها معيبة من 120؟ وكم علّمت مترددة؟
2. أي نوع عيب كان أصعب عليك، ولماذا؟
3. بإيقاعك اليوم، كم ساعة يحتاج مفتش لوسم 5,000 صورة لتدريب نموذج؟
