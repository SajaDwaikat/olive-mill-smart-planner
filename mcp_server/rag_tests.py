# rag_tests.py - 26 Arabic/English test queries for the RAG. Run:  python rag_tests.py
# A test PASSES when a passage from the expected document (and article, when given) is within the first 5 results.
import sys, os, json, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.chdir(HERE)
import olive_mcp_server as m

# (id, question, expected file_name part, expected article regex or None, note)
T = [
 (1, "ما شروط ترخيص تشغيل معصرة زيتون لأول مرة؟", "olive_mill_instructions_2024", r"art\. 9$", ""),
 (2, "ما هو الحد الأدنى لسعة حفرة الزيبار المصمتة؟", "olive_mill_instructions_2024", r"art\. 9$", "50 م3"),
 (3, "ما مساحة البناء المطلوبة لكل طن زيتون في الساعة؟", "olive_mill_instructions_2024", r"art\. 9$", "70 م2"),
 (4, "كم يجب ألا يزيد عمر ماكينات المعصرة؟", "olive_mill_instructions_2024", r"art\. 9$", ""),
 (5, "من يمنح إذن التشغيل السنوي للمعصرة؟", "olive_mill_instructions_2024", r"art\. 12$", "مدير عام مديرية الزراعة"),
 (6, "متى يتم سحب ترخيص المعصرة إذا لم تعمل؟", "olive_mill_instructions_2024", r"art\. 15$", "3 مواسم"),
 (7, "ما التزامات المرخص له من سجلات؟", "olive_mill_instructions_2024", r"art\. 13$", ""),
 (8, "من يحدد مواعيد تشغيل المعاصر؟", "olive_mill_instructions_2024", r"art\. 11$", ""),
 (9, "هل ما زالت تعليمات المعاصر لسنة 2021 سارية؟", "olive_mill_instructions_2024", r"art\. 18$", "ألغتها 2024"),
 (10, "كيف يتم التخلص من مياه الزيبار؟", "olive_mill_instructions_2024", None, ""),
 (11, "ما الأنشطة المسموحة في مناطق التنوع الحيوي؟", "eqa_instructions_biodiversity", r"art\. 11$", "المعصرة غير مدرجة"),
 (12, "ما درجات حماية مناطق التنوع الحيوي؟", "eqa_instructions_biodiversity", r"art\. 5$", ""),
 (13, "ما المسافة المطلوبة بين المشاريع في مناطق التنوع الحيوي؟", "eqa_instructions_biodiversity", r"art\. (12|19)$", "م12: 300-500 م بين المشاريع، م19: 300 م عن التجمعات السكنية (للمشاريع الزراعية)"),
 (14, "ما عقوبة مخالفة قانون الزراعة؟", "agriculture_law_2_2003", r"art\. (78|79|80)$", ""),
 (15, "ما عقوبة تلويث مصادر المياه حسب قانون المياه؟", "palestine_water_law", None, ""),
 (16, "ما شروط ترخيص حفر بئر ومنع تلوثه؟", "pwa_instructions_1_2020", None, ""),
 (17, "هل يجوز البناء خارج المخططات الهيكلية؟", "cabinet_decision", None, ""),
 (18, "كم عدد معاصر الزيتون في الضفة الغربية في مسح 2017؟", "pcbs_olive_presses_survey_2017", None, ""),
 (20, "هل يجوز إعادة استخدام المياه العادمة المعالجة في الري؟", "instructions_3_2012", None, ""),
 (21, "ما متطلبات تقييم الأثر البيئي في قانون البيئة؟", "environment_law_7_1999", None, ""),
 (22, "olive mill wastewater characteristics and pollution load", "omw|shaheen|aljabari|arava|najah_olive|mas_olive", None, "English"),
 (23, "ما تحديات الزراعة في المنطقة ج؟", "undp_2017_agriculture_area_c", None, ""),
 (24, "ما مراحل إعداد المخطط الهيكلي؟", "structural_planning_guidebook", None, ""),
 (25, "ما استراتيجية تصدير زيت الزيتون؟", "paltrade_olive_oil_export", None, ""),
 (27, "national water policy objectives", "national_water_policy", None, ""),
 (26, "ما المسافة المسموحة بين المعصرة والمساكن؟", "NONE", None, "اختبار سلبي: لا يوجد نص قانوني بمسافة؛ يجب أن يقول الجواب إنه غير مذكور"),
]
def main():
    ok = 0; rows = []
    for i, qq, exp, art, note in T:
        res = m._search(qq, 5)
        rank, hit = None, None
        if exp != "NONE":
            for k, r in enumerate(res[:8], 1):
                if re.search(exp, r["file_name"] or "") and (art is None or re.search(art, r["section"] or "")):
                    rank, hit = k, r; break
        passed = (rank is not None and rank <= 5) if exp != "NONE" else None
        if passed: ok += 1
        top = res[0] if res else None
        rows.append((i, qq, exp, art, rank, passed, top["title"][:40] + " | " + str(top["section"]) + " | p" + str(top["page"]) if top else "-", note))
        print(i, "PASS" if passed else ("SKIP" if passed is None else "FAIL"), "rank=", rank, "|", qq)
    n = sum(1 for r in rows if r[5] is not None)
    print("RESULT", ok, "/", n)
    with open(os.path.join(HERE, "..", "rag_test_report.md"), "w", encoding="utf8") as f:
        f.write("# تقرير اختبار الراج\n\nالنتيجة: %d / %d (اختبار 26 سلبي يُراجع يدوياً)\n\n| # | السؤال | المتوقع | المادة | الترتيب | النتيجة | أول نتيجة | ملاحظة |\n|---|---|---|---|---|---|---|---|\n" % (ok, n))
        for r in rows:
            f.write("| %s | %s | %s | %s | %s | %s | %s | %s |\n" % (r[0], r[1], r[2], r[3] or "", r[4] or "-", "نجح" if r[5] else ("يدوي" if r[5] is None else "فشل"), r[6], r[7]))
if __name__ == "__main__":
    main()
