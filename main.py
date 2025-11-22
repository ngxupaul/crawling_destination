import time
import re
import pandas as pd
import random
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager

# ================= CẤU HÌNH ĐÀ NẴNG =================

CITY = "Đà Nẵng"

# Danh sách đầy đủ các Quận/Huyện tại Đà Nẵng
DISTRICTS = [
    "Quận Hải Châu",
    "Quận Thanh Khê",
    "Quận Sơn Trà",
    "Quận Ngũ Hành Sơn",
    "Quận Liên Chiểu",
    "Quận Cẩm Lệ",
    "Huyện Hòa Vang"
]

# Danh sách danh mục đa dạng để đảm bảo đủ 2000 data
CATEGORIES = [
    "Địa điểm du lịch nổi tiếng",
    "Nhà hàng hải sản ngon",      # Đặc sản ĐN
    "Quán Cafe đẹp",
    "Resort và Khách sạn 5 sao",
    "Khách sạn ven biển",
    "Homestay",
    "Trung tâm thương mại",
    "Chợ truyền thống",           # Ví dụ Chợ Hàn, Chợ Cồn
    "Trường Đại học và Cao đẳng",
    "Trường THPT",
    "Bệnh viện lớn",
    "Chùa và Tịnh xá",            # Ví dụ Chùa Linh Ứng
    "Nhà thờ",
    "Công viên",
    "Cầu nổi tiếng",              # Cầu Rồng, Cầu sông Hàn
    "Siêu thị và cửa hàng tiện lợi",
    "Quán ăn vặt",
    "Quán nhậu bình dân",
    "Spa và Massage",
    "Phòng Gym và Yoga"
]

TARGET_COUNT = 2000
FILENAME_OUTPUT = "data_maps_DaNang_2000.xlsx"

# =======================================================

def extract_coordinates(url):
    """Lấy tọa độ lat, long từ URL"""
    try:
        lat_match = re.search(r'!3d([-0-9.]+)', url)
        long_match = re.search(r'!4d([-0-9.]+)', url)
        if lat_match and long_match:
            return f"{lat_match.group(1)}, {long_match.group(1)}"
    except:
        return ""
    return ""

def get_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--lang=vi")
    # options.add_argument("--headless") # Bỏ comment dòng này nếu muốn chạy ẩn
    return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

def save_data(data):
    """Lưu dữ liệu ra file (Ghi đè để cập nhật mới nhất)"""
    if not data: return
    df = pd.DataFrame(data)
    df.to_excel(FILENAME_OUTPUT, index=False)
    print(f"   [SAVE] Đã lưu backup {len(data)} dòng vào file {FILENAME_OUTPUT}")

def main():
    driver = get_driver()
    all_data = []
    scraped_urls = set()
    
    # Tạo danh sách tìm kiếm: Category + District + City
    # Ví dụ: "Nhà hàng hải sản ngon tại Quận Sơn Trà Đà Nẵng"
    search_queue = []
    for dist in DISTRICTS:
        for cat in CATEGORIES:
            search_queue.append(f"{cat} tại {dist} {CITY}")
    
    # Trộn ngẫu nhiên để dữ liệu lấy về rải rác đều khắp thành phố
    random.shuffle(search_queue)

    print(f"[*] Tổng số từ khóa cần chạy: {len(search_queue)}")
    print(f"[*] Mục tiêu: {TARGET_COUNT} dòng.")
    
    start_time = time.time()

    for keyword in search_queue:
        if len(all_data) >= TARGET_COUNT:
            print("\n[*] ĐÃ ĐẠT MỤC TIÊU 2000 DÒNG! DỪNG CRAWL.")
            break
            
        print(f"\n------------------------------------------------")
        print(f"[*] Tìm kiếm: {keyword}")
        
        try:
            driver.get(f"https://www.google.com/maps/search/{keyword}")
            time.sleep(4)
            
            # --- PHẦN CUỘN TRANG ---
            try:
                scrollable_div = driver.find_element(By.CSS_SELECTOR, 'div[role="feed"]')
                # Cuộn nhiều lần để lấy nhiều kết quả nhất có thể cho mỗi quận
                for _ in range(6): 
                    driver.execute_script("arguments[0].scrollTop = arguments[0].scrollHeight", scrollable_div)
                    time.sleep(2)
            except:
                print("   -> Không cuộn được (có thể ít kết quả hoặc lỗi load).")
            
            # --- TRÍCH XUẤT DỮ LIỆU ---
            items = driver.find_elements(By.CLASS_NAME, 'hfpxzc')
            print(f"   -> Tìm thấy {len(items)} kết quả.")
            
            new_items_count = 0
            for item in items:
                if len(all_data) >= TARGET_COUNT: break
                
                try:
                    url = item.get_attribute('href')
                    
                    # Bỏ qua nếu đã lấy địa điểm này rồi
                    if url in scraped_urls:
                        continue
                    
                    name = item.get_attribute('aria-label')
                    raw_coords = extract_coordinates(url)
                    
                    # Lấy Rating (Xử lý lỗi nếu không có rating)
                    rating = ""
                    try:
                        parent = item.find_element(By.XPATH, f"//div[contains(@aria-label, \"{name}\")]")
                        rating_ele = parent.find_element(By.XPATH, ".//span[@role='img']")
                        r_text = rating_ele.get_attribute('aria-label')
                        rating = r_text.split(" ")[0].replace(",", ".")
                    except:
                        rating = "" 

                    if raw_coords: # Chỉ lấy khi có tọa độ
                        row = {
                            "id": len(all_data) + 1,
                            "name": name,
                            "rating": rating,
                            "raw": raw_coords
                        }
                        all_data.append(row)
                        scraped_urls.add(url)
                        new_items_count += 1

                except Exception:
                    continue
            
            print(f"   -> Lấy được thêm: {new_items_count} dòng mới.")
            print(f"   -> Tổng cộng: {len(all_data)}/{TARGET_COUNT}")
            
            # Lưu backup liên tục để tránh mất dữ liệu
            if new_items_count > 0:
                save_data(all_data)

        except Exception as e:
            print(f"Lỗi nhỏ tại từ khóa này: {e}")
            continue
            
    driver.quit()
    
    # Lưu lần cuối cùng
    save_data(all_data)
    duration = (time.time() - start_time) / 60
    print(f"\n[HOÀN TẤT] Đã xong! Thời gian chạy: {duration:.2f} phút.")
    print(f"File kết quả: {FILENAME_OUTPUT}")

if __name__ == "__main__":
    main()