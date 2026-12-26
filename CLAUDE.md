# MO Downloader — ملف التسليم لمن يكمل التطوير

اقرأ هذا الملف كاملاً قبل أي عمل، ثم `docs/dev-plan.md` (الخطة والمراحل).

## ما هي الأداة

برنامج شخصي لتنزيل الفيديو والصوت، مبني على yt-dlp، بواجهة ويب عربية (RTL) داخل نافذة خاصة به
(pywebview)، يعمل على ويندوز وماك (Apple Silicon وIntel) ولينكس، ومعه إضافة متصفح.

- الإصدار الحالي: **2.9.4** (رقم الإصدار في ملف `VERSION` فقط — غيّره هناك).
- إضافة المتصفح: **نفس رقم إصدار الأداة دائماً** (طلب صاحبها)؛ يكتبه `src/make.py` في `browser-extension/manifest.json`، فلا تغيّره يدوياً.
- المستودع **عام** (يلزم للتحديث التلقائي): `mhassoun500/mo-downloader` — الفرع `main`. لا تضع فيه أي بيانات خاصة.

## الحالة

| المرحلة | المحتوى | الإصدار |
|---|---|---|
| 1 | التنزيل من مواقع أكثر: سلسلة محاولات (مباشر ← انتحال بصمة المتصفح curl-cffi ← كوكيز المتصفح ← gallery-dl ← البث الملتقط ← البروكسي)، تسجيل البث المباشر، صفحة المواقع المدعومة، تحديث المحرك، تقرير الخطأ، التقاط ترويسات الطلب في الإضافة | 2.5 ✅ |
| 2 | 16 إصلاحاً: حفظ الطابور، إيقاف مؤقت للقوائم والبث المجزّأ، أيقونة الساعة/شريط القوائم، متابعة القنوات حتى آخر فيديو + Shorts والبث، السجل في SQLite، تصنيف الأخطاء، منافذ موحّدة 8765–8774، مساعد native messaging يشغّل البرنامج من الإضافة، فلاتر تمرير التنزيلات، حماية الكوكيز | 2.6 ✅ |
| 3 | مزايا إضافية: تبويب أدوات (ضغط/دقة/قوالب/صوت/فصول) + «بعد التنزيل»، ترجمات + أداة 3D، حد السرعة، الجدولة، قوالب الأسماء، إشعارات، معاينة، الحافظة، الجوال (QR + كلمة مرور)، عربي/إنجليزي، نسخة احتياطية، تحديث ذاتي. مع إصلاح فتح الملفات والشعار على ويندوز | 2.7 ✅ |
| 4 | التوزيع: زر الإضافة بالشعار، ملف ماك موحّد (make_universal.py)، سفاري داخل البرنامج (macpack.py)، حزم المتاجر (package_extension.py + docs/store-listing.md + docs/privacy.md)، CHANGELOG.md وملاحظات الإصدار. التوقيع الرقمي أُلغي بطلب صاحب الأداة | 2.8 ✅ |
| — | إدارة التنزيلات (أفكار من Snigit دون كود): اختيار عناصر القائمة، «جاهز للمونتاج»، ترتيب الطابور وبحثه، التسمية والنقل أثناء التنزيل، استبدال الرابط، Google Drive وDropbox، منع النوم والسكون عند الانتهاء، التقدّم على الأيقونة | 2.9 ✅ |
| — | الإضافة 1.6.0: مفتاح إيقاف كل ما هو تلقائي (manualOnly) وخياران لإيقاف جمع فيديوهات الصفحة (sniff) وتنزيل كل فيديوهاتها بضغطة (allVideos) | 2.9.1 ✅ |

## قواعد العمل (يطلبها صاحب الأداة دائماً)

1. **اكتب له بالعربية دائماً**، حتى الملاحظات القصيرة بين الخطوات وخيارات الأسئلة. وأي كلمة أو مصطلح إنجليزي ضعه **في سطر مستقل لوحده** ثم أكمل العربي في سطر جديد (حتى لا يختل اتجاه النص).
2. كل ملف يُصدر يحمل رقم الإصدار في اسمه:
   `MO-Downloader-X.Y-Setup.exe` و`MO-Downloader-X.Y-mac-arm64.dmg` و`MO-Downloader-X.Y-mac-x64.dmg` و`MO-Downloader-X.Y.zip`.
