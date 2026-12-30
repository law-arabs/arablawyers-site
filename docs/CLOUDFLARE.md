# نقل الاستضافة إلى Cloudflare

السبب: حد GitHub Pages غيغابايت واحد، وسياسته تمنع النشاط التجاري الإلكتروني. الموقع نحو 57,800 ملف، فيلزم اشتراك Workers Paid (من 5 دولارات شهريًا، وحده 100,000 ملف؛ المجاني 20,000).

## ما أُعد
- `cloudflare/wrangler.jsonc` و`cloudflare/_headers`: إعداد الاستضافة ورؤوس الأمان. عنوان المعاينة workers.dev لا يُفهرس.
- `cloudflare/worker.js`: يركب صفحات الأحكام `/hukm/<الرقم>` ونصوص بحثها من أجزاء `_site/hk/`، و`cloudflare/bog.js` صفحات أحكام ديوان المظالم `/bog/<المفتاح>` من `_site/bk/` (تجربته محليًا: `npx wrangler@4.177.0 dev --config cloudflare/wrangler.jsonc --local` بعد البناء). وبقية الموقع ملفات ثابتة لا تمر به.
- `.github/workflows/cloudflare.yml`: ينشر مع كل push إلى main، ويتخطى النشر ما لم يُضف السر.
- `tools/pack.py`: بعد البناء يجمع نصوص البحث `/ds/p/` (نحو 32 ألف ملف) في 1,000 جزء `_site/pk/`، ويعيدها العامل بروابطها.
- `tools/check_host.py`: `--limits` لحدود الملفات، و`--room` يفشل بعد النشر إذا زادت الملفات على 90,000 (تنبيه لا يوقف النشر)، و`--manifest` يحفظ بصمات كل روابط sitemap.xml، و`--base <عنوان> --from` يطابقها مع الموقع الحي في مهمة مستقلة عن النشر.

## على صاحب الحساب
1. الاشتراك في Workers Paid من لوحة Cloudflare، في الحساب الذي فيه النطاق arablawyers.xyz.
2. إنشاء رمز API للحساب بصلاحيتي Workers Scripts: Edit وAccount Settings: Read فقط.
3. إضافة السر CLOUDFLARE_API_TOKEN في GitHub (Settings > Secrets and variables > Actions). لا يُرسل الرمز في محادثة ولا يُكتب في ملف. معرّف الحساب ليس سرًّا، وهو في wrangler.jsonc.

## التحويل (تم 23 ديسمبر 2026)
- النطاق محوَّل بمسار (Route) `arablawyers.xyz/*` في لوحة Cloudflare: Workers & Pages > arablawyers-site > Domains. لم تتغير سجلات DNS.
- `www.arablawyers.xyz` يبقى على GitHub Pages الذي يحوّله إلى النطاق الرئيسي.
- يفحص cloudflare.yml الموقع الحي بعد كل نشر، ويطابق كل روابط sitemap.xml مع البناء نفسه. الفحص من بناء محلي مختلف يُظهر «differs» بلا خلل.
- إشعار IndexNow يُرسل من cloudflare.yml بعد النشر على المستضيف الحي.
- نشر Pages (pages.yml) باقٍ نسخةً احتياطية للرجوع، وعليه يعتمد تحويل www. لا يُوقف قبل تحويل www بقاعدة في Cloudflare.

الرجوع: حذف المسار `arablawyers.xyz/*` من الصفحة نفسها، فيعود الموقع إلى GitHub Pages فورًا.
