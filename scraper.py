import os
import django
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.keys import Keys

# Django Ayarları
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from products.models import Product, Review

def run_scraper(product_url):
    print("🤖 TERMINATOR BOT (V4.0 - Klavye Modu) Başlatılıyor...")

    # --- AYARLAR ---
    HEDEF_YORUM_SAYISI = 50 
    # ---------------

    chrome_options = Options()
    chrome_options.add_argument("--start-maximized") 
    chrome_options.add_argument("--disable-notifications")
    chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36")

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
    
    try:
        print(f"🌍 Sayfaya gidiliyor...")
        driver.get(product_url)
        time.sleep(3) 

        # 1. Ürün Adını Al
        try:
            product_name = driver.find_element(By.TAG_NAME, "h1").text
        except:
            product_name = "Tespit Edilemeyen Ürün"
        
        print(f"📦 Ürün: {product_name}")

        product, created = Product.objects.get_or_create(
            name=product_name,
            defaults={'product_link': product_url}
        )

        # 2. DÖNGÜ VE YÜKLEME (Sadece Klavye Kullanarak)
        print(f"⚡ Hedef: {HEDEF_YORUM_SAYISI}+ yorum. Klavye ile iniliyor...")
        
        comments = []
        last_count = 0
        deneme_sayisi = 0
        body = driver.find_element(By.TAG_NAME, "body") # Klavye vuruşları için body'i seç
        
        while len(comments) < HEDEF_YORUM_SAYISI:
            # --- STRATEJİ DEĞİŞİKLİĞİ BURADA ---
            # JavaScript yerine klavye tuşuyla 5 kere aşağı basıyoruz.
            for _ in range(5):
                body.send_keys(Keys.PAGE_DOWN)
                time.sleep(0.4) # Her basışta çok az bekle (İnsan gibi)
            
            time.sleep(1.5) # Yüklenmesi için bekle
            
            # Yorumları say
            possible_xpaths = [
                "//div[@class='rnr-com-w']",
                "//div[contains(@class, 'comment')]",
                "//div[contains(@class, 'rnr-com-tx')]"
            ]
            
            for xpath in possible_xpaths:
                temp_comments = driver.find_elements(By.XPATH, xpath)
                if len(temp_comments) > len(comments):
                    comments = temp_comments
                    break 
            
            yeni_sayi = len(comments)
            print(f"📊 Şu an bulunan: {yeni_sayi} adet...")

            # Eğer sayı artmadıysa
            if yeni_sayi == last_count:
                deneme_sayisi += 1
                print(f"   ⚠️ Sayı artmadı ({deneme_sayisi}/4). Zorluyorum...")
                
                # Biraz yukarı çıkıp tekrar aşağı in (Tetikleme hareketi)
                body.send_keys(Keys.PAGE_UP)
                time.sleep(1)
                body.send_keys(Keys.PAGE_DOWN)
                body.send_keys(Keys.PAGE_DOWN)
                
                if deneme_sayisi > 4:
                    print("🚫 Daha fazla yorum gelmiyor. Pes ettim.")
                    break
            else:
                deneme_sayisi = 0 # Yeni veri geldiyse sayacı sıfırla
            
            last_count = yeni_sayi

        print(f"🎯 SONUÇ: Toplam {len(comments)} ham veri yakalandı.")

        # 3. KAYDET
        print("\n👇 --- VERİTABANINA YAZILIYOR --- 👇\n")
        
        kaydedilen_sayisi = 0
        eklenen_metinler = set() 

        for comment in comments:
            try:
                text = comment.text.strip()
                
                # FİLTRELER
                if not text: continue
                if "Yorum" in text and len(text) < 20: continue 
                if text in eklenen_metinler: continue
                if len(text) < 5: continue

                eklenen_metinler.add(text)

                print(f"✅ {text[:40]}...") 

                Review.objects.create(
                    product=product,
                    text=text,
                    author="Trendyol Kullanıcısı",
                    star_given=5 
                )
                kaydedilen_sayisi += 1
                
                if kaydedilen_sayisi >= HEDEF_YORUM_SAYISI:
                    print("✨ Hedef sayıya ulaşıldı.")
                    break

            except:
                continue
        
        print(f"\n🏁 İŞLEM TAMAM: {kaydedilen_sayisi} temiz yorum kaydedildi.")

    except Exception as e:
        print(f"❌ HATA: {e}")
    finally:
        # driver.quit() 
        print("🛑 Bot durdu.")

if __name__ == "__main__":
    target_link = "https://www.trendyol.com/la-roche-posay/effaclar-yagli-ve-akneye-egilimli-citler-icin-temizleme-jeli-400-ml-p-711058"
    run_scraper(target_link)