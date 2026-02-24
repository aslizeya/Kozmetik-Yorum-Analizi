from transformers import AutoModelForSequenceClassification, AutoTokenizer, pipeline

print("🧠 Yapay Zeka Modeli İndiriliyor (Bu ilk seferde biraz sürer)...")

# 1. Türkçe Duygu Analizi Modelini Seçiyoruz (Hugging Face'den)
model_adi = "savasy/bert-base-turkish-sentiment-cased"

# 2. Modeli ve Tokenizer'ı (Kelime işlemciyi) indiriyoruz
tokenizer = AutoTokenizer.from_pretrained(model_adi)
model = AutoModelForSequenceClassification.from_pretrained(model_adi)

# 3. Kullanıma Hazır Hale Getiriyoruz
analiz_araci = pipeline("sentiment-analysis", model=model, tokenizer=tokenizer)

print("✅ Model Başarıyla İndirildi ve Hazır!\n")

# --- TEST AŞAMASI ---
ornek_yorumlar = [
    "Ürün harika, paketleme çok özenliydi bayıldım.",
    "Berbat bir ürün sakın almayın, kargo çok geç geldi.",
    "Eh işte fena değil, fiyatına göre idare eder.",
    "Rengi resimdeki gibi değil ama dokusu güzel."
]

print("👇 Yorumlar Analiz Ediliyor 👇")
print("-" * 30)

for yorum in ornek_yorumlar:
    sonuc = analiz_araci(yorum)[0]
    # Label genelde "positive" veya "negative" döner. Türkçeleştirelim:
    duygu = "Düşünülüyor..."
    if "positive" in sonuc['label']:
        duygu = "🟢 OLUMLU"
    elif "negative" in sonuc['label']:
        duygu = "🔴 OLUMSUZ"
    
    print(f"Yorum: {yorum}")
    print(f"Analiz: {duygu} (Güven Skoru: %{round(sonuc['score']*100, 1)})")
    print("-" * 30)