from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from transformers import AutoModelForSequenceClassification, AutoTokenizer, pipeline
from .models import Product, Review
import time

# --- ⚡ GLOBAL MODEL YÜKLEME ---
print("⏳ Yapay Zeka Modeli Önbelleğe Alınıyor...")
model_adi = "savasy/bert-base-turkish-sentiment-cased"
tokenizer = AutoTokenizer.from_pretrained(model_adi)
model = AutoModelForSequenceClassification.from_pretrained(model_adi)
global_analiz_araci = pipeline("sentiment-analysis", model=model, tokenizer=tokenizer)
print("✅ Yapay Zeka Hazır!")

# --- 1. BOT FONKSİYONU ---
def run_scraper_bot(product_url):
    print("🤖 Bot Tetiklendi! Link:", product_url)
    
    HEDEF_SAYI = 20 

    # --- HATA BURADAYDI: SEÇENEKLERİ EN BAŞTA TANIMLIYORUZ ---
    chrome_options = Options()
    chrome_options.add_argument("--headless") # Ekran açılmaz (Hız için)
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--disable-notifications")
    chrome_options.add_argument("--log-level=3")
    chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36")
    # ---------------------------------------------------------

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
    
    try:
        driver.get(product_url)
        time.sleep(1.5)

        # Ürün Adını Al
        try:
            product_name = driver.find_element(By.TAG_NAME, "h1").text
        except:
            product_name = "Yeni Ürün"

        product, created = Product.objects.get_or_create(
            name=product_name,
            defaults={'product_link': product_url}
        )

        # --- "EN YENİLER" FİLTRESİ ---
        try:
            sort_dropdown = WebDriverWait(driver, 3).until(
                EC.element_to_be_clickable((By.CLASS_NAME, "in-r-s-d"))
            )
            sort_dropdown.click()
            newest_option = driver.find_element(By.XPATH, "//div[contains(text(), 'En Yeniler')]")
            newest_option.click()
            time.sleep(1)
            print("✅ 'En Yeniler' seçildi.")
        except:
            print("⚠️ Sıralama menüsü geçildi.")

        # --- YORUMLARI TOPLA ---
        body = driver.find_element(By.TAG_NAME, "body")
        collected_texts = set()
        saved_count = 0
        
        body.send_keys(Keys.PAGE_DOWN)
        time.sleep(0.5)

        while saved_count < HEDEF_SAYI:
            # --- DEVAMINI OKU TIKLAMA ---
            try:
                expand_buttons = driver.find_elements(By.XPATH, "//span[contains(text(), 'Devamını Oku')] | //div[contains(text(), 'Devamını Oku')]")
                if expand_buttons:
                    driver.execute_script("arguments[0].forEach(function(el){el.click();});", expand_buttons)
                    time.sleep(0.3) 
            except:
                pass 
            # ---------------------------

            comments = driver.find_elements(By.XPATH, "//div[@class='rnr-com-w'] | //div[contains(@class, 'comment')] | //div[contains(@class, 'rnr-com-tx')]")
            
            new_found = False
            for comment in comments:
                text = comment.text.strip()
                text = text.replace("Devamını Oku", "").strip() # Temizlik

                if len(text) < 5 or ("Yorum" in text and len(text) < 20) or text in collected_texts:
                    continue
                
                Review.objects.create(product=product, text=text, author="Misafir", star_given=5)
                collected_texts.add(text)
                saved_count += 1
                new_found = True
                
                if saved_count >= HEDEF_SAYI: break
            
            if saved_count >= HEDEF_SAYI: break

            if not new_found:
                body.send_keys(Keys.PAGE_DOWN)
                time.sleep(0.5)
            else:
                body.send_keys(Keys.PAGE_DOWN)
                time.sleep(0.2)

        driver.quit()
        return f"{saved_count} adet (tam metin) yorum çekildi."

    except Exception as e:
        if 'driver' in locals(): driver.quit()
        return f"Hata: {str(e)}"

# --- 2. YAPAY ZEKA FONKSİYONU ---
def run_sentiment_analysis():
    yorumlar = Review.objects.filter(sentiment__isnull=True)
    if not yorumlar.exists():
        return "Analiz edilecek yeni yorum yok."
    
    metinler = [y.text[:512] for y in yorumlar]
    sonuclar = global_analiz_araci(metinler)

    count = 0
    for yorum, sonuc in zip(yorumlar, sonuclar):
        if "positive" in sonuc['label']:
            yorum.sentiment = "OLUMLU"
        else:
            yorum.sentiment = "OLUMSUZ"
        
        yorum.confidence = round(sonuc['score'] * 100, 2)
        yorum.save()
        count += 1
            
    return f"{count} yorum analiz edildi."