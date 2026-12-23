# نشر إضافة المتصفح في المتاجر

الملفات تُبنى مع كل إصدار (وتُرفق بصفحة الإصدار):
`MO-Downloader-Extension-X.Y-chrome.zip` · `-edge.zip` · `-firefox.zip` — أو محلياً: `python build-kit/package_extension.py`.
صفحة الخصوصية: https://github.com/mhassoun500/mo-downloader/blob/main/docs/privacy.md
الصور: `docs/store/` (‏1280×800 ولوحة 440×280).

## المتاجر

| المتجر | الرسوم | الملف | ملاحظات |
|---|---|---|---|
| Chrome Web Store — https://chrome.google.com/webstore/devconsole | 5 دولارات مرة واحدة | `-chrome.zip` | المتجر يمنع التنزيل من يوتيوب عبر الإضافات، فهذه النسخة لا تعمل على صفحات يوتيوب وتطلب لصق الرابط في البرنامج. لا يُروَّج لأدوات تنزيل الفيديو في واجهة المتجر. |
| Microsoft Edge Add-ons — https://partner.microsoft.com/dashboard/microsoftedge | مجاني | `-edge.zip` | النسخة الكاملة. |
| Firefox Add-ons — https://addons.mozilla.org/developers/ | مجاني | `-firefox.zip` | تجتاز فحص Mozilla (web-ext lint) بلا أخطاء ولا تحذيرات؛ يُطلب الكود المصدري أحياناً: رابط المستودع. |

بعد النشر: ضع المعرّف الذي يعطيه Chrome/Edge للإضافة في `browser-extension/store-ids.json` حتى يشغّل البرنامج
نفسه من نسخة المتجر (مساعد native messaging يقبل المعرّفات المذكورة فيه).

## نص الصفحة

**الاسم:** MO Downloader

**الوصف القصير (عربي):** نزّل الفيديو والصوت والصور من الصفحات بضغطة عبر برنامج MO Downloader على جهازك.

**Short description (English):** Download video, audio and images from web pages in one click through the MO Downloader app on your computer.

**الوصف الكامل (عربي):**
إضافة مرافقة لبرنامج MO Downloader المجاني على ويندوز وماك ولينكس. يظهر شعار البرنامج فوق أي فيديو أو صورة؛
اضغطه واختر الجودة فيبدأ التنزيل في البرنامج. وتلتقط الإضافة البث الذي تشغّله الصفحة لتنزيله حتى من المواقع التي
لا يدعمها البرنامج مباشرة، ويمكنها تمرير تنزيلات المتصفح الكبيرة إليه.
- كل شيء يجري على جهازك: لا خادم، لا إعلانات، لا تتبّع.
- تتطلب برنامج MO Downloader: https://github.com/mhassoun500/mo-downloader/releases/latest
- لا تتجاوز حماية المحتوى المدفوع (DRM).

**Full description (English):**
Companion to the free MO Downloader app for Windows, macOS and Linux. The app's logo appears over any video or
image; press it, pick a quality, and the download starts in the app. The extension also catches the streams a page
plays, so downloads work even where the app has no dedicated support, and it can hand large browser downloads to the app.
- Everything stays on your computer: no server, no ads, no tracking.
- Requires the MO Downloader app: https://github.com/mhassoun500/mo-downloader/releases/latest
- Does not bypass paid-content protection (DRM).

**التصنيف / Category:** Productivity / Tools

## تبرير الصلاحيات (يطلبه متجر Chrome)
- **host permissions (<all_urls>):** the download button over videos and images must appear on any site the user visits.
- **webRequest:** to list the media streams the open page plays, so the user can download them.
- **cookies:** sent only to the local app, only for sites that require login; can be turned off by the user.
- **downloads:** optional hand-off of large browser downloads to the local app (off by default).
- **nativeMessaging:** starts the locally installed MO Downloader app when it is needed.
- **contextMenus, storage, activeTab:** right-click menu, settings, the open tab.
- **Single purpose:** sending downloads from the browser to the user's own MO Downloader app.
- **Data use:** no data leaves the device; nothing is sold or transferred.
