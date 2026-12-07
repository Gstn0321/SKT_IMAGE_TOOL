# Frame Studio v11
이미지·타이포그래피 편집기. index.html을 Chrome에서 열거나 GitHub Pages의 main 브랜치 루트로 배포합니다.

PNG/JPEG, 단색 배경, 텍스트 효과, 도형·이모지, 사용자 지정 해상도, PNG 내보내기, 템플릿 CRUD 및 JSON 백업을 지원합니다.

## 검증
- tests/test-results.json: Chromium 자동화 검사 26건 결과.
- tests/test-script.py: Python, Playwright, Pillow 및 /usr/bin/chromium 필요.
- 템플릿 검사는 모의 저장소 사용. 실제 새로고침 지속성, 수정 전후 FAIL→PASS, 공개 URL은 미검증.
- 완성 이미지 3개는 별도 사용자 제작 자료이며 이 패키지에 포함하지 않습니다.
