// قراءة الجواب وهو يُكتب: يُستخرج من JSON غير المكتمل كل فقرة تمت، مع قسمها، حتى تُفحص وتُعرض قبل اكتمال ما بعدها.
// شكل الجواب (ANSWER في prompts.js): {…, sections: [{heading, kind, paragraphs: [{…}]}]}، فالفقرة كائن على العمق الخامس.

/** يعيد دالة تستقبل أجزاء النص (أو null لبدء محاولة جديدة)، وتستدعي on({section, heading, kind, paragraph}). */
export function paragraphs(on) {
  let text = "", i = 0, stack = [], inside = false, escaped = false, section = -1;
  return (delta) => {
    if (delta === null) { text = ""; i = 0; stack = []; inside = escaped = false; section = -1; return; }
    text += delta;
    for (; i < text.length; i++) {
      const c = text[i];
      if (inside) { if (escaped) escaped = false; else if (c === "\\") escaped = true; else if (c === '"') inside = false; continue; }
      if (c === '"') inside = true;
      else if (c === "{" || c === "[") { stack.push(i); if (stack.length === 3 && c === "{") section++; }
      else if (c === "}" || c === "]") {
        if (stack.length === 5 && c === "}") {
          try {
            const head = JSON.parse(text.slice(stack[2], stack[3]) + "[]}");
            on({ section, heading: head.heading || "", kind: head.kind || "main", paragraph: JSON.parse(text.slice(stack[4], i + 1)) });
          } catch { /* ما لا يُقرأ هنا يأتي مع النتيجة الكاملة */ }
        }
        stack.pop();
      }
    }
  };
}
