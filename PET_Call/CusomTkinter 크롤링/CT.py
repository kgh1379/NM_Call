import os
import requests
from bs4 import BeautifulSoup
import html2text

# HTML → Markdown 변환 설정
handler = html2text.HTML2Text()
handler.body_width = 0

def sanitize_filename(title):
    return title.replace("/", "-").replace(" ", "_").replace(":", "")

def save_markdown(title, content, folder=r"C:\Users\kgh13\Downloads"):
    try:
        safe_folder = os.path.normpath(folder)
        os.makedirs(safe_folder, exist_ok=True)
        
        filename = sanitize_filename(title) + ".md"
        file_path = os.path.join(safe_folder, filename)
        
        print(f"[DEBUG] 저장 시도: {file_path}")  # 파일 경로 출력
        
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(f"# {title}\n\n{content}")
            
        print(f"[SUCCESS] '{filename}' 저장 완료")
        return True
    except Exception as e:
        print(f"[ERROR] 파일 저장 실패: {str(e)}")
        return False

# 문서 페이지 가져오기
try:
    print("[1/4] 문서 다운로드 시작...")
    url = "https://customtkinter.tomschimansky.com/documentation/"
    response = requests.get(url, timeout=10)
    response.raise_for_status()  # HTTP 에러 체크
    print("[2/4] 문서 다운로드 성공")
except Exception as e:
    print(f"[FAIL] 페이지 로드 실패: {str(e)}")
    exit()

# HTML 파싱
try:
    print("[3/4] HTML 파싱 시작...")
    soup = BeautifulSoup(response.content, "html.parser")
    h2_tags = soup.find_all("h2")
    print(f"찾은 h2 태그 개수: {len(h2_tags)}")  # h2 태그 개수 확인
except Exception as e:
    print(f"[FAIL] 파싱 실패: {str(e)}")
    exit()

# 크롤링 진행
saved_files = 0
print("[4/4] 크롤링 시작...")
for h2 in h2_tags:
    try:
        section_title = h2.get_text().strip()
        print(f"\n[PROCESSING] '{section_title}' 처리 중...")
        
        # CTk 위젯, 윈도우, 유틸리티 클래스 처리
        if section_title in ["CTk Widgets", "CTk Windows", "CTk Utility Classes"]:
            current_element = h2.find_next_sibling()
            while current_element and current_element.name != "h2":
                if current_element.name == "h3":
                    sub_title = current_element.get_text().strip()
                    print(f"  └ 하위 섹션: {sub_title}")
                    
                    content = []
                    next_element = current_element.find_next_sibling()
                    while next_element and next_element.name not in ["h3", "h2"]:
                        content.append(str(next_element))
                        next_element = next_element.find_next_sibling()
                    
                    if save_markdown(sub_title, handler.handle("".join(content))):
                        saved_files += 1
                
                current_element = current_element.find_next_sibling()
        
        # 일반 섹션 처리
        else:
            content = []
            current_element = h2.find_next_sibling()
            while current_element and current_element.name != "h2":
                content.append(str(current_element))
                current_element = current_element.find_next_sibling()
            
            if save_markdown(section_title, handler.handle("".join(content))):
                saved_files += 1
                
    except Exception as e:
        print(f"[SECTION ERROR] 섹션 처리 실패: {str(e)}")
        continue

print(f"\n크롤링 완료! 저장된 파일: {saved_files}개")