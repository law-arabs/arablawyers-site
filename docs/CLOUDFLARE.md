# نقل الاستضافة إلى Cloudflare

السبب: حد GitHub Pages غيغابايت واحد، وسياسته تمنع النشاط التجاري الإلكتروني. الموقع نحو 57,800 ملف، فيلزم اشتراك Workers Paid (من 5 دولارات شهريًا، وحده 100,000 ملف؛ المجاني 20,000).

## ما أُعد
- `cloudflare/wrangler.jsonc` و`cloudflare/_headers`: إعداد الاستضافة ورؤوس الأمان. عنوان المعاينة workers.dev لا يُفهرس.
- `.github/workflows/cloudflare.yml`: ينشر مع كل push إلى main بالتوازي مع GitHub Pages، ويتخطى النشر ما لم يُضف السر.
- `tools/check_host.py`: `--limits` لحدود الملفات، و`--base <عنوان>` يطابق كل روابط sitemap.xml مع `_site`.

## على صاحب الحساب
1. الاشتراك في Workers Paid من لوحة Cloudflare، في الحساب الذي فيه النطاق arablawyers.xyz.
2. إنشاء رمز API للحساب بصلاحيتي Workers Scripts: Edit وAccount Settings: Read فقط.
3. إضافة السر CLOUDFLARE_API_TOKEN في GitHub (Settings > Secrets and variables > Actions). لا يُرسل الرمز في محادثة ولا يُكتب في ملف. معرّف الحساب ليس سرًّا، وهو في wrangler.jsonc.

## التحويل
1. تشغيل «Deploy to Cloudflare» يدويًا، ثم `python3 tools/check_host.py --base https://<عنوان المعاينة>` على بناء من الإصدار نفسه.
2. حفظ نسخة من سجلات DNS الحالية، وإبقاء سجلات البريد والتوثيق (MX وTXT) كما هي.
3. ربط arablawyers.xyz وwww بالخدمة نطاقًا مخصصًا بدل سجلات GitHub Pages.
4. إعادة الفحص على https://arablawyers.xyz، وتجربة الدخول بالحساب والبحث ولوحة التحرير.
5. بعد ثبات الموقع يُوقف نشر Pages (pages.yml)، ويُنقل إشعار IndexNow إلى cloudflare.yml، وتُحدّث لوحة المالك.

الرجوع: إعادة سجلات DNS المحفوظة. ولذلك يبقى نشر GitHub Pages عاملًا حتى يثبت الموقع الجديد.
