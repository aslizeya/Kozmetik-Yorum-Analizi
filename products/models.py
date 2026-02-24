from django.db import models

# 1. ÜRÜN TABLOSU (Product)
class Product(models.Model):
    name = models.CharField(max_length=255, verbose_name="Ürün Adı")
    image_url = models.URLField(verbose_name="Ürün Resim Linki", blank=True, null=True)
    product_link = models.URLField(verbose_name="Satış Linki", blank=True, null=True)
    
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Fiyat", blank=True, null=True)
    original_rating = models.FloatField(verbose_name="Site Puanı", default=0.0)
    our_sentiment_score = models.FloatField(verbose_name="AI Duygu Puanı", default=0.0)

    def __str__(self):
        return self.name

# 2. YORUM TABLOSU (Review)
class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    
    author = models.CharField(max_length=100, verbose_name="Yorum Yapan", default="Anonim")
    text = models.TextField(verbose_name="Yorum Metni")
    star_given = models.IntegerField(verbose_name="Verilen Yıldız", default=0)
    
    # AI Analiz Sonuçları
    sentiment = models.CharField(max_length=50, verbose_name="Duygu Durumu", blank=True, null=True) # OLUMLU / OLUMSUZ
    confidence = models.FloatField(default=0.0, verbose_name="Güven Skoru") # %98.5
    is_fake = models.BooleanField(default=False, verbose_name="Sahte Yorum mu?")
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Kaydedilme Tarihi")

    def __str__(self):
        return f"{self.author} - {self.product.name}"