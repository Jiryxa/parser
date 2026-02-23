import requests
from bs4 import BeautifulSoup
import os
import time
import hashlib
import mimetypes

def download_media(url, folder, seen_hashes, count):
    try:
        clean_url = url.split('?')[0]
        resp = requests.get(url, stream=True, timeout=15)
        if resp.status_code != 200:
            return False, None
            
        content = b""
        for chunk in resp.iter_content(8192):
            content += chunk
            
        file_hash = hashlib.md5(content).hexdigest()
        
        if file_hash in seen_hashes:
            print(f"  [!] Пропускаем дубликат: {file_hash[:8]}")
            return False, None
            
        content_type = resp.headers.get('content-type', '')
        ext = ''
        
        if 'image/jpeg' in content_type or 'image/jpg' in content_type:
            ext = 'jpg'
        elif 'image/png' in content_type:
            ext = 'png'
        elif 'image/gif' in content_type:
            ext = 'gif'
        elif 'video/mp4' in content_type:
            ext = 'mp4'
        elif 'video/webm' in content_type:
            ext = 'webm'
        else:
            clean_url = url.split('?')[0]
            url_ext = clean_url.split('.')[-1].lower()
            if url_ext in ['jpg', 'jpeg', 'png', 'gif', 'gifv', 'mp4', 'webm']:
                ext = url_ext
                if ext == 'gifv': ext = 'gif'
            else:
                ext = 'jpg'
        
        filename = f"media_{count}.{ext}"
        path = os.path.join(folder, filename)
        
        with open(path, 'wb') as f:
            f.write(content)
            
        seen_hashes.add(file_hash)
        return True, ext
        
    except Exception as e:
        print(f"  [!] Ошибка при сохранении: {e}")
    return False, None

def start_parser():
    print("=== REDDIT MULTI-MEDIA SCRAPER v3.0 ===")
    
    sub_name = input("Введите название раздела (например, memes или AnimeART): ").strip()
    limit = int(input("Сколько файлов нужно скачать?: "))
    
    save_path = os.path.join("downloads", sub_name)
    if not os.path.exists(save_path):
        os.makedirs(save_path)

    after_id = None
    downloaded = 0
    seen_hashes = set()
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36',
        'Accept': 'text/vnd.reddit.partial+html, text/html;q=0.9',
        'Referer': f'https://www.reddit.com/r/{sub_name}/'
    }

    while downloaded < limit:
        print(f"\n[*] Запрос порции данных... (Всего скачано: {downloaded}/{limit})")
        
        api_url = 'https://www.reddit.com/svc/shreddit/community-more-posts/best/'
        
        params = {
            'after': after_id,
            't': 'DAY',
            'name': sub_name,
            'feedLength': '10'
        }

        try:
            response = requests.get(api_url, params=params, headers=headers)
            
            if response.status_code != 200:
                print(f"Ошибка сервера: {response.status_code}")
                break

            soup = BeautifulSoup(response.text, 'html.parser')
            posts = soup.find_all('shreddit-post')

            if not posts:
                print("Данные закончились.")
                break

            for post in posts:
                if downloaded >= limit: 
                    break
                
                media_url = post.get('content-href')
                after_id = post.get('id')
                
                if media_url:
                    reddit_domains = [
                        'i.redd.it', 'preview.redd.it', 'v.redd.it',
                        'external-preview.redd.it', 'i.reddituploads.com'
                    ]
                    
                    is_media_url = any(domain in media_url for domain in reddit_domains)
                    
                    if is_media_url:
                        print(f"  [+] Найден медиа файл: {media_url[:60]}...")
                        success, ext = download_media(media_url, save_path, seen_hashes, downloaded + 1)
                        if success:
                            downloaded += 1
                            print(f"    ✓ Скачан ({ext})")
            
            time.sleep(1.5)

        except Exception as e:
            print(f"Критическая ошибка: {e}")
            time.sleep(5)
            continue

    print(f"\n✅ ГОТОВО! Сохранено {downloaded} файлов в папку '{save_path}'")
    print(f"📊 Уникальных файлов: {len(seen_hashes)}")

if __name__ == "__main__":
    start_parser()