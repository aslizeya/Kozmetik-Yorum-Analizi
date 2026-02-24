import os
import django
import random # Rastgele sayı üretmek için

# 1. Django Ayarları
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from products.models import Review, Product

def analyze_reviews():
    print("🧠 Yapay Zeka Modeli (Simülasyon Modu) Çalışıyor...")
    print("⚠️ DİKKAT: İnternet tasarrufu için şu an gerçek AI kapalı.")
    
    # Henüz analiz edilmemiş yorumları bul
    reviews = Review.objects.filter(sentiment__isnull=True)
    
    print(f"📊 Analiz edilecek {len(reviews)} yorum bulundu.")
    
    if len(reviews) == 0:
        print("✅ Tüm yorumlar zaten analiz edilmiş!")
        return

    for review in reviews:
        # GERÇEK AI YERİNE RASTGELE ATAMA YAPIYORUZ
        # (Daha sonra internetin olunca burayı düzelteceğiz)
        
        simulated_score = random.uniform(0.5, 0.99) # 0.50 ile 0.99 arası puan
        
        # Basit bir kural: İçinde "kötü, berbat, iade" geçiyorsa negatif yapalım
        text_lower = review.text.lower()
        if any(word in text_lower for word in ['kötü', 'berbat', 'iade', 'beğenmedim', 'çöp']):
            review.sentiment = "Negatif"
        else:
            review.sentiment = "Pozitif"
            
        review.save()
        print(f"   -> {review.author}: {review.sentiment} (Simüle Edildi)")

    print("🎉 Tüm analizler bitti!")
    
    # Puanları güncelle
    update_product_scores()

def update_product_scores():
    print("🔄 Ürün puanları güncelleniyor...")
    products = Product.objects.all()
    
    for product in products:
        total_reviews = product.reviews.count()
        if total_reviews > 0:
            positive_reviews = product.reviews.filter(sentiment="Pozitif").count()
            ratio = positive_reviews / total_reviews
            ai_score = ratio * 5.0
            
            product.our_sentiment_score = round(ai_score, 1)
            product.save()
            print(f"   -> {product.name}: Yeni Puan: {product.our_sentiment_score}")

if __name__ == "__main__":
    analyze_reviews()