3. ارفع للمستودع، وابنِ ملفات التثبيت عبر GitHub Actions، وأرسلها له.
4. لا تقل إن شيئاً يعمل إلا بعد تجربته فعلاً، واذكر بوضوح ما لم يُجرَّب على جهاز ويندوز أو ماك حقيقي.
5. أضف لكل ميزة اختباراً آلياً في CI كلما أمكن.
6. ممنوع: تجاوز DRM أو المحتوى المدفوع، البحث عن بروكسي مجاني، خدمات تجاوز الحجب أو VPN. (رُفضت سابقاً ووافق).
7. لا تنسخ كوداً من برنامج Snagit أو غيره (أفكار فقط).
8. نفّذ المراحل بالترتيب، كل مرحلة إصدار مستقل، واسأله قبل الانتقال للتالية.

## بنية المشروع

```
VERSION                    رقم الإصدار (المصدر الوحيد)
src/server.py              الخادم والمنطق كله (Python، ~3200 سطر)
src/page.html              الواجهة (HTML/JS/CSS في ملف واحد)
src/logo.svg, logo-small.svg, logo-mac.svg   الشعار (تصميم «أ» الذي اختاره صاحب الأداة)؛ build-kit/make_icons.py يرسم منها كل الأيقونات
src/logo128.png            الشعار المدمج في البرنامج (ناتج)
src/make.py                يجمع الثلاثة في ملف واحد app/mo_downloader.py ويكتب الإصدار في Info.plist واقرأني
app/mo_downloader.py       الناتج — لا تعدّله يدوياً
browser-extension/         إضافة كروم/إيدج/فايرفوكس (MV3). "key" في manifest يثبّت المعرّف:
                           kfiopiphhapdnaeibmhmdloghbnheeoo (يلزم لمساعد native messaging)
MO Downloader.app/         غلاف ماك لنسخة بايثون (انسخ إليه app/mo_downloader.py و browser-extension بعد البناء)
MO Downloader - Windows.bat, start_linux.sh   مشغّلات نسخة بايثون
build-kit/build.py         بناء PyInstaller + المثبّت (يُشغَّل في CI)
.github/workflows/build.yml  البناء والفحوص لثلاثة أنظمة + الاختبارات
tests/run_tests.py         أكثر من 70 اختباراً شاملاً ضد موقع تجريبي محلي (tests/testsite.py)
tests/ext_test.py          23 اختباراً للإضافة داخل Chromium (Playwright)
tests/ui_test.py           19 اختباراً لواجهة البرنامج داخل Chromium (السحب، الاختيار، التسمية، الإنجليزية)
tests/test_errors.py       اختبارات تصنيف رسائل الخطأ
tests/win_open_test.py     ويندوز فقط (في CI): فتح الملفات، استبدال نسخة بايثون، إصلاح الاختصارات
tests/win_diagnose.py      + .github/workflows/diagnose.yml: يثبّت إصدار ويندوز منشوراً ويلتقط صور الشاشة والأيقونات
src/i18n_en.json           قاموس الإنجليزية (النص العربي ← الإنجليزي)، يُدمج في الواجهة والخادم عبر make.py
docs/dev-plan.md           خطة التطوير والمراحل
```

## الأوامر

```bash
python3 src/make.py app/mo_downloader.py          # بعد أي تعديل في src/
cp app/mo_downloader.py "MO Downloader.app/Contents/Resources/mo_downloader.py"
rm -rf "MO Downloader.app/Contents/Resources/browser-extension" && cp -r browser-extension "MO Downloader.app/Contents/Resources/"

pip install "yt-dlp[default,curl-cffi]" yt-dlp-ejs gallery-dl playwright   # + ffmpeg على النظام
python3 tests/test_errors.py
python3 tests/run_tests.py            # --network يضيف اختبار imgur الحقيقي
python -m playwright install chromium && python3 tests/ext_test.py

# تشغيل يدوي معزول للتجربة
HOME=/tmp/mo-home MD_PORT=8765 MD_NO_WINDOW=1 MD_NO_BROWSER=1 python3 app/mo_downloader.py
```

أوامر خاصة يفهمها البرنامج: `--engine-check FILE` (فحص المحركات)، `--gallery-dl ...` (مع `MO_GDL_OUT`)،
`--background`، ومتغير `MO_SELFTEST=FILE` لفحص النافذة في CI (يكتب `OK gui=... tray=OK reopen=OK`).

## الإصدار وتسليم الملفات

- ملفات كل إصدار: Setup.exe، mac-universal.dmg، mac-arm64.dmg، mac-x64.dmg (للتحديث من 2.7)، المصدر zip،
  وحزم الإضافة MO-Downloader-Extension-X.Y-{chrome,edge,firefox}.zip. أضف قسماً للإصدار في CHANGELOG.md
  (منه يُكتب نص الـRelease تلقائياً عبر build-kit/release_notes.py).
