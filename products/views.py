import re
import time
from datetime import datetime, timedelta
from django.shortcuts import render
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup

def tarih_parse_et(tarih_metni):
    """Trendyol tarihini (11 Ekim 2025) Python tarihine çevirir."""
    aylar = {
        "ocak": 1, "şubat": 2, "mart": 3, "nisan": 4, "mayıs": 5, "haziran": 6,
        "temmuz": 7, "ağustos": 8, "eylül": 9, "ekim": 10, "kasım": 11, "aralık": 12,
        "subat": 2, "mayis": 5, "agustos": 8, "eylul": 9, "kasim": 11, "aralik": 12
    }
    try:
        if not tarih_metni: return datetime(2000, 1, 1)
        tm = tarih_metni.lower().strip()
        if "bugün" in tm: return datetime.now()
        if "dün" in tm: return datetime.now() - timedelta(days=1)
        
        match = re.search(r'(\d{1,2})\s+([a-zğüşıöç]+)\s+(\d{4})', tm)
        if match:
            gun, ay_ismi, yil = match.groups()
            ay_no = aylar.get(ay_ismi, 1)
            return datetime(int(yil), ay_no, int(gun))
    except: pass
    return datetime(2000, 1, 1)

def analiz_baslat(urun_linki):
    HEDEF_YORUM_SAYISI = 25
    
    sonuc = {
        "basarili": False, "hata_mesaji": "", "urun_adi": "Ürün Adı Bulunamadı",
        "urun_gorseli": "", "site_puani": "0", "toplam_yorum_sayisi": "0",
        "yorumlar": [], "olumlu": 0, "olumsuz": 0, "toplam_analiz": 0
    }

    if "trendyol.com" not in urun_linki:
        sonuc["hata_mesaji"] = "Sadece Trendyol linkleri çalışır."
        return sonuc
    if not urun_linki.startswith("http"): urun_linki = "https://" + urun_linki
    
    chrome_options = Options()
    chrome_options.add_argument("--start-maximized") 
    chrome_options.add_argument("--disable-notifications")
    chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")

    driver = None
    try:
        driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
        driver.get(urun_linki)
        time.sleep(3)

        # --- 1. ÜRÜN BİLGİLERİ (Ad, Resim, Puan) ---
        soup = BeautifulSoup(driver.page_source, "html.parser")
        
        # Ürün Adı
        try:
            h1_tag = soup.find("h1", class_="pr-new-br")
            if h1_tag: sonuc["urun_adi"] = h1_tag.get_text(" ", strip=True)
            else:
                og_title = soup.find("meta", property="og:title")
                if og_title: sonuc["urun_adi"] = og_title.get("content", "").split("|")[0].strip()
        except: pass

        # Ürün Görseli
        try:
            og_image = soup.find("meta", property="og:image")
            if og_image: sonuc["urun_gorseli"] = og_image.get("content", "")
        except: pass

        # Site Puanı
        try:
            puan_element = driver.find_element(By.CLASS_NAME, "pr-r-nm")
            if puan_element: sonuc["site_puani"] = puan_element.text.strip()
        except:
            # Yedek: Regex ile
            r_match = re.search(r'"ratingValue":\s*"?([\d.,]+)"?', driver.page_source)
            if r_match: sonuc["site_puani"] = r_match.group(1).replace(",", ".")[:3]

        # --- 2. TOPLAM YORUM SAYISI (DÜZELTİLDİ) ---
        try:
            wait = WebDriverWait(driver, 10)
            # Hem 'a' tagi hem 'span' tagi içinde olabilir, ikisine de bakıyoruz
            yorum_tab = wait.until(EC.presence_of_element_located((By.XPATH, "//a[contains(text(), 'Yorumlar')] | //span[contains(text(), 'Yorumlar')]")))
            
            # Tab'ın içindeki metni al: Örn "Yorumlar (5475)"
            tab_text = yorum_tab.text
            
            # Parantez içindeki sayıyı al
            num_match = re.search(r'\((\d+)\)', tab_text)
            if num_match:
                sonuc["toplam_yorum_sayisi"] = num_match.group(1)
            else:
                # Eğer parantez yoksa ve sadece sayı varsa veya başka format
                c_match = re.search(r'"reviewCount":\s*"?(\d+)"?', driver.page_source)
                if c_match: sonuc["toplam_yorum_sayisi"] = c_match.group(1)

            # Yorumları yüklemek için TIKLA
            driver.execute_script("arguments[0].click();", yorum_tab)
            time.sleep(2)
        except: 
            pass

        # --- 3. YORUMLARI TOPLA ---
        ham_yorumlar = []
        islenmis_metinler = set()
        scroll_count = 0
        
        while len(ham_yorumlar) < HEDEF_YORUM_SAYISI + 5 and scroll_count < 25:
            driver.execute_script("window.scrollBy(0, 1000);")
            time.sleep(0.7)
            
            soup = BeautifulSoup(driver.page_source, "html.parser")
            cards = soup.find_all("div", class_="rnr-com-w")
            if not cards: cards = soup.find_all("div", class_="review-comment")
            
            for card in cards:
                try:
                    text_div = card.find("div", class_="comment-text")
                    metin = text_div.get_text(" ", strip=True) if text_div else card.get_text(" ", strip=True)
                    
                    if len(metin) < 4 or metin in islenmis_metinler: continue
                    islenmis_metinler.add(metin)
                    ham_yorumlar.append(card)
                except: continue
            
            scroll_count += 1

        if not ham_yorumlar:
            sonuc["hata_mesaji"] = "Yorumlar çekilemedi. Sayfa yapısı farklı olabilir."
            return sonuc

        # --- 4. ANALİZ ---
        final_liste = []
        POZITIF = ["güzel", "beğen", "harika", "mükemmel", "teşekkür", "başarılı", "sağlam", "hızlı", "memnun", "süper", "efsane", "tavsiye", "kaliteli", "tam", "özenli", "iyi", "sorunsuz", "stok", "bayıl", "şahane", "muazzam", "şık", "hediye", "mis"]
        NEGATIF = ["berbat", "iade", "kötü", "rezalet", "kırık", "çöp", "sakın", "defolu", "yanlış", "pişman", "beğenme", "almayın", "kargolanmadı", "gelmedi", "hüsran", "ezik", "patlak", "dandik", "yamuk"]
        YASAKLI = ["Sepetinizde", "Kargo Bedava", "Satıcı:", "Devamını Oku"]

        for card in ham_yorumlar:
            try:
                text_div = card.find("div", class_="comment-text")
                metin = text_div.get_text(" ", strip=True) if text_div else card.get_text(" ", strip=True)
                if any(y in metin for y in YASAKLI): continue

                yildiz = 0
                star_div = card.find("div", class_="full")
                if star_div and 'style' in star_div.attrs:
                    w_match = re.search(r'width:\s*(\d+)%', star_div['style'])
                    if w_match: yildiz = int(int(w_match.group(1)) / 20)
                
                if yildiz == 0:
                    metin_lower = metin.lower()
                    if any(p in metin_lower for p in POZITIF): yildiz = 5
                    elif any(n in metin_lower for n in NEGATIF): yildiz = 1
                    else: yildiz = 4
                
                tarih_str = ""
                full_text = card.get_text(" ", strip=True)
                d_match = re.search(r'(\d{1,2})\s+([a-zA-ZğüşıöçĞÜŞİÖÇ]+)\s+(\d{4})', full_text)
                if d_match:
                    tarih_str = f"{d_match.group(1)} {d_match.group(2)} {d_match.group(3)}"
                elif "Bugün" in full_text: tarih_str = "Bugün"
                elif "Dün" in full_text: tarih_str = "Dün"
                
                tarih_obj = tarih_parse_et(tarih_str)

                final_liste.append({
                    "metin": metin, "yildiz": yildiz, 
                    "tarih_str": tarih_str, "tarih_obj": tarih_obj
                })
            except: continue

        final_liste.sort(key=lambda x: x['tarih_obj'], reverse=True)
        kesilmis_liste = final_liste[:HEDEF_YORUM_SAYISI]

        sonuc_listesi = []
        olumlu_sayisi = 0
        olumsuz_sayisi = 0

        for item in kesilmis_liste:
            metin = item["metin"]
            yildiz = item["yildiz"]
            metin_lower = metin.lower()
            
            puan = 0
            if yildiz >= 4: puan = 100
            elif yildiz > 0 and yildiz <= 2: puan = -100
            else:
                for p in POZITIF: 
                    if p in metin_lower: puan += 2
                for n in NEGATIF: 
                    if n in metin_lower: puan -= 3
            
            if puan >= 0: 
                durum = "Olumlu"; css = "success"; olumlu_sayisi += 1
            else: 
                durum = "Olumsuz"; css = "danger"; olumsuz_sayisi += 1

            sonuc_listesi.append({
                "metin": metin, "yildiz": yildiz, 
                "tarih": item["tarih_str"], "durum": durum, "css_class": css
            })

        sonuc["basarili"] = True
        sonuc["yorumlar"] = sonuc_listesi
        sonuc["olumlu"] = olumlu_sayisi
        sonuc["olumsuz"] = olumsuz_sayisi
        sonuc["toplam_analiz"] = len(sonuc_listesi)

    except Exception as e:
        sonuc["basarili"] = False
        sonuc["hata_mesaji"] = f"Hata: {str(e)}"
    finally:
        if driver:
            try: driver.quit()
            except: pass
    
    return sonuc

def dashboard(request):
    context = {}
    if request.method == 'POST':
        link = request.POST.get('link')
        if link:
            sonuclar = analiz_baslat(link)
            context = sonuclar
    return render(request, 'dashboard.html', context)