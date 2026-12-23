# المساعد النظامي

عامل Cloudflare يجيب من فهارس الموقع (`/ls/` و`/ds/`) ويطابق كل استشهاد بنصه قبل عرضه. الشرح كله في [docs/ASSISTANT.md](../docs/ASSISTANT.md).

```
npm ci
npm test            # وحدات المنطق، بلا شبكة ولا مفتاح
npm run recall      # قياس الاسترجاع (يحتاج بناء _site)
npm run eval        # قياس الأجوبة بالنموذج، وله كلفة (يحتاج ANTHROPIC_API_KEY)
```