- بعد نشر الإضافة في متجر Chrome/Edge أضف معرّفها في browser-extension/store-ids.json ليعمل مساعد native messaging معها.

- مساحة «ملفات البناء المؤقتة» (artifacts) في حساب GitHub امتلأت سابقاً وتسببت في فشل الرفع.
  الطريقة المعتمدة الآن: **إنشاء Release بوسم `vX.Y`** — البناء يبدأ تلقائياً ويرفق الملفات الثلاثة بالإصدار
  (خطوة «Attach the files to the Release» في build.yml)، ولا تُحسب من تلك المساحة. نجحت مع v2.6.
- إن لم تكن للجلسة صلاحية إنشاء وسم أو Release، اطلب من صاحب الأداة إنشاءه من صفحة Releases.
- ملف المصدر: `git archive --format=zip --prefix="MO Downloader X.Y/" -o MO-Downloader-X.Y.zip HEAD`.
- عند تغيير رقم الإصدار: عدّل `VERSION`، وأضف قسم «جديد في X.Y» أعلى `اقرأني.txt`، ثم شغّل make.py (يحدّث رقم الإضافة أيضاً).

## ملاحظات مهمة

- الواجهة عربية في الأصل؛ الإنجليزية تُترجم وقت العرض من `src/i18n_en.json`. أي نص عربي جديد في page.html أو
  رسائل server.py أضف ترجمته للقاموس، واختبار ext_test يفشل إن بقي نص عربي ظاهر في الواجهة الإنجليزية.
- مشكلة «شعار بايثون + لا يفتح شيء» على ويندوز كانت غالباً من نسخة بايثون (ملف bat) التي تكتب اختصاراً
  بنفس اسم البرنامج على سطح المكتب. من 2.7 البرنامج المثبّت يصلح ذلك تلقائياً، وملف bat يفتح البرنامج المثبّت إن وُجد.
- التحديث التلقائي يقرأ `releases/latest` من GitHub API (يعمل فقط إذا كان المستودع عاماً)، ويثبّت بنفسه عند الفراغ:
  ويندوز بالمثبّت الصامت /RELAUNCH=1، ماك باستبدال الحزمة من dmg، بايثون باستبدال mo_downloader.py. يختبره tests/ci_update_test.py في CI.

- يوتيوب يطلب «تأكيد أنك لست روبوتاً» من خوادم GitHub وخوادم Claude، فلا يمكن التحقق من جودات فوق 720p
  من هناك؛ فحص CI لذلك معلوماتي فقط. على جهاز المستخدم تعيد الأداة المحاولة بكوكيز المتصفح.
- مولّد رموز PO لليوتيوب (bgutil) لم يُضف: تثبيت سكربتاته الخارجية لم يُسمح به في بيئة العمل.
- Google Drive: لا تلتفّ على حد التنزيل اليومي (طلب جزء من الملف يتجاوزه أحياناً، ونحن نطلب الملف كاملاً عمداً لنعرف).
- المعرّف المكرر في page.html يعطّل الزر الثاني بصمت (حدث مع زر «ابدأ» في الأدوات من 2.7 إلى 2.9.2)؛ make.py يرفض ذلك الآن. اختبر كل ميزة بالضغط على زرها في ui_test لا عبر الـAPI وحده.
- صاحب الأداة يريد رقم الإصدار ظاهراً في العنوان دائماً: WINDOW_TITLE في server.py و`__APP_VERSION__` في page.html (يملؤه make.py). عند الإصدار التالي حوّل قسم «القادم» في CHANGELOG.md إلى رقم الإصدار.
- أيقونة ويندوز: للشعار ملف مستقل بجانب البرنامج (LOGO_ICO في server.py وLogoIco في installer.iss). ويندوز يحفظ الأيقونة باسم الملف، فعند تغيير الشعار غيّر رقم الملف في المكانين (make.py يتأكد من تطابقهما). الفحص بصور الشريط: taskbar.yml.
- سفاري لا يدعم native messaging، فيبقى على رابط `mo-downloader://` (رسالة «فتح البرنامج؟»).
- بيانات المستخدم في `~/.media_downloader/` (settings.json، history.db، queue.json، subs، cookies، log.txt).
- لم يُجرَّب شيء على جهاز ويندوز أو ماك حقيقي من قِبل Claude؛ كل الفحوص على أجهزة GitHub ولينكس.
