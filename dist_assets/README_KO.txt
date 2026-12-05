3D 기억관 (3D Memory Museum) — 포터블 버전
================================================
Windows 10 / 11 · 설치 불필요 · Visual C++ 런타임 불필요

■ 가장 빠른 실행 방법
  1. ZIP 파일을 폴더에 완전히 압축 해제합니다.
     (압축 프로그램 안에서 바로 실행하지 마세요.)
  2. play.bat 을 더블클릭합니다.
     - 64비트 Windows → museum.exe
     - 32비트 Windows → museum_x86.exe
     museum.exe / museum_x86.exe 를 직접 실행해도 됩니다.
  3. 전시관이 열리면 전시품을 클릭해 정보를 보고, 1~6 = 시점, F12 = 스크린샷, ESC = 종료.

■ 조작
  W A S D / 방향키   이동
  마우스 왼쪽 클릭    전시품 선택: 정보 카드 + 카메라 접근 + 조명 집중
  마우스 왼쪽 드래그  시점 회전
  마우스 휠           줌
  E / 왼쪽 Shift      상승
  Q / 왼쪽 Ctrl       하강
  Tab                 빠르게 이동
  1 ~ 6               프리셋 시점 6종 (포커스 해제)
  R / Space           전시품 회전 정지 / 재개
  L / 왼쪽 Alt        조명 ON / OFF
  F12 / F             스크린샷 (screenshots\photo_XX.png + .bmp)
  ESC                 먼저 포커스 해제, 한 번 더 누르면 종료

■ 전시품 정보와 포커스
  전시품이나 전시대를 클릭하면:
    - 왼쪽 위에 전시품 이름, 시대, 짧은 설명이 한국어(Malgun Gothic)로 나타납니다.
    - 카메라가 약 0.85초 동안 가까이 이동해 3/4 각도로 비춥니다.
    - 다른 스포트라이트는 어두워지고, 선택한 전시품의 조명은 더 밝고 좁아집니다.
    - 전시대 위에 금색 고리가 생기고 전시품 자체도 약간 밝아집니다.
  빈 곳을 클릭하거나 같은 전시품을 다시 클릭, 또는 ESC를 누르면
  포커스가 해제되고 카메라가 원래 시점으로 돌아갑니다.

■ 실행이 안 될 때 (순서대로 확인)
  1) 파란 "Windows의 PC 보호" 창
     → "추가 정보" → "실행"을 누릅니다.
     서명되지 않은 exe의 SmartScreen 경고이며 바이러스가 아닙니다.
  2) 백신이 차단 / 파일이 사라짐
     → 백신에서 복원 + 신뢰 추가, 또는 압축 해제 전에 실시간 보호를 잠시 끕니다.
  3) "VCRUNTIME140D.dll / MSVCP140D.dll / ucrtbased.dll 이 없습니다"
     → Visual Studio의 Debug 빌드(x64\Debug\museum.exe)를 실행한 것입니다.
       이 폴더의 museum.exe 를 실행하세요. (정적 링크라 런타임 설치 불필요)
  4) "앱을 실행할 수 없습니다 / 유효한 Win32 앱이 아닙니다"
     → 32비트 Windows입니다. museum_x86.exe 를 실행하세요.
  5) "OpenGL context creation failed"
     → 그래픽 드라이버를 업데이트하고, 원격 데스크톱/OpenGL 없는 VM을 피하세요.
  6) 더블클릭해도 반응 없음
     → 전체 압축 해제 확인, D:\3D_Memory_Museum 같은 영문 경로로 이동,
       작업 관리자에서 museum.exe 확인, museum_x86.exe 도 시도.
  7) 그래도 안 되면
     → 오류 창을 캡처해서 Windows 버전(32/64비트)과 함께 보내 주세요.
     → Mac / 휴대폰 / 태블릿에서는 Windows exe를 직접 실행할 수 없습니다.
       Windows PC나 가상 머신이 필요합니다.

■ 파일
  museum.exe         64비트 본체 (권장)
  museum_x86.exe     32비트 대체 실행 파일
  play.bat           32/64비트 자동 선택 실행
  models\            OBJ 모델 24개 (자동 생성/로드)
  screenshots\       스크린샷 저장 폴더
  PREVIEW.jpg        전시관 미리보기
  PREVIEW_6views.jpg 프리셋 6종 미리보기

■ 참고
  실행 버전이며 Visual Studio가 필요 없습니다.
  소스는 museum.cpp / museum.sln 을 사용하세요.
================================================
