import os
import django
from transformers import AutoModelForSequenceClassification, AutoTokenizer, pipeline

# 1. Django Ayarlarını Yükle
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from products.models import Review

def yorumlari_analiz_et():
    print("🧠 Yapay Zeka Hazırlanıyor...")
    
    # Modeli Yükle
    model_adi = "savasy/bert-base-turkish-sentiment-cased"
    tokenizer = AutoTokenizer.from_pretrained(model_adi)
    model = AutoModelForSequenceClassification.from_pretrained(model_adi)
    analiz_araci = pipeline("sentiment-analysis", model=model, tokenizer=tokenizer)
    
    # Veritabanındaki henüz analiz edilmemiş yorumları getir
    # (sentiment sütunu boş olanları alıyoruz)
    yorumlar = Review.objects.filter(sentiment__isnull=True)
    
    print(f"📂 Veritabanında analiz bekleyen {len(yorumlar)} yorum bulundu.\n")

    for sira, yorum in enumerate(yorumlar, 1):
        print(f"--- {sira}. Yorum İşleniyor ---")
        print(f"📝 Metin: {yorum.text[:50]}...") # Metnin başını göster
        
        try:
            # Analiz Yap (Sonuç positive/negative döner)
            sonuc = analiz_araci(yorum.text[:512])[0] # BERT en fazla 512 karakter okur
            
            # Türkçeye Çevir
            if "positive" in sonuc['label']:
                duygu = "OLUMLU"
            else:
                duygu = "OLUMSUZ"
            
            skor = round(sonuc['score'] * 100, 2)
            
            # Sonucu Veritabanına Kaydet!
            yorum.sentiment = duygu
            yorum.confidence = skor
            yorum.save()
            
            print(f"✅ Sonuç: {duygu} (Güven: %{skor}) -> KAYDEDİLDİ.")
            
        except Exception as e:
            print(f"❌ Hata oluştu: {e}")

    print("\n🏁 Tümü tamamlandı! Harika iş çıkardık.")

if __name__ == "__main__":
    yorumlari_analiz_et()