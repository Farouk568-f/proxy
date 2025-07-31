from fastapi import FastAPI, HTTPException, Query
from typing import Optional, List
from enum import Enum
import scraper  # استيراد الملف الذي يحتوي على منطق البحث الخاص بك

# تعريف أنواع الوسائط المسموح بها لتحسين التحقق من الصحة
class MediaType(str, Enum):
    movie = "movie"
    tv = "tv"

# إعداد تطبيق FastAPI مع عنوان ووصف
app = FastAPI(
    title="Media Scraper API",
    description="واجهة برمجة تطبيقات للعثور على روابط بث الوسائط من مزودين مختلفين.",
    version="1.0.0",
)

@app.get("/search", summary="البحث عن رابط بث")
async def search_for_stream(
    title: str = Query(..., description="عنوان الفيلم أو المسلسل المطلوب البحث عنه"),
    media_type: MediaType = Query(..., description="نوع الوسائط: 'movie' أو 'tv'"),
    year: Optional[int] = Query(None, description="سنة الإصدار (اختياري)"),
    season: Optional[int] = Query(None, description="رقم الموسم (مطلوب للمسلسلات)"),
    episode: Optional[int] = Query(None, description="رقم الحلقة (مطلوب للمسلسلات)"),
    providers: str = Query("1,2", description="ترتيب المزودين للبحث. مثال: '1,2' أو '2,1' حيث 1=EgyDead, 2=CimaWbas")
):
    """
    ابحث عن رابط بث لفيلم أو حلقة مسلسل.

    - **title**: اسم المحتوى.
    - **media_type**: يجب أن يكون 'movie' أو 'tv'.
    - **providers**: يمكنك تحديد ترتيب البحث، على سبيل المثال `?providers=2,1` لتجربة CimaWbas أولاً.
    """
    # تحويل سلسلة المزودين إلى قائمة
    provider_order = providers.split(',')
    
    # استدعاء الدالة الرئيسية من ملف scraper.py
    # جميع مخرجات الطباعة (sys.stderr.write) من الكود الأصلي ستظهر في وحدة التحكم (console) الخاصة بالخادم
    result_url = scraper.run_scraper(
        query=title,
        media_type=media_type.value,
        year=year,
        season=season,
        episode=episode,
        provider_order=provider_order
    )

    # إذا تم العثور على رابط، قم بإرجاعه في استجابة JSON
    if result_url:
        return {"status": "success", "stream_url": result_url}
    else:
        # إذا لم يتم العثور على رابط، أرجع خطأ 404 Not Found
        raise HTTPException(
            status_code=404,
            detail="Could not find a valid stream URL from any of the specified providers."
        )

# يمكنك إضافة نقطة نهاية بسيطة للتأكد من أن الخادم يعمل
@app.get("/", summary="التحقق من حالة الـ API")
def read_root():
    return {"status": "ok", "message": "Welcome to the Media Scraper API. Go to /docs for usage."}