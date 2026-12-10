# المختبرات

ستة عشر مختبرًا، صفحة لكل منها (`D1_*.html` و`D2_*.html`)، وتعمل كلها على جدول بيانات وملفات نصية وصور. لا مختبر يستدعي نموذجًا لغويًّا أو خدمة مدفوعة، ولا شيء يُثبَّت على جهاز المشارك.

| المختبر | الصفحة | يبدأ من | الحل |
|---|---|---|---|
| 1.1 أربع حالات نشر | `D1_1_deployments.html` | `files/deployments/` | `solutions/D1_1_deployments.md` |
| 1.2 وسم الصور 1 | `D1_2_label_part1.html` | `files/inspection/` | `solutions/D1_2_label_part1.md` |
| 1.3 وسم الصور 2 والاتفاق | `D1_3_label_part2.html` | `files/start/reference_labels.csv` | `solutions/D1_3_label_part2.md` |
| 1.4 جدول الأخطاء | `D1_4_error_table.html` | `files/inspection/model_scores.csv` | `solutions/D1_4_error_table.md` |
| 1.5 التكلفة ونقطة التشغيل | `D1_5_cost_operating_point.html` | `files/start/rates_by_threshold.csv` | `solutions/D1_5_cost_operating_point.md` |
| 1.6 قراءة التنبؤات | `D1_6_read_forecasts.html` | `files/engines/` | `solutions/D1_6_read_forecasts.md` |
| 1.7 المحفّز أمام الجدول | `D1_7_trigger_vs_schedule.html` | `files/engines/` | `solutions/D1_7_trigger_vs_schedule.md` |
| 1.8 ادعاء توفير الطاقة | `D1_8_energy_claim.html` | `files/energy/` | `solutions/D1_8_energy_claim.md` |
| 2.1 تدقيق الفئات | `D2_1_audit_classes.html` | `files/quality/` | `solutions/D2_1_audit_classes.md` |
| 2.2 تدقيق الوسوم | `D2_2_audit_labels.html` | `files/quality/` | `solutions/D2_2_audit_labels.md` |
| 2.3 الانحراف والتغييرات | `D2_3_audit_drift.html` | `files/quality/` | `solutions/D2_3_audit_drift.md` |
| 2.4 مذكرة الجاهزية | `D2_4_readiness_note.html` | `files/start/audit_findings.csv` | `solutions/D2_4_readiness_note.md` |
| 2.5 مراجعة RC-2 (1) | `D2_5_rc2_reassessment.html` | `files/robot/` | `solutions/D2_5_rc2_reassessment.md` |
| 2.6 مراجعة RC-2 (2) | `D2_6_rc2_stop_authority.html` | `files/robot/` | `solutions/D2_6_rc2_stop_authority.md` |
| 2.7 تقييم حالات الاستخدام | `D2_7_score_use_cases.html` | `files/map/` | `solutions/D2_7_score_use_cases.md` |
| 2.8 الخريطة في صفحة | `D2_8_one_page_map.html` | `files/start/map_scored.csv` | `solutions/D2_8_one_page_map.md` |

كل مختبر يبدأ من ملفات جاهزة في `files/`، ومن لم يكمل مختبرًا سابقًا يبدأ التالي من `files/start/`.

## التحقق من الحلول

`solutions/check.py` يعيد حساب كل رقم في الحلول من ملفات `files/` ويقارنه بـ`solutions/key.json`. يحتاج Python 3.11 أو أحدث، ولا مكتبات:

```
uv run labs/solutions/check.py          # المختبرات كلها
uv run labs/solutions/check.py 1.5 2.3  # مختبرات بعينها
```

آخر تشغيل في بناء المقرر: `16 of 16 labs PASS`. مفتاح الإجابات كله في صفحة واحدة: `solutions/answer_key.md`.

## إعادة توليد الملفات

`_tools/prepare_files.py` يبني `files/` كلها و`solutions/key.json` ببذور ثابتة، فالناتج نفسه في كل مرة. يقرأ المجموعتين العامتين من مجلد خارج المقرر:

```
uv run labs/_tools/prepare_files.py --raw <folder with CMAPSSData/>
uv run labs/_tools/prepare_files.py --only inspection
```

الأمر الثاني يعيد رسم صور الفحص الاصطناعية (`_tools/nut_images.py`) وحساب المختبرات 1.2 إلى 1.5، ولا يحتاج بيانات خارجية.

- NASA C-MAPSS: https://data.nasa.gov/dataset/cmapss-jet-engine-simulated-data ، ملفا train_FD001.txt وtrain_FD003.txt.

النصوص الاصطناعية (الشركة والأشخاص والمورّدون والسجلات والطلبات) في `_tools/case_texts.py`.

## الذكاء الاصطناعي في المختبرات

- دون مساعد: الوسم (1.2 و1.3) ومراجعة الخلية (2.5 و2.6).
- مساعد مرشد: 1.1 و1.4 إلى 1.8 و2.1 إلى 2.4.
- مساعد كامل مع سطر إفصاح: 2.7 و2.8.

لم يُشغَّل أي مختبر على نموذج لغوي في بناء المقرر، ولا يحتاج أي منها نموذجًا: «نموذج بصر» درجات حُسبت مرة واحدة في التوليد بطريقة بسيطة (ميزات لون وشكل وأقرب ثلاثة جيران على 127 صورة سليمة اصطناعية)، و«تنبؤات العمر المتبقي» نموذج خطي حُسب على 60 محركًا من FD001.

## الرخص

- صور الفحص: اصطناعية رسمها المقرر، جزء من مواده بلا رخصة طرف آخر. التفاصيل في `files/inspection/README.txt`.
- NASA C-MAPSS: بيانات حكومية أمريكية منشورة للعموم. المرجع: Saxena et al., 2008, doi:10.1109/PHM.2008.4711414.
- كل ما عدا ذلك في `files/` اصطناعي كُتب لهذا المقرر.
