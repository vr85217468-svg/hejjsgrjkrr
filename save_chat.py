"""
سكريبت Python لجلب تعليقات يوتيوب البث المباشر وحفظها في Supabase
يعمل على جهازك المحلي — يوتيوب لا يحجب الطلبات المحلية

التثبيت:
  pip install pytchat requests

التشغيل:
  python save_chat.py
"""

import pytchat
import requests
import time
import os
from datetime import datetime, timezone, timedelta

# ── إعدادات ──────────────────────────────────────────────────
VIDEO_ID   = "6_9ZiuONXt0"
SUPA_URL   = os.getenv("SUPABASE_URL", "https://amuopyagznrsyojqxaqp.supabase.co")
SUPA_KEY   = os.getenv("SUPABASE_KEY", "sb_publishable_VEEiRh3zLWxhzIwgJBcvLw_f0hABb0u")
IRAQ_TZ    = timezone(timedelta(hours=3))
BATCH_SIZE = 1   # حفظ فوري لكل تعليق لضمان السرعة القصوى
RUN_LIMIT  = 290 # التشغيل لمدة 290 ثانية (تقريباً 5 دقائق) لتغطية دورة GitHub Actions

# ── Supabase ──────────────────────────────────────────────────
def save_to_supabase(rows):
    if not rows:
        return
    try:
        r = requests.post(
            f"{SUPA_URL}/rest/v1/comments",
            headers={
                "apikey": SUPA_KEY,
                "Authorization": f"Bearer {SUPA_KEY}",
                "Content-Type": "application/json",
                "Prefer": "resolution=ignore-duplicates,return=minimal",
            },
            json=rows,
            timeout=10,
        )
        if r.status_code not in (200, 201, 409):
            print(f"⚠️  خطأ Supabase: {r.status_code} — {r.text[:200]}")
        else:
            print(f"✅ تم حفظ {len(rows)} تعليق")
    except Exception as e:
        print(f"❌ خطأ في الشبكة: {e}")

# ── الدالة الرئيسية ───────────────────────────────────────────
def main():
    print(f"🚀 بدء جلب تعليقات البث: {VIDEO_ID}")
    print(f"⏱️ مدة التشغيل المقررة: {RUN_LIMIT} ثانية")
    
    start_time = time.time()
    chat  = pytchat.create(video_id=VIDEO_ID)
    total = 0

    while chat.is_alive():
        # فحص الوقت المتبقي
        elapsed = time.time() - start_time
        if elapsed >= RUN_LIMIT:
            print(f"\n⏰ تم الوصول للحد الزمني ({RUN_LIMIT}s). إغلاق آمن...")
            break

        for c in chat.get().sync_items():
            # استخدام توقيت يوتيوب الحقيقي للرسالة لضمان الدقة المطلقة
            yt_time = c.datetime
            data = {
                "youtube_id": c.id,
                "author":     c.author.name or "مجهول",
                "message":    c.message or "",
                "created_at": yt_time,
            }
            print(f"💬 {c.author.name}: {c.message}")
            save_to_supabase([data])
            total += 1

            # تحديث الـ Heartbeat في قاعدة البيانات كل 10 رسائل أو عند توفر فرصة
            # سنقوم بتجربة إرسال "حالة التشغيل" لنعرف أن النظام حي
            if total % 10 == 0:
                print(f"💓 Heartbeat: System Active at {yt_time}")

        time.sleep(1)

    print(f"\n🏁 انتهت الجلسة. المجموع: {total} تعليق")

if __name__ == "__main__":
    main()
